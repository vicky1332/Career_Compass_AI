"""Tests for deterministic profile merging, role matching, and JD scoring."""

from src.role_matcher import (
    calculate_role_matches,
    compute_jd_match,
    load_roles,
    merge_resume_profiles,
    normalize_skill,
)
from src.schemas import (
    EducationItem,
    ExperienceItem,
    ExtractedJDRequirements,
    PersonalInfo,
    ProjectItem,
    ResumeProfile,
    SkillItem,
)


def _sample_ai_profile() -> ResumeProfile:
    return ResumeProfile(
        personal_info=PersonalInfo(
            full_name="Synthetic Candidate",
            summary="CS student building LLM apps with LangChain and Python.",
        ),
        education=[
            EducationItem(
                degree="B.Tech",
                institution="Sample Tech",
                field_of_study="Computer Science",
                end_date="2026",
            )
        ],
        skills=[
            SkillItem(name="Python", category="Programming", source="explicit"),
            SkillItem(name="LangChain", category="Generative AI", source="explicit"),
            SkillItem(name="LLMs", category="Generative AI", source="explicit"),
            SkillItem(name="Prompt Engineering", category="Generative AI", source="explicit"),
            SkillItem(name="NLP", category="NLP", source="explicit"),
            SkillItem(name="FastAPI", category="Development Tools", source="explicit"),
            SkillItem(name="Streamlit", category="Development Tools", source="explicit"),
            SkillItem(name="GitHub", category="Development Tools", source="explicit"),
            SkillItem(name="Machine Learning", category="Machine Learning", source="inferred"),
            SkillItem(name="REST API", category="Development Tools", source="explicit"),
        ],
        experience=[
            ExperienceItem(
                role="AI Intern",
                company="Demo Labs",
                duration="2025",
                highlights=["Built a Gemini summarization app with Pydantic schemas."],
                technologies=["Python", "Pydantic"],
            )
        ],
        projects=[
            ProjectItem(
                title="LangChain PDF Assistant",
                description="Summarizes PDFs using Gemini API and LangChain.",
                technologies=["LangChain", "Streamlit", "Python"],
            ),
            ProjectItem(
                title="REST API Service",
                description="FastAPI backend service with validation.",
                technologies=["FastAPI", "Pydantic"],
            ),
        ],
    )


def test_normalize_skill_aliases():
    assert normalize_skill("sklearn") == "scikit-learn"
    assert normalize_skill("LLMs") == "generative ai"
    assert normalize_skill("GitHub") == "git"
    assert normalize_skill("  REST API  ") == "rest apis"
    assert normalize_skill("Postgres") == "postgresql"


def test_merge_resume_profiles_deduplicates_and_prefers_explicit():
    chunk_1 = ResumeProfile(
        personal_info=PersonalInfo(full_name="Aarav Mehta"),
        skills=[
            SkillItem(name="Python", category="Programming", source="inferred", evidence="used in project"),
            SkillItem(name="SQL", category="Databases", source="explicit", evidence="listed"),
        ],
        projects=[ProjectItem(title="Churn App", description="Short", technologies=["Python"])],
    )
    chunk_2 = ResumeProfile(
        personal_info=PersonalInfo(email="aarav@example.com"),
        skills=[
            SkillItem(name="Python", category="Programming", source="explicit", evidence="skills section"),
            SkillItem(name="SQL", category="Databases", source="explicit", evidence="skills section"),
        ],
        projects=[ProjectItem(title="Churn App", description="Much longer description", technologies=["Python", "Pandas"])],
    )

    merged = merge_resume_profiles([chunk_1, chunk_2])
    assert merged.personal_info.full_name == "Aarav Mehta"
    assert merged.personal_info.email == "aarav@example.com"
    assert len(merged.skills) == 2

    py_skill = next(s for s in merged.skills if s.name.lower() == "python")
    assert py_skill.source == "explicit"
    assert len(merged.projects) == 1
    assert merged.projects[0].description == "Much longer description"
    assert "Pandas" in merged.projects[0].technologies


def test_load_roles_contains_six_required_roles():
    roles = load_roles()
    titles = {r["title"] for r in roles}
    expected = {
        "AI Engineer",
        "Machine Learning Engineer",
        "Data Scientist",
        "Data Analyst",
        "Python Developer",
        "Data Engineer",
    }
    assert expected.issubset(titles)
    assert len(roles) == 6


def test_calculate_role_matches_ranks_ai_engineer_first():
    profile = _sample_ai_profile()
    matches = calculate_role_matches(profile)
    assert len(matches) == 6
    assert matches[0].role_title == "AI Engineer"
    assert 0.0 <= matches[0].fit_score <= 100.0
    assert matches[0].fit_score >= matches[-1].fit_score
    assert "Machine Learning" in matches[0].inferred_matches


def test_custom_weights_are_normalized_and_bounded():
    profile = _sample_ai_profile()
    matches = calculate_role_matches(
        profile,
        weights={
            "core_skills": 100,
            "secondary_skills": 0,
            "bonus_skills": 0,
            "projects": 0,
            "education_experience": 0,
        },
    )
    for m in matches:
        assert 0.0 <= m.fit_score <= 100.0
        assert m.breakdown.secondary_skills_score == 0.0
        assert m.breakdown.projects_score == 0.0


def test_compute_jd_match_scoring():
    profile = _sample_ai_profile()
    jd = ExtractedJDRequirements(
        job_title="Junior AI Engineer",
        required_skills=["Python", "LangChain", "Docker", "SQL"],
        preferred_skills=["FastAPI", "Kubernetes"],
    )
    result = compute_jd_match(profile, jd)
    # Required: 2/4 = 50% -> 37.5 pts; Preferred: 1/2 = 50% -> 12.5 pts; Total = 50.0
    assert result["compatibility_score"] == 50.0
    assert set(result["matched_required"]) == {"Python", "LangChain"}
    assert set(result["missing_required"]) == {"Docker", "SQL"}
    assert result["matched_preferred"] == ["FastAPI"]
    assert result["missing_preferred"] == ["Kubernetes"]
