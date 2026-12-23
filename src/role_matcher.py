"""Deterministic Python logic for profile merging, role matching, and JD scoring.

All fit scores and compatibility scores are computed here using transparent,
configurable rules rather than LLM guesswork.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

from src.config import DEFAULT_SCORING_WEIGHTS, ROLES_FILE
from src.schemas import (
    CertificationItem,
    EducationItem,
    ExperienceItem,
    ExtractedJDRequirements,
    PersonalInfo,
    ProjectItem,
    ResumeProfile,
    RoleFitBreakdown,
    RoleMatchResult,
    SkillItem,
)

# Canonical alias mapping so common variants match reliably
SKILL_ALIASES: dict[str, str] = {
    "py": "python",
    "python3": "python",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    "sci-kit learn": "scikit-learn",
    "ml": "machine learning",
    "dl": "deep learning",
    "gen ai": "generative ai",
    "genai": "generative ai",
    "llm": "generative ai",
    "llms": "generative ai",
    "large language models": "generative ai",
    "natural language processing": "nlp",
    "postgres": "postgresql",
    "mysql server": "mysql",
    "sql server": "sql",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "powerbi": "power bi",
    "bi": "business intelligence",
    "oop": "object-oriented programming",
    "oops": "object-oriented programming",
    "rest api": "rest apis",
    "restful api": "rest apis",
    "restful apis": "rest apis",
    "github": "git",
    "gitlab": "git",
    "version control": "git",
    "spark": "apache spark",
    "pyspark": "apache spark",
    "airflow": "apache airflow",
    "stats": "statistics",
    "statistical analysis": "statistics",
    "viz": "data visualization",
    "visualisation": "data visualization",
    "data visualisation": "data visualization",
    "dashboards": "dashboarding",
    "unit test": "unit testing",
    "testing": "unit testing",
    "ci cd": "ci/cd",
    "cicd": "ci/cd",
    "huggingface": "hugging face",
    "hf": "hugging face",
    "amazon web services": "aws",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "data warehouse": "data warehousing",
    "etl pipelines": "etl",
    "elt": "etl",
    "async": "asyncio",
    "a b testing": "a/b testing",
    "ab testing": "a/b testing",
}


def normalize_skill(name: str) -> str:
    """Normalize a skill string to a canonical lowercase comparison key."""
    cleaned = re.sub(r"\s+", " ", (name or "").strip().lower())
    cleaned = cleaned.strip(".,;:/()[]{}")
    return SKILL_ALIASES.get(cleaned, cleaned)


@lru_cache(maxsize=4)
def _load_roles_cached(path_str: str) -> list[dict]:
    path = Path(path_str)
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list of role definitions in {path}.")
    return data


def load_roles(roles_path: Optional[Path] = None) -> list[dict]:
    """Load structured entry-level role competency profiles from local JSON (cached)."""
    path = roles_path or ROLES_FILE
    return _load_roles_cached(str(path.resolve()))


def _merge_text_list(existing: list[str], incoming: list[str]) -> list[str]:
    seen = {item.strip().lower() for item in existing if item.strip()}
    merged = list(existing)
    for item in incoming:
        cleaned = item.strip()
        if cleaned and cleaned.lower() not in seen:
            merged.append(cleaned)
            seen.add(cleaned.lower())
    return merged


def merge_resume_profiles(profiles: list[ResumeProfile]) -> ResumeProfile:
    """Combine multiple chunk-level ResumeProfile objects without duplicating data.

    When the same skill appears in multiple chunks, an 'explicit' entry always
    takes precedence over an 'inferred' entry.
    """
    if not profiles:
        return ResumeProfile()
    if len(profiles) == 1:
        return _deduplicate_single_profile(profiles[0])

    # Personal info: prefer first non-empty value for each field
    merged_personal = PersonalInfo()
    for field_name in PersonalInfo.model_fields:
        for prof in profiles:
            val = getattr(prof.personal_info, field_name, "").strip()
            if val:
                setattr(merged_personal, field_name, val)
                break

    # Skills: deduplicate by normalized name; explicit beats inferred
    skill_map: dict[str, SkillItem] = {}
    for prof in profiles:
        for skill in prof.skills:
            key = normalize_skill(skill.name)
            if not key:
                continue
            existing = skill_map.get(key)
            if existing is None:
                skill_map[key] = skill.model_copy()
            elif existing.source == "inferred" and skill.source == "explicit":
                skill_map[key] = skill.model_copy()
            elif not existing.evidence and skill.evidence:
                existing.evidence = skill.evidence

    # Education: deduplicate by (degree, institution, end_date)
    edu_map: dict[tuple[str, str, str], EducationItem] = {}
    for prof in profiles:
        for item in prof.education:
            key = (
                item.degree.strip().lower(),
                item.institution.strip().lower(),
                item.end_date.strip().lower(),
            )
            if not any(key):
                continue
            if key not in edu_map:
                edu_map[key] = item.model_copy()
            else:
                target = edu_map[key]
                if not target.field_of_study and item.field_of_study:
                    target.field_of_study = item.field_of_study
                if not target.start_date and item.start_date:
                    target.start_date = item.start_date
                if not target.grade and item.grade:
                    target.grade = item.grade

    # Experience: deduplicate by (role, company)
    exp_map: dict[tuple[str, str], ExperienceItem] = {}
    for prof in profiles:
        for item in prof.experience:
            key = (item.role.strip().lower(), item.company.strip().lower())
            if not any(key):
                continue
            if key not in exp_map:
                exp_map[key] = item.model_copy()
            else:
                target = exp_map[key]
                target.highlights = _merge_text_list(target.highlights, item.highlights)
                target.technologies = _merge_text_list(target.technologies, item.technologies)
                if not target.duration and item.duration:
                    target.duration = item.duration
                if not target.location and item.location:
                    target.location = item.location

    # Projects: deduplicate by title
    proj_map: dict[str, ProjectItem] = {}
    for prof in profiles:
        for item in prof.projects:
            key = item.title.strip().lower()
            if not key:
                continue
            if key not in proj_map:
                proj_map[key] = item.model_copy()
            else:
                target = proj_map[key]
                if len(item.description) > len(target.description):
                    target.description = item.description
                target.technologies = _merge_text_list(target.technologies, item.technologies)
                target.outcomes = _merge_text_list(target.outcomes, item.outcomes)
                if not target.url and item.url:
                    target.url = item.url

    # Certifications: deduplicate by (name, issuer)
    cert_map: dict[tuple[str, str], CertificationItem] = {}
    for prof in profiles:
        for item in prof.certifications:
            key = (item.name.strip().lower(), item.issuer.strip().lower())
            if not any(key):
                continue
            if key not in cert_map:
                cert_map[key] = item.model_copy()

    return ResumeProfile(
        personal_info=merged_personal,
        education=list(edu_map.values()),
        skills=list(skill_map.values()),
        experience=list(exp_map.values()),
        projects=list(proj_map.values()),
        certifications=list(cert_map.values()),
    )


def _deduplicate_single_profile(profile: ResumeProfile) -> ResumeProfile:
    """Ensure a single-chunk profile has no duplicate skills or entries."""
    skill_map: dict[str, SkillItem] = {}
    for skill in profile.skills:
        key = normalize_skill(skill.name)
        if not key:
            continue
        existing = skill_map.get(key)
        if existing is None:
            skill_map[key] = skill.model_copy()
        elif existing.source == "inferred" and skill.source == "explicit":
            skill_map[key] = skill.model_copy()

    return profile.model_copy(update={"skills": list(skill_map.values())})


def _collect_profile_skill_index(profile: ResumeProfile) -> tuple[set[str], set[str], set[str]]:
    """Return (explicit_keys, inferred_keys, all_keys) for matching."""
    explicit: set[str] = set()
    inferred: set[str] = set()

    for skill in profile.skills:
        key = normalize_skill(skill.name)
        if not key:
            continue
        if skill.source == "explicit":
            explicit.add(key)
        else:
            inferred.add(key)

    # Also treat technologies listed in projects/experience as explicit evidence
    for exp in profile.experience:
        for tech in exp.technologies:
            key = normalize_skill(tech)
            if key:
                explicit.add(key)
    for proj in profile.projects:
        for tech in proj.technologies:
            key = normalize_skill(tech)
            if key:
                explicit.add(key)

    inferred -= explicit
    return explicit, inferred, explicit | inferred


def _skill_matches(target: str, explicit_keys: set[str], inferred_keys: set[str], full_text_blob: str) -> Optional[str]:
    """Return 'explicit', 'inferred', or None depending on how target skill matches."""
    target_key = normalize_skill(target)
    if not target_key:
        return None
    if target_key in explicit_keys:
        return "explicit"
    if target_key in inferred_keys:
        return "inferred"
    # Word-boundary fallback for multi-word/compound terms inside skills or descriptions
    pattern = rf"\b{re.escape(target_key)}\b"
    if re.search(pattern, full_text_blob):
        return "inferred"
    return None


def _readiness_label(score: float) -> str:
    if score >= 78:
        return "Strong Fit"
    if score >= 60:
        return "Good Fit"
    if score >= 42:
        return "Developing Fit"
    return "Early Exploration"


def _normalize_weights(weights: Optional[dict[str, float]]) -> dict[str, float]:
    raw = dict(DEFAULT_SCORING_WEIGHTS)
    if weights:
        for k, v in weights.items():
            if k in raw:
                raw[k] = max(0.0, float(v))
    total = sum(raw.values())
    if total <= 0:
        return dict(DEFAULT_SCORING_WEIGHTS)
    return {k: (v / total) * 100.0 for k, v in raw.items()}


def calculate_role_matches(
    profile: ResumeProfile,
    roles: Optional[list[dict]] = None,
    weights: Optional[dict[str, float]] = None,
) -> list[RoleMatchResult]:
    """Score a candidate profile deterministically against all configured roles.

    Note: The role-fit score is a transparent competency-alignment index (0–100)
    based on configurable weights — NOT a hiring probability.
    """
    role_defs = roles if roles is not None else load_roles()
    w = _normalize_weights(weights)
    explicit_keys, inferred_keys, _ = _collect_profile_skill_index(profile)

    # Searchable lowercase text blob built strictly from extracted profile
    text_parts = [
        profile.personal_info.summary,
        " ".join(f"{e.degree} {e.field_of_study}" for e in profile.education),
        " ".join(f"{e.role} {' '.join(e.highlights)}" for e in profile.experience),
        " ".join(f"{p.title} {p.description} {' '.join(p.outcomes)}" for p in profile.projects),
        " ".join(c.name for c in profile.certifications),
    ]
    full_text_blob = " ".join(text_parts).lower()

    results: list[RoleMatchResult] = []
    for role in role_defs:
        core = role.get("core_skills", [])
        secondary = role.get("secondary_skills", [])
        bonus = role.get("bonus_skills", [])
        edu_kw = [kw.lower() for kw in role.get("relevant_education_keywords", [])]
        proj_kw = [kw.lower() for kw in role.get("relevant_project_keywords", [])]

        matched_core, missing_core, inferred_matches = [], [], []
        core_points = 0.0
        for skill in core:
            match_type = _skill_matches(skill, explicit_keys, inferred_keys, full_text_blob)
            if match_type == "explicit":
                matched_core.append(skill)
                core_points += 1.0
            elif match_type == "inferred":
                matched_core.append(skill)
                inferred_matches.append(skill)
                core_points += 0.75  # slightly lower credit when only inferred
            else:
                missing_core.append(skill)

        matched_sec, missing_sec = [], []
        sec_points = 0.0
        for skill in secondary:
            match_type = _skill_matches(skill, explicit_keys, inferred_keys, full_text_blob)
            if match_type == "explicit":
                matched_sec.append(skill)
                sec_points += 1.0
            elif match_type == "inferred":
                matched_sec.append(skill)
                inferred_matches.append(skill)
                sec_points += 0.75
            else:
                missing_sec.append(skill)

        matched_bonus = []
        bonus_points = 0.0
        for skill in bonus:
            match_type = _skill_matches(skill, explicit_keys, inferred_keys, full_text_blob)
            if match_type is not None:
                matched_bonus.append(skill)
                bonus_points += 1.0 if match_type == "explicit" else 0.75

        core_score = (core_points / len(core) * w["core_skills"]) if core else 0.0
        sec_score = (sec_points / len(secondary) * w["secondary_skills"]) if secondary else 0.0
        # Bonus caps cleanly at full bonus weight if candidate matches at least half of bonus skills
        bonus_target = max(1, len(bonus) // 2)
        bonus_score = min(1.0, bonus_points / bonus_target) * w["bonus_skills"]

        # Project relevance
        relevant_projects = []
        for proj in profile.projects:
            proj_text = f"{proj.title} {proj.description} {' '.join(proj.technologies)}".lower()
            if any(kw in proj_text for kw in proj_kw):
                relevant_projects.append(proj.title)
        proj_ratio = min(1.0, len(relevant_projects) / 2.0) if profile.projects else 0.0
        proj_score = proj_ratio * w["projects"]

        # Education & experience alignment
        edu_text = " ".join(f"{e.degree} {e.field_of_study}" for e in profile.education).lower()
        edu_hit = any(kw in edu_text for kw in edu_kw)
        exp_hit = len(profile.experience) > 0
        edu_exp_ratio = (0.55 if edu_hit else 0.0) + (0.45 if exp_hit else 0.0)
        edu_exp_score = edu_exp_ratio * w["education_experience"]

        total_score = round(min(100.0, core_score + sec_score + bonus_score + proj_score + edu_exp_score), 1)

        reasons = []
        if matched_core:
            reasons.append(f"Matches {len(matched_core)}/{len(core)} core skills: {', '.join(matched_core[:5])}.")
        if relevant_projects:
            reasons.append(f"{len(relevant_projects)} relevant project(s) align with this role: {', '.join(relevant_projects[:3])}.")
        if edu_hit:
            reasons.append("Academic background aligns with common requirements for this role.")
        if exp_hit:
            reasons.append(f"Includes {len(profile.experience)} internship/work experience entry(ies).")
        if missing_core:
            reasons.append(f"Key gaps to address: {', '.join(missing_core[:4])}.")

        breakdown = RoleFitBreakdown(
            core_skills_score=round(core_score, 1),
            secondary_skills_score=round(sec_score, 1),
            bonus_skills_score=round(bonus_score, 1),
            projects_score=round(proj_score, 1),
            education_experience_score=round(edu_exp_score, 1),
            total_score=total_score,
        )

        results.append(
            RoleMatchResult(
                role_id=role["id"],
                role_title=role["title"],
                category=role.get("category", "Technology"),
                summary=role.get("summary", ""),
                responsibilities=role.get("responsibilities", []),
                fit_score=total_score,
                readiness_label=_readiness_label(total_score),
                matched_core_skills=matched_core,
                missing_core_skills=missing_core,
                matched_secondary_skills=matched_sec,
                missing_secondary_skills=missing_sec,
                matched_bonus_skills=matched_bonus,
                inferred_matches=sorted(set(inferred_matches)),
                relevant_projects=relevant_projects,
                breakdown=breakdown,
                recommendation_reasons=reasons,
            )
        )

    results.sort(key=lambda r: r.fit_score, reverse=True)
    return results


def compute_jd_match(
    profile: ResumeProfile,
    jd_req: ExtractedJDRequirements,
) -> dict:
    """Deterministically compare a candidate profile against extracted JD requirements.

    Weighting: 75% required skills, 25% preferred skills.
    """
    explicit_keys, inferred_keys, _ = _collect_profile_skill_index(profile)
    text_blob = " ".join(
        [
            profile.personal_info.summary,
            " ".join(f"{e.role} {' '.join(e.highlights)}" for e in profile.experience),
            " ".join(f"{p.title} {p.description}" for p in profile.projects),
        ]
    ).lower()

    matched_req, missing_req = [], []
    req_points = 0.0
    for skill in jd_req.required_skills:
        match_type = _skill_matches(skill, explicit_keys, inferred_keys, text_blob)
        if match_type == "explicit":
            matched_req.append(skill)
            req_points += 1.0
        elif match_type == "inferred":
            matched_req.append(skill)
            req_points += 0.75
        else:
            missing_req.append(skill)

    matched_pref, missing_pref = [], []
    pref_points = 0.0
    for skill in jd_req.preferred_skills:
        match_type = _skill_matches(skill, explicit_keys, inferred_keys, text_blob)
        if match_type == "explicit":
            matched_pref.append(skill)
            pref_points += 1.0
        elif match_type == "inferred":
            matched_pref.append(skill)
            pref_points += 0.75
        else:
            missing_pref.append(skill)

    if jd_req.required_skills and jd_req.preferred_skills:
        req_score = (req_points / len(jd_req.required_skills)) * 75.0
        pref_score = (pref_points / len(jd_req.preferred_skills)) * 25.0
        score = req_score + pref_score
    elif jd_req.required_skills:
        score = (req_points / len(jd_req.required_skills)) * 100.0
    elif jd_req.preferred_skills:
        score = (pref_points / len(jd_req.preferred_skills)) * 100.0
    else:
        score = 0.0

    return {
        "compatibility_score": round(min(100.0, score), 1),
        "matched_required": matched_req,
        "missing_required": missing_req,
        "matched_preferred": matched_pref,
        "missing_preferred": missing_pref,
    }
