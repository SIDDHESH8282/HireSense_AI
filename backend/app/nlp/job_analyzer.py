"""
Job description analyzer that extracts structured potential requirements:
- required vs preferred skills (does NOT assume every mentioned skill is mandatory)
- minimum experience years
- responsibilities
- education requirements
"""

import re
from typing import Any

from app.nlp.skill_extractor import extract_skills

PREFERRED_MARKERS = [
    "preferred", "nice to have", "nice-to-have", "bonus", "plus", "good to have",
    "desirable", "optional", "advantage", "familiarity with", "exposure to",
]
REQUIRED_MARKERS = [
    "required", "requirements", "must have", "must-have", "qualifications",
    "essential", "minimum qualifications", "what you bring", "skills required",
    "mandatory", "proficient in", "strong experience",
]
RESPONSIBILITY_MARKERS = [
    "responsibilities", "what you will do", "what you'll do", "role overview",
    "key duties", "your role", "day-to-day",
]
EDUCATION_MARKERS = [
    "bachelor", "master", "ph.d", "phd", "degree", "b.tech", "m.tech", "b.s.", "m.s.",
    "computer science", "data science", "related field", "engineering degree",
]

MIN_EXP_RE = re.compile(
    r"\b(\d{1,2})\s*(?:\+|-\s*\d{1,2})?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:experience|relevant|hands-on|professional|industry)",
    re.IGNORECASE,
)


def _split_jd_sections(description: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {
        "general": [],
        "required": [],
        "preferred": [],
        "responsibilities": [],
    }
    current = "general"
    for raw_line in description.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            continue
        low = line.lower().strip(":-*• ")
        if len(line) <= 60:
            if any(marker in low for marker in PREFERRED_MARKERS):
                current = "preferred"
                continue
            if any(marker in low for marker in RESPONSIBILITY_MARKERS):
                current = "responsibilities"
                continue
            if any(marker in low for marker in REQUIRED_MARKERS):
                current = "required"
                continue
        sections[current].append(line)
    return sections


def extract_job_requirements(description: str) -> dict[str, Any]:
    """
    Extract potential job requirements from a free-text job description.
    Users can review and edit all fields before matching.
    """
    sections = _split_jd_sections(description)

    required_text = "\n".join(sections["required"])
    preferred_text = "\n".join(sections["preferred"])
    general_text = "\n".join(sections["general"] + sections["responsibilities"])

    req_detected = extract_skills(required_text, include_inferred=False, enable_fuzzy=False)
    pref_detected = extract_skills(preferred_text, include_inferred=False, enable_fuzzy=False)
    all_detected = extract_skills(description, include_inferred=False, enable_fuzzy=True)

    required_skills: list[str] = [s["skill_name"] for s in req_detected]
    req_set = {s.lower() for s in required_skills}

    preferred_skills: list[str] = []
    pref_set: set[str] = set()
    for s in pref_detected:
        name = s["skill_name"]
        if name.lower() not in req_set:
            preferred_skills.append(name)
            pref_set.add(name.lower())

    # If a skill appears only in general/responsibilities text, check sentence-level phrasing
    for line in (general_text.splitlines() if general_text else []):
        low = line.lower()
        line_skills = extract_skills(line, include_inferred=False, enable_fuzzy=False)
        is_pref_line = any(m in low for m in PREFERRED_MARKERS)
        is_req_line = any(m in low for m in ("must", "required", "essential", "strong", "proficient"))
        for s in line_skills:
            name = s["skill_name"]
            low_name = name.lower()
            if low_name in req_set or low_name in pref_set:
                continue
            if is_pref_line:
                preferred_skills.append(name)
                pref_set.add(low_name)
            elif is_req_line:
                required_skills.append(name)
                req_set.add(low_name)

    # Fallback: if JD had no explicit section headings at all, put skills into required vs preferred cautiously
    if not required_skills and not preferred_skills and all_detected:
        names = [s["skill_name"] for s in all_detected]
        split_idx = min(6, max(1, (len(names) + 1) // 2))
        required_skills = names[:split_idx]
        preferred_skills = names[split_idx:]

    # Minimum experience extraction
    exp_matches = [float(m.group(1)) for m in MIN_EXP_RE.finditer(description)]
    valid_exp = [e for e in exp_matches if 0 < e <= 25]
    min_experience_years = min(valid_exp) if valid_exp else None

    # Responsibilities bullets
    responsibilities: list[str] = []
    for line in sections["responsibilities"]:
        clean = line.lstrip("•-*–—▪ ").strip()
        if len(clean) >= 12:
            responsibilities.append(clean)
    responsibilities = responsibilities[:10]

    # Education requirements
    education_requirements: list[str] = []
    for raw_line in description.splitlines():
        clean = raw_line.lstrip("•-*–—▪ ").strip()
        if not clean or len(clean) > 220:
            continue
        low = clean.lower()
        if any(kw in low for kw in EDUCATION_MARKERS) and len(clean) >= 10:
            if clean not in education_requirements:
                education_requirements.append(clean)
    education_requirements = education_requirements[:5]

    return {
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "min_experience_years": min_experience_years,
        "responsibilities": responsibilities,
        "education_requirements": education_requirements,
        "all_detected_skills": all_detected,
    }
