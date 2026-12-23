"""Tests for Pydantic v2 schemas and profile helpers."""

from src.schemas import (
    AnswerEvaluation,
    PersonalInfo,
    ProjectItem,
    ResumeProfile,
    SkillItem,
)


def test_resume_profile_skill_helpers():
    profile = ResumeProfile(
        personal_info=PersonalInfo(full_name="Test Candidate", email="test@example.com"),
        skills=[
            SkillItem(name="Python", category="Programming", source="explicit", evidence="Skills section"),
            SkillItem(name="Machine Learning", category="Machine Learning", source="inferred", evidence="Built classifier"),
            SkillItem(name="SQL", category="Databases", source="explicit", evidence="Internship"),
        ],
        projects=[ProjectItem(title="Demo App", description="Python app", technologies=["Python"])],
    )

    assert profile.explicit_skill_names() == ["Python", "SQL"]
    assert profile.inferred_skill_names() == ["Machine Learning"]
    assert len(profile.all_skill_names()) == 3
    grouped = profile.skills_by_category()
    assert "Programming" in grouped
    assert "Databases" in grouped


def test_answer_evaluation_validation():
    ev = AnswerEvaluation(
        technical_correctness=4,
        conceptual_understanding=5,
        completeness=4,
        clarity=5,
        overall_score=9.0,
        constructive_feedback="Clear and accurate explanation.",
        missing_concepts=["time complexity"],
        stronger_answer="Include Big-O complexity.",
    )
    assert ev.technical_correctness == 4
    assert ev.overall_score == 9.0
