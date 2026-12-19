"""
Explainable, configurable job-fit matching engine.
Safeguards:
- Strips PII (name, email, phone, URLs) before semantic similarity scoring.
- Never uses protected characteristics.
- Missing fields do not imply a candidate lacks a skill (reported as 'missing or unverified').
- Produces transparent component scores and human-readable explanations.
"""

from typing import Any

from app.matching.similarity import similarity_engine
from app.nlp.resume_parser import strip_pii_for_matching
from app.nlp.skill_extractor import canonicalize_skill_list
from app.nlp.skill_taxonomy import SKILL_TAXONOMY


def _build_alias_to_canonical() -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in SKILL_TAXONOMY:
        mapping[item["name"].lower()] = item["name"]
        for alias in item["aliases"]:
            mapping[alias.lower()] = item["name"]
    return mapping


ALIAS_MAP = _build_alias_to_canonical()


def _normalize_skill(skill: str) -> str:
    s = skill.strip()
    return ALIAS_MAP.get(s.lower(), s).lower()


def _match_skill_list(
    target_skills: list[str],
    candidate_skills_by_key: dict[str, dict[str, Any]],
) -> tuple[list[str], list[str], dict[str, Any], float]:
    """
    Returns (matched, missing_or_unverified, evidence_map, score_0_to_100).
    Explicit matches get 1.0 credit, inferred matches get 0.7 credit.
    If target_skills is empty, returns neutral 100.0 (no penalty for unspecified requirements).
    """
    cleaned_targets = canonicalize_skill_list(target_skills)
    if not cleaned_targets:
        return [], [], {}, 100.0

    matched: list[str] = []
    missing: list[str] = []
    evidence: dict[str, Any] = {}
    credit = 0.0

    for target in cleaned_targets:
        key = _normalize_skill(target)
        cand_skill = candidate_skills_by_key.get(key)
        if cand_skill:
            matched.append(target)
            is_explicit = bool(cand_skill.get("is_explicit", True))
            credit += 1.0 if is_explicit else 0.7
            evidence[target] = {
                "match_type": cand_skill.get("match_type", "exact"),
                "is_explicit": is_explicit,
                "confidence": cand_skill.get("confidence", 1.0),
                "snippet": cand_skill.get("evidence") or "Found in candidate resume.",
            }
        else:
            missing.append(target)

    score = round(min(100.0, (credit / len(cleaned_targets)) * 100.0), 1)
    return matched, missing, evidence, score


def _score_experience(required_years: float | None, candidate_years: float | None) -> float:
    """
    Score experience relevance without harshly penalizing missing/unparsed fields.
    """
    if required_years is None or required_years <= 0:
        # Neutral-to-positive baseline when job doesn't specify minimum years
        return 80.0 if candidate_years is None else min(100.0, 75.0 + min(candidate_years, 5.0) * 5.0)
    if candidate_years is None:
        # Uncertain / not parsed — neutral baseline rather than assuming 0 years
        return 50.0
    if candidate_years >= required_years:
        return 100.0
    ratio = candidate_years / required_years
    return round(max(15.0, min(100.0, ratio * 95.0)), 1)


def _score_projects(projects: list[dict[str, Any]], target_skills_lower: set[str]) -> float:
    if not projects:
        # Missing projects section does not prove lack of ability
        return 45.0
    if not target_skills_lower:
        return min(100.0, 60.0 + len(projects) * 15.0)

    overlap_hits = 0
    for proj in projects:
        proj_techs = {t.lower() for t in proj.get("technologies", [])}
        proj_text = f"{proj.get('name', '')} {proj.get('description', '')}".lower()
        for skill in target_skills_lower:
            if skill in proj_techs or skill in proj_text:
                overlap_hits += 1

    # Normalize: 3+ relevant skill mentions across projects earns full credit
    base = 50.0
    bonus = min(50.0, overlap_hits * 12.5)
    return round(min(100.0, base + bonus), 1)


def _build_explanation(
    overall_score: float,
    matched_req: list[str],
    missing_req: list[str],
    matched_pref: list[str],
    semantic_score: float,
    scoring_method: str,
    required_years: float | None,
    candidate_years: float | None,
) -> str:
    parts: list[str] = []
    if matched_req:
        top_matched = ", ".join(matched_req[:6])
        parts.append(f"Demonstrates {len(matched_req)} matched required skill(s): {top_matched}.")
    if missing_req:
        top_missing = ", ".join(missing_req[:5])
        parts.append(f"Missing or unverified required skill(s) in the supplied document: {top_missing}.")
    if matched_pref:
        parts.append(f"Also aligns with {len(matched_pref)} preferred skill(s): {', '.join(matched_pref[:4])}.")
    if required_years is not None:
        if candidate_years is None:
            parts.append(
                f"Job asks for ~{required_years:g} yrs experience; years of experience could not be reliably verified from resume dates."
            )
        elif candidate_years >= required_years:
            parts.append(
                f"Estimated experience (~{candidate_years:g} yrs) meets or exceeds the {required_years:g} yr benchmark."
            )
        else:
            parts.append(
                f"Estimated experience (~{candidate_years:g} yrs) is below the {required_years:g} yr benchmark; verify project depth manually."
            )
    method_label = "semantic embeddings" if scoring_method.startswith("sentence-transformers") else "TF-IDF cosine similarity fallback"
    parts.append(f"Content similarity scored {semantic_score:.1f}/100 using {method_label}. Overall configurable job-fit indicator: {overall_score:.1f}/100.")
    return " ".join(parts)


def compute_job_candidate_match(
    job_data: dict[str, Any],
    candidate_data: dict[str, Any],
    raw_resume_text: str,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """
    Calculate transparent match result between a job and a candidate.
    """
    w = weights or {
        "required_skills": 0.45,
        "preferred_skills": 0.15,
        "semantic_similarity": 0.20,
        "experience": 0.15,
        "projects": 0.05,
    }

    cand_skills_map: dict[str, dict[str, Any]] = {}
    for sk in candidate_data.get("skills", []):
        key = _normalize_skill(sk["skill_name"])
        existing = cand_skills_map.get(key)
        # Keep explicit/higher confidence match if duplicates exist
        if not existing or (sk.get("is_explicit") and not existing.get("is_explicit")) or sk.get("confidence", 0) > existing.get("confidence", 0):
            cand_skills_map[key] = sk

    req_skills = job_data.get("required_skills", [])
    pref_skills = job_data.get("preferred_skills", [])

    matched_req, missing_req, ev_req, req_score = _match_skill_list(req_skills, cand_skills_map)
    matched_pref, missing_pref, ev_pref, pref_score = _match_skill_list(pref_skills, cand_skills_map)

    # Strip PII before computing semantic similarity
    clean_resume = strip_pii_for_matching(
        raw_resume_text,
        email=candidate_data.get("email"),
        phone=candidate_data.get("phone"),
        full_name=candidate_data.get("full_name"),
    )
    job_text = " ".join(
        [
            job_data.get("title", ""),
            job_data.get("description", ""),
            " ".join(req_skills),
            " ".join(pref_skills),
        ]
    )
    raw_sim, backend_used = similarity_engine.compute_similarity(job_text, clean_resume)
    # Rescale TF-IDF cosine mildly because exact doc-to-resume TF-IDF rarely exceeds 0.65
    if backend_used == "tfidf-cosine-fallback":
        semantic_score = round(min(100.0, (raw_sim / 0.55) * 100.0) if raw_sim > 0 else 0.0, 1)
    else:
        semantic_score = round(max(0.0, min(100.0, raw_sim * 100.0)), 1)

    req_years = job_data.get("min_experience_years")
    cand_years = candidate_data.get("estimated_experience_years")
    exp_score = _score_experience(req_years, cand_years)

    target_lower = {_normalize_skill(s) for s in req_skills + pref_skills}
    proj_score = _score_projects(candidate_data.get("projects", []), target_lower)

    overall = (
        req_score * w["required_skills"]
        + pref_score * w["preferred_skills"]
        + semantic_score * w["semantic_similarity"]
        + exp_score * w["experience"]
        + proj_score * w["projects"]
    )
    overall_score = round(max(0.0, min(100.0, overall)), 1)

    evidence = {**ev_req, **ev_pref}
    explanation = _build_explanation(
        overall_score=overall_score,
        matched_req=matched_req,
        missing_req=missing_req,
        matched_pref=matched_pref,
        semantic_score=semantic_score,
        scoring_method=backend_used,
        required_years=req_years,
        candidate_years=cand_years,
    )

    return {
        "overall_score": overall_score,
        "required_skill_score": req_score,
        "preferred_skill_score": pref_score,
        "semantic_score": semantic_score,
        "experience_score": exp_score,
        "project_score": proj_score,
        "matched_required_skills": matched_req,
        "missing_required_skills": missing_req,
        "matched_preferred_skills": matched_pref,
        "missing_preferred_skills": missing_pref,
        "evidence": evidence,
        "explanation": explanation,
        "scoring_method": backend_used,
        "weights_used": w,
    }
