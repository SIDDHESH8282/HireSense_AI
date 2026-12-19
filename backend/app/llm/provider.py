"""
Optional OpenAI-compatible LLM provider abstraction + deterministic fallback templates.
Never fabricates LLM outputs when unconfigured: clearly labels generation_method.
Never transmits candidate data to external providers without explicit user consent.
"""

import json
import logging
import re
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

QUANTIFIED_RE = re.compile(r"(\d+%|\$\d+|\d+x|\b\d{2,}\+?\s*(?:users|requests|records|ms|seconds|minutes|hours|models|pipelines|clients|customers))", re.IGNORECASE)


def _call_openai_compatible_json(system_prompt: str, user_prompt: str) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.llm_configured:
        return None
    url = f"{settings.LLM_BASE_URL.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": settings.LLM_MODEL,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    try:
        with httpx.Client(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
    except Exception as exc:
        logger.warning("Optional LLM call failed; falling back to deterministic templates: %s", exc.__class__.__name__)
        return None


def generate_resume_recommendations(
    candidate: dict[str, Any],
    missing_skills: list[str],
    matched_skills: list[str],
    job_title: str | None = None,
    use_llm: bool = False,
    llm_consent: bool = False,
) -> tuple[list[dict[str, Any]], str]:
    """
    Generate honest, actionable resume improvement recommendations.
    Never invents employment history, projects, certifications, or achievements.
    """
    settings = get_settings()
    if use_llm and llm_consent and settings.llm_configured:
        compact_context = {
            "target_role": job_title or "Not specified",
            "matched_skills": matched_skills[:15],
            "missing_or_unverified_skills": missing_skills[:12],
            "has_summary": bool(candidate.get("summary")),
            "experience_count": len(candidate.get("experience", [])),
            "projects_count": len(candidate.get("projects", [])),
            "education_count": len(candidate.get("education", [])),
        }
        sys_p = (
            "You are a resume improvement assistant. Return strictly JSON with key "
            "'recommendations': array of objects with keys category, priority (high|medium|low), "
            "title, detail, suggested_rewrite (string or null). Never invent employment history, "
            "projects, certifications, or metrics."
        )
        llm_res = _call_openai_compatible_json(sys_p, json.dumps(compact_context))
        if llm_res and isinstance(llm_res.get("recommendations"), list) and llm_res["recommendations"]:
            method = f"llm:{settings.LLM_MODEL}"
            cleaned = []
            for r in llm_res["recommendations"][:8]:
                cleaned.append({
                    "category": str(r.get("category", "General")),
                    "priority": str(r.get("priority", "medium")).lower() if str(r.get("priority", "medium")).lower() in {"high", "medium", "low"} else "medium",
                    "title": str(r.get("title", "Suggestion")),
                    "detail": str(r.get("detail", "")),
                    "suggested_rewrite": r.get("suggested_rewrite"),
                    "generation_method": method,
                })
            return cleaned, method

    # Deterministic template-based analysis
    method = "deterministic-template"
    recs: list[dict[str, Any]] = []

    if missing_skills:
        top_missing = ", ".join(missing_skills[:6])
        role_label = f" for '{job_title}'" if job_title else ""
        recs.append({
            "category": "Missing Skills",
            "priority": "high",
            "title": f"Address {len(missing_skills)} unverified target skill(s)",
            "detail": (
                f"The following target skills{role_label} were not verified in your resume: {top_missing}. "
                "If you genuinely have experience with any of them, add them explicitly with concrete project or work evidence. "
                "Do not add skills you have not used."
            ),
            "suggested_rewrite": f"Example format: 'Applied [{missing_skills[0]}] to [describe real task], resulting in [describe real outcome].'",
            "generation_method": method,
        })

    summary = candidate.get("summary") or ""
    if not summary or len(summary.strip()) < 50:
        recs.append({
            "category": "Summary",
            "priority": "high",
            "title": "Add a concise, role-focused summary",
            "detail": (
                "A clear 2–3 line professional summary helps recruiters quickly identify your primary stack, "
                "experience level, and domain focus."
            ),
            "suggested_rewrite": (
                f"Template: '[Role Title] with [X years / project focus] building solutions with "
                f"{', '.join(matched_skills[:3]) if matched_skills else '[top skills]'}. Focused on [domain or problem area].'"
            ),
            "generation_method": method,
        })

    experience = candidate.get("experience") or []
    all_highlights = [h for exp in experience for h in exp.get("highlights", [])]
    has_metrics = any(QUANTIFIED_RE.search(h) for h in all_highlights)
    if experience and not has_metrics:
        recs.append({
            "category": "Measurable Achievements",
            "priority": "high",
            "title": "Quantify impact in work experience bullets",
            "detail": (
                "Your experience section contains few or no measurable outcomes (percentages, latency reductions, "
                "dataset sizes, or user impact). Only insert real numbers you can defend in an interview."
            ),
            "suggested_rewrite": "Template: '[Action verb] [system/feature] using [technology], improving [metric] from [baseline] to [result].'",
            "generation_method": method,
        })

    if not experience:
        recs.append({
            "category": "Work Experience",
            "priority": "medium",
            "title": "Work experience section not clearly detected",
            "detail": (
                "No distinct Work Experience section was parsed. Use a clear heading such as 'Experience' or "
                "'Work Experience' with dates (e.g., 2023 – Present) so both reviewers and parsers read roles accurately."
            ),
            "suggested_rewrite": "Heading format: 'Role Title | Company | YYYY – YYYY'",
            "generation_method": method,
        })

    projects = candidate.get("projects") or []
    if not projects:
        recs.append({
            "category": "Projects",
            "priority": "medium",
            "title": "Include relevant technical projects",
            "detail": (
                "Adding 2–3 real projects under a 'Projects' heading with problem statement, tech stack, "
                "and outcome strengthens evidence for skills listed in your summary."
            ),
            "suggested_rewrite": "Template: 'Project Name | Tech Stack — Built [what] to solve [problem]; evaluated using [real metric/test].'",
            "generation_method": method,
        })
    else:
        weak_projects = [p for p in projects if len((p.get("description") or "").strip()) < 45]
        if weak_projects:
            names = ", ".join(p.get("name", "Untitled")[:40] for p in weak_projects[:3])
            recs.append({
                "category": "Project Descriptions",
                "priority": "medium",
                "title": "Expand brief project descriptions",
                "detail": (
                    f"These project entries appear brief: {names}. Clarify your specific contribution, "
                    "architecture choices, technologies used, and how you tested or evaluated the result."
                ),
                "suggested_rewrite": "Template: 'Implemented [module] using [tools]; handled [constraint/edge case]; verified via [testing/evaluation].'",
                "generation_method": method,
            })

    if matched_skills and not missing_skills:
        recs.append({
            "category": "Wording & Clarity",
            "priority": "low",
            "title": "Strong skill alignment — refine evidence placement",
            "detail": (
                "All listed target skills appear in your resume. Ensure your strongest matched skills "
                f"({', '.join(matched_skills[:4])}) appear prominently in your most recent role or project bullets."
            ),
            "suggested_rewrite": None,
            "generation_method": method,
        })

    if not recs:
        recs.append({
            "category": "General Polish",
            "priority": "low",
            "title": "Review formatting and consistency",
            "detail": "Keep bullet tense consistent, verify dates, and ensure core skills are backed by concise technical evidence.",
            "suggested_rewrite": None,
            "generation_method": method,
        })

    return recs, method


# Deterministic interview question bank keyed by normalized skill/topic
QUESTION_BANK: list[dict[str, Any]] = [
    {
        "match_skills": {"python"},
        "category": "Programming",
        "topic": "Python",
        "difficulty": "Intermediate",
        "question": "How do Python's GIL, multiprocessing, and asyncio differ when building data or API services?",
        "reason": "Evaluates practical understanding of concurrency trade-offs in Python backends and ML pipelines.",
        "answer_points": [
            "GIL limits CPU-bound bytecode execution to one thread at a time in CPython.",
            "Use asyncio for high-concurrency I/O-bound workloads (HTTP/DB calls).",
            "Use multiprocessing or native extensions for CPU-bound tasks.",
        ],
    },
    {
        "match_skills": {"fastapi", "flask", "django", "rest apis"},
        "category": "Technical Fundamentals",
        "topic": "API Design & Backend",
        "difficulty": "Intermediate",
        "question": "Walk through how you validate untrusted inputs, handle errors, and design idempotent REST endpoints in a production API.",
        "reason": "Checks reliability and security practices for backend service development.",
        "answer_points": [
            "Schema validation (e.g., Pydantic) with strict types and size limits.",
            "Consistent HTTP status codes (400/404/409/422/500) without leaking stack traces.",
            "Idempotency keys or safe upsert patterns for repeatable operations.",
        ],
    },
    {
        "match_skills": {"sql", "postgresql", "mysql", "sqlite", "mongodb"},
        "category": "Databases",
        "topic": "Database Indexing & Querying",
        "difficulty": "Intermediate",
        "question": "How would you diagnose and optimize a slow query joining large tables in a relational database?",
        "reason": "Assesses practical query tuning, schema indexing, and data modeling skills.",
        "answer_points": [
            "Inspect query execution plans (EXPLAIN / EXPLAIN ANALYZE).",
            "Add selective B-tree or composite indexes aligned with WHERE/JOIN columns.",
            "Avoid N+1 queries, paginate large result sets, and verify index write overhead.",
        ],
    },
    {
        "match_skills": {"scikit-learn", "xgboost", "lightgbm", "machine learning", "feature engineering"},
        "category": "Machine Learning",
        "topic": "Model Evaluation & Leakage",
        "difficulty": "Intermediate",
        "question": "Describe how you prevent data leakage during preprocessing, feature engineering, and cross-validation.",
        "reason": "Verifies disciplined ML experimentation and realistic offline evaluation.",
        "answer_points": [
            "Split train/validation/test sets before fitting scalers, encoders, or imputers.",
            "Wrap transformations inside Pipeline objects within each CV fold.",
            "Respect temporal or group splits when data is time-ordered or entity-grouped.",
        ],
    },
    {
        "match_skills": {"pytorch", "tensorflow", "keras", "deep learning"},
        "category": "Machine Learning",
        "topic": "Deep Learning Training",
        "difficulty": "Advanced",
        "question": "When a neural network performs well on training data but degrades on validation data, what systematic steps do you take?",
        "reason": "Probes debugging skills for generalization, regularization, and data quality.",
        "answer_points": [
            "Audit label quality, class balance, and train/val distribution shift.",
            "Apply regularization (dropout, weight decay, data augmentation, early stopping).",
            "Reduce model capacity or adjust learning rate schedule and monitor loss curves.",
        ],
    },
    {
        "match_skills": {"nlp", "transformers", "hugging face", "embeddings"},
        "category": "NLP",
        "topic": "Semantic Search & Embeddings",
        "difficulty": "Intermediate",
        "question": "When would you choose TF-IDF or BM25 over dense transformer embeddings for text matching, and how might you combine them?",
        "reason": "Tests engineering judgment on lexical vs. semantic retrieval trade-offs.",
        "answer_points": [
            "Lexical methods excel at exact keyword, acronym, and rare term matching with low compute.",
            "Dense embeddings capture paraphrasing and conceptual similarity.",
            "Hybrid retrieval + re-ranking combines precision and recall effectively.",
        ],
    },
    {
        "match_skills": {"llms", "rag", "langchain", "langgraph", "vector databases", "fine-tuning"},
        "category": "Generative AI",
        "topic": "RAG Architecture & Evaluation",
        "difficulty": "Advanced",
        "question": "How do you reduce hallucinations in a RAG pipeline and evaluate retrieval quality separately from generation quality?",
        "reason": "Evaluates applied GenAI engineering rigor beyond basic prompt chaining.",
        "answer_points": [
            "Measure retrieval recall@k / MRR separately from answer faithfulness and relevance.",
            "Tune chunking strategy, metadata filtering, and citation grounding.",
            "Include abstention instructions when retrieved context lacks evidence.",
        ],
    },
    {
        "match_skills": {"docker", "kubernetes", "aws", "azure", "gcp", "ci/cd"},
        "category": "Technical Fundamentals",
        "topic": "Deployment & Containers",
        "difficulty": "Foundational",
        "question": "What practices do you follow to build small, secure Docker images and deploy ML or API services reliably?",
        "reason": "Checks readiness for reproducible deployment and basic DevOps hygiene.",
        "answer_points": [
            "Multi-stage builds, pinned dependency versions, and minimal base images.",
            "Run as non-root user and pass secrets via environment/secret managers, not baked layers.",
            "Configure health checks, resource limits, and structured logging.",
        ],
    },
    {
        "match_skills": {"react", "typescript", "javascript", "next.js", "tailwind css"},
        "category": "Programming",
        "topic": "Frontend Architecture",
        "difficulty": "Intermediate",
        "question": "How do you structure state, API error handling, and loading states cleanly in a TypeScript React application?",
        "reason": "Assesses maintainable frontend engineering practices.",
        "answer_points": [
            "Keep API calls typed in dedicated service modules with consistent error normalization.",
            "Separate server state from local UI state; avoid unnecessary prop drilling.",
            "Provide explicit loading, empty, and error states for every async view.",
        ],
    },
    {
        "match_skills": {"pandas", "numpy", "statistics"},
        "category": "Machine Learning",
        "topic": "Data Processing & Statistics",
        "difficulty": "Foundational",
        "question": "How do you handle missing values, outliers, and class imbalance without distorting downstream statistical metrics?",
        "reason": "Evaluates core analytical rigor on messy real-world datasets.",
        "answer_points": [
            "Investigate missingness mechanism (MCAR/MAR/MNAR) before choosing imputation.",
            "Compare robust summaries (median/IQR) and verify domain validity of outliers.",
            "Use precision-recall/F1 or calibrated thresholds rather than accuracy on imbalanced data.",
        ],
    },
]


def generate_interview_questions(
    job_title: str | None,
    target_skills: list[str],
    candidate_skills: list[str],
    candidate_projects: list[dict[str, Any]],
    max_questions: int = 10,
    use_llm: bool = False,
    llm_consent: bool = False,
) -> tuple[list[dict[str, Any]], str]:
    """
    Generate structured interview questions using optional LLM (with consent) or deterministic templates.
    """
    settings = get_settings()
    if use_llm and llm_consent and settings.llm_configured:
        ctx = {
            "job_title": job_title or "Technical Role",
            "target_skills": target_skills[:12],
            "candidate_skills": candidate_skills[:12],
            "project_names": [p.get("name", "") for p in candidate_projects[:4]],
            "max_questions": max_questions,
        }
        sys_p = (
            "You are a technical interviewer. Generate tailored interview questions strictly as JSON "
            "with key 'questions': array of objects containing category, topic, difficulty "
            "(Foundational|Intermediate|Advanced), question, reason, answer_points (array of 3 concise strings). "
            "Do not use protected characteristics."
        )
        llm_res = _call_openai_compatible_json(sys_p, json.dumps(ctx))
        if llm_res and isinstance(llm_res.get("questions"), list) and llm_res["questions"]:
            method = f"llm:{settings.LLM_MODEL}"
            cleaned = []
            for q in llm_res["questions"][:max_questions]:
                pts = q.get("answer_points") if isinstance(q.get("answer_points"), list) else []
                cleaned.append({
                    "category": str(q.get("category", "Technical Fundamentals")),
                    "topic": str(q.get("topic", "General")),
                    "difficulty": str(q.get("difficulty", "Intermediate")),
                    "question": str(q.get("question", "")),
                    "reason": str(q.get("reason", "")),
                    "answer_points": [str(p) for p in pts[:4]],
                    "generation_method": method,
                })
            return cleaned, method

    method = "deterministic-template"
    combined_lower = {s.lower() for s in target_skills + candidate_skills}
    questions: list[dict[str, Any]] = []

    # 1. Skill-matched bank questions
    for entry in QUESTION_BANK:
        if entry["match_skills"] & combined_lower:
            questions.append({
                "category": entry["category"],
                "topic": entry["topic"],
                "difficulty": entry["difficulty"],
                "question": entry["question"],
                "reason": entry["reason"],
                "answer_points": list(entry["answer_points"]),
                "generation_method": method,
            })

    # 2. Project discussion questions tailored to candidate's actual parsed project names
    for proj in candidate_projects[:2]:
        name = (proj.get("name") or "a recent project").strip()
        techs = proj.get("technologies") or []
        tech_note = f" using {', '.join(techs[:3])}" if techs else ""
        questions.append({
            "category": "Project Discussion",
            "topic": name[:60],
            "difficulty": "Intermediate",
            "question": f"Walk us through your architecture decisions and biggest technical trade-off in '{name}'{tech_note}.",
            "reason": "Explores authentic hands-on ownership and problem-solving on work the candidate documented.",
            "answer_points": [
                "Clear explanation of the problem statement, constraints, and alternatives considered.",
                "Specific individual contribution and failure modes encountered.",
                "How success or correctness was measured and what they would improve next.",
            ],
            "generation_method": method,
        })

    # 3. Missing-skill exploration question
    cand_lower = {s.lower() for s in candidate_skills}
    missing = [s for s in target_skills if s.lower() not in cand_lower]
    if missing:
        focus = missing[0]
        questions.append({
            "category": "Technical Fundamentals",
            "topic": focus,
            "difficulty": "Foundational",
            "question": f"This role involves {focus}, which wasn't highlighted in your resume. How have you approached similar tools, or how would you ramp up on {focus}?",
            "reason": f"Assesses transferability and learning agility for unverified job requirement ({focus}).",
            "answer_points": [
                "Honesty about current familiarity without exaggerating hands-on experience.",
                "Connections to adjacent technologies or fundamentals already mastered.",
                "Concrete plan for validating competence quickly on real tasks.",
            ],
            "generation_method": method,
        })

    # 4. Behavioural questions to round out the set
    behavioural = [
        {
            "category": "Behavioural",
            "topic": "Technical Disagreement & Collaboration",
            "difficulty": "Intermediate",
            "question": "Tell me about a time you disagreed with a teammate or stakeholder on a technical approach. How did you resolve it?",
            "reason": "Evaluates communication clarity, objectivity, and collaborative decision-making.",
            "answer_points": [
                "Framed the disagreement around evidence, trade-offs, and project goals.",
                "Listened to alternative perspectives and tested assumptions.",
                "Committed constructively once a decision was made.",
            ],
        },
        {
            "category": "Behavioural",
            "topic": "Debugging Under Uncertainty",
            "difficulty": "Intermediate",
            "question": "Describe a production or project issue whose root cause wasn't obvious. How did you isolate and fix it?",
            "reason": "Assesses structured troubleshooting and post-incident learning.",
            "answer_points": [
                "Methodical hypothesis testing using logs, metrics, or minimal reproductions.",
                "Root-cause fix rather than masking symptoms.",
                "Follow-up test, guard, or documentation added to prevent recurrence.",
            ],
        },
    ]
    for b in behavioural:
        questions.append({**b, "generation_method": method})

    # If still short, pad with general engineering fundamentals
    if len(questions) < max_questions:
        questions.append({
            "category": "Technical Fundamentals",
            "topic": "System Reliability & Testing",
            "difficulty": "Foundational",
            "question": "How do you decide what to unit test versus integration test on a tight delivery schedule?",
            "reason": "Evaluates pragmatic engineering judgment and quality standards.",
            "answer_points": [
                "Prioritize high-risk business logic and boundary/error conditions.",
                "Use lightweight integration tests for critical end-to-end flows.",
                "Automate regression tests whenever a real bug is fixed.",
            ],
            "generation_method": method,
        })

    return questions[:max_questions], method
