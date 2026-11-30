from collections import Counter
from datetime import date
from typing import Any

from app.core.config import GPA_THRESHOLDS, SEVEN_PLUS_SEES_ALL
from app.services.gpa import bs_marks_to_g4, to_g4

IELTS_CAPS = {"not_taking": 0, "taking_6": 1, "taking_7": 2, "taking_8": 3}
LEVEL_ALIASES = {
    "bachelor": "Undergraduate",
    "bachelors": "Undergraduate",
    "bachelor's": "Undergraduate",
    "bachelor's degree": "Undergraduate",
    "bachelors degree": "Undergraduate",
    "bachelor's (undergraduate)": "Undergraduate",
    "undergrad": "Undergraduate",
    "undergraduate": "Undergraduate",
    "undergraduate degree": "Undergraduate",
    "bs": "Undergraduate",
    "b.s": "Undergraduate",
    "master": "Master",
    "masters": "Master",
    "master's": "Master",
    "master's degree": "Master",
    "masters degree": "Master",
    "ms": "Master",
    "m.s": "Master",
    "msc": "Master",
    "m.sc": "Master",
    "postgraduate": "Master",
    "phd": "PhD",
    "ph.d": "PhD",
    "ph.d.": "PhD",
    "doctorate": "PhD",
    "doctoral": "PhD",
}
GENERAL_FIELD = "General / Any Field of Study"
COUNTRY_ALIASES = {
    "usa": "United States",
    "u.s.": "United States",
    "u.s.a.": "United States",
    "united states of america": "United States",
    "uk": "United Kingdom",
    "u.k.": "United Kingdom",
    "great britain": "United Kingdom",
    "korea, republic of": "South Korea",
    "republic of korea": "South Korea",
    "south korea": "South Korea",
    "taiwan, province of china": "Taiwan",
    "czechia": "Czech Republic",
    "uae": "United Arab Emirates",
    "u.a.e.": "United Arab Emirates",
    "hong kong sar": "Hong Kong",
    "macau": "Macao",
}
FIELD_ALIASES = {
    "engineering": "Engineering & Technology",
    "technology": "Engineering & Technology",
    "computer science": "Engineering & Technology",
    "it": "Engineering & Technology",
    "social science": "Social Sciences",
    "social sciences": "Social Sciences",
    "natural science": "Natural Sciences",
    "natural sciences": "Natural Sciences",
    "science": "Natural Sciences",
    "business": "Business & Economics",
    "economics": "Business & Economics",
    "business and economics": "Business & Economics",
    "health": "Health & Medical Sciences",
    "medical": "Health & Medical Sciences",
    "medicine": "Health & Medical Sciences",
    "arts": "Arts & Humanities",
    "humanities": "Arts & Humanities",
    "general": GENERAL_FIELD,
    "any": GENERAL_FIELD,
}


def _normalize(value: object | None) -> str:
    return " ".join(str(value or "").strip().lower().replace("’", "'").split())


def canonical_level(level: str | None) -> str | None:
    if level is None:
        return None
    normalized = _normalize(level)
    canonical = LEVEL_ALIASES.get(normalized)
    return canonical if canonical is not None else level.strip()


def _resolve_countries(requested: list[str], available: set[str]) -> set[str]:
    if not requested:
        return set()
    by_name = {_normalize(name): name for name in available}
    resolved: set[str] = set()
    for raw in requested:
        key = _normalize(raw)
        direct = by_name.get(key)
        if direct:
            resolved.add(direct)
            continue
        alias = COUNTRY_ALIASES.get(key)
        canonical = by_name.get(_normalize(alias)) if alias else None
        if canonical:
            resolved.add(canonical)
    return resolved


def _resolve_fields(requested: list[str], available: set[str]) -> set[str]:
    if not requested:
        return set()
    by_name = {_normalize(name): name for name in available}
    resolved: set[str] = set()
    for raw in requested:
        key = _normalize(raw)
        direct = by_name.get(key)
        if direct:
            resolved.add(direct)
            continue
        alias = FIELD_ALIASES.get(key)
        canonical = by_name.get(_normalize(alias)) if alias else None
        if canonical:
            resolved.add(canonical)
    return resolved


def profile_g4(profile: Any) -> float | None:
    value = _get(profile, "gpa_4_equivalent")
    if value is not None:
        return float(value)
    obtained = _get(profile, "bs_marks_obtained")
    total = _get(profile, "bs_marks_total")
    if obtained is not None and total:
        return bs_marks_to_g4(float(obtained), float(total))
    value = _get(profile, "gpa_value")
    scale = _get(profile, "gpa_scale")
    if value is None or scale is None:
        return None
    return to_g4(str(scale), float(value))


def gpa_cap(profile: Any) -> int:
    g4 = profile_g4(profile)
    if g4 is None:
        return 3
    level = canonical_level(_get(profile, "target_level"))
    threshold_1, threshold_2 = GPA_THRESHOLDS.get(level or "", (3.2, 3.6))
    if g4 < threshold_1:
        return 1
    if g4 < threshold_2:
        return 2
    return 3


def final_tier_cap(profile: Any) -> int:
    status = _get(profile, "ielts_status")
    ielts_cap = IELTS_CAPS.get(status, 3)
    if status == "taking_7" and SEVEN_PLUS_SEES_ALL:
        ielts_cap = 3
    if status == "not_taking":
        return 0
    return min(ielts_cap, gpa_cap(profile))


def _as_list(value: Any) -> list[str]:
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [value]
    return []


def match_scholarships(
    scholarships: list[Any],
    profile: Any,
    *,
    use_countries: bool = True,
    use_fields: bool = True,
) -> list[Any]:
    target_level = canonical_level(_get(profile, "target_level"))
    active = [item for item in scholarships if _get(item, "is_active", True)]
    available_countries = {
        _get(item, "host_country", "Unknown")
        for item in active
        if _get(item, "host_country", "Unknown") not in (None, "", "Unknown")
    }
    available_fields = {
        str(field)
        for item in active
        for field in (_get(item, "fields_list", []) or [])
        if str(field).strip()
    }
    requested_countries = _as_list(_get(profile, "host_countries", []))
    requested_fields = _as_list(_get(profile, "fields_of_study", []))
    countries = _resolve_countries(requested_countries, available_countries) if use_countries else set()
    fields = _resolve_fields(requested_fields, available_fields) if use_fields else set()
    wanted = fields | ({GENERAL_FIELD} if fields else set())
    cap = final_tier_cap(profile)

    eligible = []
    for scholarship in active:
        if canonical_level(_get(scholarship, "level")) != target_level:
            continue
        if int(_get(scholarship, "ielts_tier", 0) or 0) > cap:
            continue
        country = _get(scholarship, "host_country", "Unknown")
        if countries and country not in countries:
            continue
        scholarship_fields = set(_get(scholarship, "fields_list", []) or [])
        if wanted and scholarship_fields.isdisjoint(wanted):
            continue
        eligible.append(scholarship)
    return sorted(
        eligible,
        key=lambda item: (
            -float(_get(item, "selection_ratio_percent") if _get(item, "selection_ratio_percent") is not None else -1),
            _get(item, "deadline_date") or date.max,
            -float((_get(item, "source_data", {}) or {}).get("total_funding_score") or 0),
        ),
    )


def match_scholarships_with_fallback(scholarships: list[Any], profile: Any) -> tuple[list[Any], list[str]]:
    matches = match_scholarships(scholarships, profile)
    if matches:
        return matches, []
    requested_countries = bool(_as_list(_get(profile, "host_countries", [])))
    requested_fields = bool(_as_list(_get(profile, "fields_of_study", [])))
    if not requested_countries and not requested_fields:
        return matches, []

    attempts: list[tuple[bool, bool]] = []
    if requested_fields:
        attempts.append((True, False))
    if requested_countries:
        attempts.append((False, True))
    if requested_countries and requested_fields:
        attempts.append((False, False))

    for use_countries, use_fields in attempts:
        matches = match_scholarships(
            scholarships,
            profile,
            use_countries=use_countries,
            use_fields=use_fields,
        )
        if matches:
            relaxed = []
            if requested_fields and not use_fields:
                relaxed.append("field")
            if requested_countries and not use_countries:
                relaxed.append("destination")
            return matches, relaxed
    return matches, []


def fallback_message(relaxed: list[str]) -> str:
    if relaxed == ["field"]:
        return "No scholarships matched your selected fields. Showing opportunities for your other preferences."
    if relaxed == ["destination"]:
        return "No scholarships matched your selected destinations. Showing eligible opportunities in other countries."
    return "No scholarships matched your selected destinations and fields. Showing the closest eligible opportunities."


def result_facets(scholarships: list[Any]) -> dict[str, dict[str, int]]:
    facets: dict[str, Counter] = {
        "host_country": Counter(),
        "field": Counter(),
        "ielts_tier": Counter(),
        "scholarship_type": Counter(),
    }
    for scholarship in scholarships:
        facets["host_country"][_get(scholarship, "host_country", "Unknown")] += 1
        facets["ielts_tier"][str(_get(scholarship, "ielts_tier", 0))] += 1
        facets["scholarship_type"][_get(scholarship, "scholarship_type", "Unknown")] += 1
        facets["field"].update(_get(scholarship, "fields_list", []) or [])
    return {name: dict(counter) for name, counter in facets.items()}


def _get(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(key, default)
    return getattr(value, key, default)
