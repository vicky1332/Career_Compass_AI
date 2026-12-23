"""Tests for interview session state and Pandas/Markdown report generation."""

from src.interview import InterviewSessionState
from src.reports import (
    build_career_summary_markdown,
    interview_turns_to_dataframe,
    role_matches_to_dataframe,
    skills_to_dataframe,
)
from src.role_matcher import calculate_role_matches
from src.schemas import AnswerEvaluation, InterviewQuestion, PersonalInfo, ResumeProfile, SkillItem


def test_interview_session_tracks_history_and_advances():
    session = InterviewSessionState(
        active=True,
        role_title="AI Engineer",
        questions=[
            InterviewQuestion(question_number=1, question="What is LangChain?", focus_topic="LangChain"),
            InterviewQuestion(question_number=2, question="What is Pydantic?", focus_topic="Pydantic"),
        ],
    )
    assert session.current_question is not None
    assert session.current_question.question_number == 1

    ev = AnswerEvaluation(
        technical_correctness=4,
        conceptual_understanding=4,
        completeness=4,
        clarity=4,
        overall_score=8.0,
        constructive_feedback="Good overview.",
        stronger_answer="Mention LCEL and prompt templates.",
    )
    session.record_turn("LangChain helps build LLM pipelines.", ev)
    assert len(session.turns) == 1
    assert len(session.chat_history) == 3
    assert session.awaiting_next is True

    has_more = session.advance()
    assert has_more is True
    assert session.current_question.question_number == 2
    assert session.awaiting_next is False


def test_reports_build_clean_dataframes_and_markdown():
    profile = ResumeProfile(
        personal_info=PersonalInfo(full_name="Demo User", email="demo@example.com"),
        skills=[SkillItem(name="Python", category="Programming", source="explicit", evidence="Listed")],
    )
    matches = calculate_role_matches(profile)

    skills_df = skills_to_dataframe(profile)
    assert len(skills_df) == 1
    assert list(skills_df.columns) == ["Skill", "Category", "Source", "Evidence"]

    matches_df = role_matches_to_dataframe(matches)
    assert len(matches_df) == 6

    md = build_career_summary_markdown(profile=profile, matches=matches)
    assert "CareerCompass AI" in md
    assert "Demo User" in md
    assert "AI Engineer" in md


def test_interview_turns_dataframe():
    session = InterviewSessionState(
        active=True,
        questions=[InterviewQuestion(question_number=1, question="Explain SQL JOINs.", focus_topic="SQL")],
    )
    ev = AnswerEvaluation(
        technical_correctness=5,
        conceptual_understanding=4,
        completeness=4,
        clarity=5,
        overall_score=9.0,
        constructive_feedback="Strong answer.",
        stronger_answer="Also mention performance indexing.",
    )
    session.record_turn("INNER, LEFT, RIGHT, FULL joins combine tables on keys.", ev)
    df = interview_turns_to_dataframe(session.turns)
    assert len(df) == 1
    assert df.loc[0, "Overall (0-10)"] == 9.0
