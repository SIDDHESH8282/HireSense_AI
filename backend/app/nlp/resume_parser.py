"""
Deterministic + NLP-assisted resume field parser.
Returns None for uncertain fields rather than fabricating information.
Never extracts or stores protected characteristics (age, gender, religion, caste, ethnicity, disability).
"""

import re
from datetime import datetime
from typing import Any

from app.nlp.skill_extractor import extract_skills

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)\d{3,5}[\s.-]?\d{3,5}(?!\d)"
)
YEARS_EXP_RE = re.compile(
    r"\b(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?\s+(?:professional\s+|industry\s+|relevant\s+|work\s+|software\s+|engineering\s+|ml\s+|ai\s+)?experience\b",
    re.IGNORECASE,
)
DATE_RANGE_RE = re.compile(
    r"\b((?:19|20)\d{2})\s*[-–—to]+\s*((?:19|20)\d{2}|present|current|now)\b",
    re.IGNORECASE,
)

SECTION_HEADERS = {
    "summary": {"summary", "profile", "objective", "about", "about me", "professional summary", "career objective"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tech stack", "tools & technologies", "key skills"},
    "experience": {"experience", "work experience", "employment", "employment history", "professional experience", "work history", "internships"},
    "education": {"education", "academic background", "academics", "qualifications"},
    "projects": {"projects", "selected projects", "key projects", "personal projects", "academic projects", "notable projects"},
    "certifications": {"certifications", "certificates", "licenses", "licenses & certifications", "credentials", "courses & certifications"},
}

DEGREE_KEYWORDS = [
    "b.tech", "btech", "b.e.", "b.e", "bachelor", "b.sc", "bsc", "b.s.", "bs ",
    "m.tech", "mtech", "m.e.", "master", "m.sc", "msc", "m.s.", "ms ", "mba",
    "ph.d", "phd", "doctorate", "associate degree", "diploma",
]


def _clean_line(line: str) -> str:
    return re.sub(r"\s+", " ", line).strip()


def _detect_section(line: str) -> str | None:
    stripped = re.sub(r"[:\-–—|*#]", "", line).strip().lower()
    if len(stripped) > 40 or not stripped:
        return None
    for section, names in SECTION_HEADERS.items():
        if stripped in names:
            return section
    return None


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = _clean_line(raw_line)
        if not line:
            continue
        detected = _detect_section(line)
        if detected:
            current = detected
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _extract_name(header_lines: list[str], email: str | None) -> str | None:
    skip_words = {
        "resume", "curriculum", "vitae", "cv", "summary", "profile",
        "linkedin", "github", "portfolio", "email", "phone", "mobile", "address",
    }
    for line in header_lines[:5]:
        low = line.lower()
        if email and email.lower() in low:
            continue
        if any(ch in line for ch in ("@", "http://", "https://", "www.", "|", "•")):
            continue
        if any(sw in low.split() for sw in skip_words):
            continue
        if re.search(r"\d{3,}", line):
            continue
        words = line.split()
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z][A-Za-z'.-]*$", w) for w in words):
            # Convert ALL CAPS names cleanly
            return line.title() if line.isupper() else line
    return None


def _extract_phone(text: str) -> str | None:
    for match in PHONE_RE.finditer(text[:600]):
        candidate = match.group(0).strip()
        digits = re.sub(r"\D", "", candidate)
        if 10 <= len(digits) <= 15:
            # Exclude bare year ranges like 2020-2024
            if not re.match(r"^(19|20)\d{2}[\s.-]+(19|20)\d{2}$", candidate):
                return candidate
    return None


def _estimate_experience_years(text: str, experience_lines: list[str]) -> float | None:
    # 1. Explicit mention like "4+ years of experience"
    matches = [float(m.group(1)) for m in YEARS_EXP_RE.finditer(text)]
    if matches:
        valid = [m for m in matches if 0 < m <= 40]
        if valid:
            return round(max(valid), 1)

    # 2. Estimate from date ranges within the experience section only
    if not experience_lines:
        return None
    exp_text = "\n".join(experience_lines)
    current_year = datetime.now().year
    intervals: list[tuple[int, int]] = []
    for m in DATE_RANGE_RE.finditer(exp_text):
        start_y = int(m.group(1))
        end_raw = m.group(2).lower()
        end_y = current_year if end_raw in {"present", "current", "now"} else int(end_raw)
        if 1985 <= start_y <= current_year and start_y <= end_y <= current_year + 1:
            intervals.append((start_y, end_y))

    if not intervals:
        return None

    # Merge overlapping intervals so concurrent roles aren't double-counted
    intervals.sort()
    merged: list[list[int]] = [[intervals[0][0], intervals[0][1]]]
    for start, end in intervals[1:]:
        if start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])

    total_years = sum(max(0.5, end - start) for start, end in merged)
    return round(min(total_years, 40.0), 1) if total_years > 0 else None


def _parse_experience_entries(lines: list[str]) -> list[dict[str, Any]]:
    if not lines:
        return []
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for line in lines:
        is_bullet = line.startswith(("•", "-", "*", "–", "—", "▪"))
        clean = line.lstrip("•-*–—▪ ").strip()
        if not clean:
            continue
        has_date = bool(DATE_RANGE_RE.search(clean))
        if not is_bullet and (has_date or current is None or len(clean) < 75 and "|" in clean):
            if current:
                entries.append(current)
            date_match = DATE_RANGE_RE.search(clean)
            period = date_match.group(0) if date_match else None
            title = DATE_RANGE_RE.sub("", clean).strip(" |-–—,") if date_match else clean
            current = {
                "title": title or clean,
                "period": period,
                "highlights": [],
            }
        elif current is not None:
            current["highlights"].append(clean)
        else:
            current = {"title": clean, "period": None, "highlights": []}

    if current:
        entries.append(current)
    return entries[:12]


def _parse_projects(lines: list[str]) -> list[dict[str, Any]]:
    if not lines:
        return []
    projects: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for line in lines:
        is_bullet = line.startswith(("•", "-", "*", "–", "—", "▪"))
        clean = line.lstrip("•-*–—▪ ").strip()
        if not clean:
            continue
        # Treat short non-bullet lines (or lines with " - " / "|") as project headers
        looks_like_header = (not is_bullet) and (
            current is None or (len(clean) <= 90 and not clean.endswith("."))
        )
        if looks_like_header:
            if current:
                projects.append(current)
            current = {"name": clean, "description": "", "technologies": []}
        elif current is not None:
            current["description"] = f"{current['description']} {clean}".strip()

    if current:
        projects.append(current)

    for proj in projects:
        combined = f"{proj['name']} {proj['description']}"
        skills = extract_skills(combined, include_inferred=False, enable_fuzzy=False)
        proj["technologies"] = [s["skill_name"] for s in skills]

    return projects[:12]


def _parse_education(lines: list[str]) -> list[dict[str, Any]]:
    if not lines:
        return []
    items: list[dict[str, Any]] = []
    for line in lines:
        clean = line.lstrip("•-*–—▪ ").strip()
        if not clean:
            continue
        low = clean.lower()
        year_match = re.search(r"\b(19|20)\d{2}\b", clean)
        is_degree = any(kw in low for kw in DEGREE_KEYWORDS)
        if is_degree or year_match or len(items) == 0:
            items.append({
                "degree_or_entry": clean,
                "year": year_match.group(0) if year_match else None,
            })
        elif items:
            items[-1]["degree_or_entry"] += f" — {clean}"
    return items[:6]


def _parse_certifications(lines: list[str]) -> list[str]:
    certs: list[str] = []
    for line in lines:
        clean = line.lstrip("•-*–—▪ ").strip()
        if 3 <= len(clean) <= 180:
            certs.append(clean)
    return certs[:12]


def parse_resume_text(raw_text: str) -> dict[str, Any]:
    """
    Parse raw extracted resume text into structured candidate fields + extracted skills.
    Uncertain fields return None rather than fabricated guesses.
    """
    sections = _split_sections(raw_text)
    header_lines = sections.get("header", [])

    email_match = EMAIL_RE.search(raw_text)
    email = email_match.group(0) if email_match else None
    phone = _extract_phone(raw_text)
    full_name = _extract_name(header_lines, email)

    summary_lines = sections.get("summary", [])
    summary = " ".join(summary_lines).strip() if summary_lines else None
    if summary and len(summary) > 1000:
        summary = summary[:1000].rsplit(" ", 1)[0] + "..."

    experience_lines = sections.get("experience", [])
    experience = _parse_experience_entries(experience_lines)
    projects = _parse_projects(sections.get("projects", []))
    education = _parse_education(sections.get("education", []))
    certifications = _parse_certifications(sections.get("certifications", []))
    estimated_years = _estimate_experience_years(raw_text, experience_lines)

    skills = extract_skills(raw_text, include_inferred=True, enable_fuzzy=True)
    technologies = [s["skill_name"] for s in skills if s["is_explicit"]]

    return {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "summary": summary,
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "technologies": technologies,
        "estimated_experience_years": estimated_years,
        "skills": skills,
    }


def strip_pii_for_matching(raw_text: str, email: str | None = None, phone: str | None = None, full_name: str | None = None) -> str:
    """
    Remove personal contact details from text before semantic similarity scoring
    so matching relies only on professional content (skills, experience, projects).
    """
    cleaned = EMAIL_RE.sub(" ", raw_text)
    cleaned = PHONE_RE.sub(" ", cleaned)
    if email:
        cleaned = cleaned.replace(email, " ")
    if phone:
        cleaned = cleaned.replace(phone, " ")
    if full_name:
        cleaned = re.sub(re.escape(full_name), " ", cleaned, flags=re.IGNORECASE)
    # Remove URLs containing personal handles
    cleaned = re.sub(r"https?://\S+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned
