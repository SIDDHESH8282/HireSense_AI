"""
Skill extraction engine with:
- Case-insensitive word-boundary matching (prevents substring false positives like 'R' in 'React' or 'C' in 'CSS')
- Alias resolution
- Controlled fuzzy matching via RapidFuzz for typos/minor variants
- Explicit vs inferred skill tagging
- Evidence snippet extraction
"""

import re
from typing import Any

from rapidfuzz import fuzz

from app.nlp.skill_taxonomy import SKILL_TAXONOMY, SkillDefinition

# Skills that are very short or collide with common English words require strict matching
STRICT_EXACT_SKILLS = {"c", "r", "go", "py", "ts", "js", "tf", "ml", "ai", "s3", "ec2", "aks", "eks", "ner", "cnn", "rnn", "xgb", "gql", "rtk", "iac", "drf"}
# Terms that should be matched case-sensitively when single-letter
CASE_SENSITIVE_SINGLE = {"R", "C"}


def _split_into_lines_and_snippets(text: str) -> list[str]:
    raw_lines = re.split(r"[\r\n]+", text)
    snippets: list[str] = []
    for line in raw_lines:
        clean = re.sub(r"\s+", " ", line).strip(" •-–—\t*")
        if clean:
            snippets.append(clean)
    return snippets


def _build_boundary_pattern(term: str, case_sensitive: bool = False) -> re.Pattern[str]:
    escaped = re.escape(term)
    # Use custom boundary allowing +, #, ., / inside or next to skill names without matching inside words
    pattern = rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern, flags)


def _find_evidence_snippet(snippets: list[str], pattern: re.Pattern[str], max_len: int = 180) -> str | None:
    for snip in snippets:
        match = pattern.search(snip)
        if match:
            if len(snip) <= max_len:
                return snip
            start = max(0, match.start() - 60)
            end = min(len(snip), match.end() + 80)
            prefix = "..." if start > 0 else ""
            suffix = "..." if end < len(snip) else ""
            return f"{prefix}{snip[start:end].strip()}{suffix}"
    return None


def _tokenize_candidate_phrases(text: str) -> set[str]:
    """Generate clean 1-gram and 2-gram alphanumeric tokens for fuzzy typo recovery."""
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9+#.\-/]{2,}", text)
    phrases: set[str] = set()
    for i, tok in enumerate(tokens):
        low = tok.lower().strip(".,;:/()-")
        if len(low) >= 4:
            phrases.add(low)
        if i + 1 < len(tokens):
            nxt = tokens[i + 1].lower().strip(".,;:/()-")
            if len(low) >= 2 and len(nxt) >= 2:
                phrases.add(f"{low} {nxt}")
    return phrases


def _normalize_special_cases(term: str, text: str) -> bool:
    """Prevent common false positives for short skills."""
    if term == "Go":
        # Require capitalized Go or GoLang context, avoid English verb "go to"
        return bool(re.search(r"(?<![A-Za-z0-9_])Go(?:\s+(?:language|developer|engineer|backend|microservices|lang)|[,;/|)])", text))
    if term == "R":
        return bool(re.search(r"(?<![A-Za-z0-9_])R(?:\s*(?:,|/|\||and|\)|programming|language|studio|shiny|ggplot|dplyr))", text))
    if term == "C":
        return bool(re.search(r"(?<![A-Za-z0-9_])C(?:\s*(?:,|/|\||and|programming|language|embedded|systems|\)))", text))
    return True


def _fuzzy_match_skill(
    skill_def: SkillDefinition,
    phrases: set[str],
    snippets: list[str],
) -> tuple[bool, float, str | None]:
    canonical = skill_def["name"]
    low_canon = canonical.lower()
    if len(low_canon) < 6 or low_canon in STRICT_EXACT_SKILLS:
        return False, 0.0, None

    best_score = 0.0
    best_phrase = None
    for phrase in phrases:
        if abs(len(phrase) - len(low_canon)) > 2:
            continue
        score = fuzz.ratio(low_canon, phrase)
        if score >= 88 and score > best_score:
            # Verify it isn't just a common unrelated English word
            if phrase == low_canon:
                continue
            best_score = score
            best_phrase = phrase

    if best_phrase:
        pat = _build_boundary_pattern(best_phrase)
        evidence = _find_evidence_snippet(snippets, pat)
        return True, round(best_score / 100.0, 2), evidence
    return False, 0.0, None


def extract_skills(
    text: str,
    include_inferred: bool = True,
    enable_fuzzy: bool = True,
) -> list[dict[str, Any]]:
    """
    Extract canonical technical skills from text.
    Returns list of dicts with:
      skill_name, category, match_type, is_explicit, confidence, evidence
    """
    if not text or not text.strip():
        return []

    snippets = _split_into_lines_and_snippets(text)
    found: dict[str, dict[str, Any]] = {}
    phrases: set[str] | None = None

    for skill_def in SKILL_TAXONOMY:
        name = skill_def["name"]
        category = skill_def["category"]

        # 1. Exact canonical match
        if name in CASE_SENSITIVE_SINGLE or name == "Go":
            if _normalize_special_cases(name, text):
                pat = _build_boundary_pattern(name, case_sensitive=True)
                ev = _find_evidence_snippet(snippets, pat)
                if ev:
                    found[name] = {
                        "skill_name": name,
                        "category": category,
                        "match_type": "exact",
                        "is_explicit": True,
                        "confidence": 0.95,
                        "evidence": ev,
                    }
                    continue
        else:
            pat = _build_boundary_pattern(name)
            ev = _find_evidence_snippet(snippets, pat)
            if ev:
                found[name] = {
                    "skill_name": name,
                    "category": category,
                    "match_type": "exact",
                    "is_explicit": True,
                    "confidence": 1.0,
                    "evidence": ev,
                }
                continue

        # 2. Alias match
        matched_alias = False
        for alias in skill_def["aliases"]:
            if len(alias) <= 2 and alias.lower() in {"py", "ts", "js", "tf", "ml"}:
                # Require uppercase for 2-letter acronyms except py/js/ts in list notation
                pat = _build_boundary_pattern(alias, case_sensitive=True)
                ev = _find_evidence_snippet(snippets, pat)
                if not ev:
                    pat_upper = _build_boundary_pattern(alias.upper(), case_sensitive=True)
                    ev = _find_evidence_snippet(snippets, pat_upper)
            else:
                pat = _build_boundary_pattern(alias)
                ev = _find_evidence_snippet(snippets, pat)
            if ev:
                found[name] = {
                    "skill_name": name,
                    "category": category,
                    "match_type": "alias",
                    "is_explicit": True,
                    "confidence": 0.92,
                    "evidence": ev,
                }
                matched_alias = True
                break

        if matched_alias:
            continue

        # 3. Controlled fuzzy match (typo tolerance for longer technical terms)
        if enable_fuzzy:
            if phrases is None:
                phrases = _tokenize_candidate_phrases(text)
            is_fuzzy, conf, ev = _fuzzy_match_skill(skill_def, phrases, snippets)
            if is_fuzzy and ev:
                found[name] = {
                    "skill_name": name,
                    "category": category,
                    "match_type": "fuzzy",
                    "is_explicit": True,
                    "confidence": conf,
                    "evidence": ev,
                }

    # 4. Inferred skills based on explicit skills
    if include_inferred:
        taxonomy_map = {s["name"]: s for s in SKILL_TAXONOMY}
        explicit_names = list(found.keys())
        for explicit_name in explicit_names:
            skill_def = taxonomy_map.get(explicit_name)
            if not skill_def:
                continue
            for implied in skill_def.get("implies", []):
                if implied not in found and implied in taxonomy_map:
                    imp_def = taxonomy_map[implied]
                    found[implied] = {
                        "skill_name": implied,
                        "category": imp_def["category"],
                        "match_type": "inferred",
                        "is_explicit": False,
                        "confidence": 0.65,
                        "evidence": f"Inferred from explicit skill: {explicit_name}",
                    }

    # Sort: explicit first, then higher confidence, then alphabetically
    return sorted(
        found.values(),
        key=lambda x: (not x["is_explicit"], -x["confidence"], x["skill_name"].lower()),
    )


def canonicalize_skill_list(skills: list[str]) -> list[str]:
    """Normalize user-entered or extracted skill strings against taxonomy while preserving custom skills."""
    lookup: dict[str, str] = {}
    for item in SKILL_TAXONOMY:
        lookup[item["name"].lower()] = item["name"]
        for alias in item["aliases"]:
            lookup[alias.lower()] = item["name"]

    result: list[str] = []
    seen: set[str] = set()
    for raw in skills:
        clean = raw.strip()
        if not clean:
            continue
        canon = lookup.get(clean.lower(), clean)
        key = canon.lower()
        if key not in seen:
            seen.add(key)
            result.append(canon)
    return result
