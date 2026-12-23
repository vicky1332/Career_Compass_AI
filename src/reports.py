"""Pandas DataFrame builders and downloadable report generators."""

from __future__ import annotations

import json
from typing import Optional

import pandas as pd

from src.schemas import (
    InterviewFinalReport,
    InterviewTurnRecord,
    JDAnalysisReport,
    LearningRoadmap,
    ResumeProfile,
    RoleMatchResult,
)


def skills_to_dataframe(profile: ResumeProfile) -> pd.DataFrame:
    """Convert extracted skills to a clean Pandas DataFrame."""
    rows = [
        {
            "Skill": s.name,
            "Category": s.category,
            "Source": s.source.capitalize(),
            "Evidence": s.evidence,
        }
        for s in profile.skills
    ]
    return pd.DataFrame(rows, columns=["Skill", "Category", "Source", "Evidence"])


def skill_category_counts_df(profile: ResumeProfile) -> pd.DataFrame:
    """Return skill counts grouped by category for dashboard visualization."""
    df = skills_to_dataframe(profile)
    if df.empty:
        return pd.DataFrame(columns=["Category", "Count"])
    counts = df.groupby("Category", as_index=False).size().rename(columns={"size": "Count"})
    return counts.sort_values("Count", ascending=False).reset_index(drop=True)


def role_matches_to_dataframe(matches: list[RoleMatchResult]) -> pd.DataFrame:
    """Convert deterministic role match results into a Pandas DataFrame."""
    rows = [
        {
            "Role": m.role_title,
            "Category": m.category,
            "Fit Index (0-100)": m.fit_score,
            "Readiness": m.readiness_label,
            "Core Matched": f"{len(m.matched_core_skills)}/{len(m.matched_core_skills) + len(m.missing_core_skills)}",
            "Missing Core Skills": ", ".join(m.missing_core_skills) or "None",
            "Relevant Projects": ", ".join(m.relevant_projects) or "None",
        }
        for m in matches
    ]
    return pd.DataFrame(rows)


def roadmap_to_dataframe(roadmap: LearningRoadmap) -> pd.DataFrame:
    """Flatten learning roadmap phases into a downloadable CSV-friendly DataFrame."""
    rows = []
    for p in roadmap.phases:
        rows.append(
            {
                "Phase": p.phase_number,
                "Title": p.title,
                "Estimated Weeks": p.estimated_weeks,
                "Focus Skills": ", ".join(p.focus_skills),
                "Topics": "; ".join(p.topics),
                "Exercises": "; ".join(p.practical_exercises),
                "Project": p.project_suggestion,
                "Milestone": p.milestone,
                "Resources": "; ".join(f"{r.title} ({r.resource_type})" for r in p.resources),
            }
        )
    return pd.DataFrame(rows)


def jd_history_to_dataframe(history: list[JDAnalysisReport]) -> pd.DataFrame:
    """Build a summary table of recent job description analyses."""
    rows = [
        {
            "Date": r.timestamp,
            "Job Title": r.job_title,
            "Company": r.company or "—",
            "Compatibility Index": r.compatibility_score,
            "Matched Required": len(r.matched_required),
            "Missing Required": len(r.missing_required),
        }
        for r in history
    ]
    return pd.DataFrame(rows)


def interview_turns_to_dataframe(turns: list[InterviewTurnRecord]) -> pd.DataFrame:
    """Flatten interview Q&A evaluations into a Pandas DataFrame."""
    rows = [
        {
            "Q#": t.question_number,
            "Topic": t.focus_topic,
            "Technical (1-5)": t.evaluation.technical_correctness,
            "Conceptual (1-5)": t.evaluation.conceptual_understanding,
            "Completeness (1-5)": t.evaluation.completeness,
            "Clarity (1-5)": t.evaluation.clarity,
            "Overall (0-10)": t.evaluation.overall_score,
            "Missing Concepts": ", ".join(t.evaluation.missing_concepts) or "None",
        }
        for t in turns
    ]
    return pd.DataFrame(rows)


def build_career_summary_markdown(
    profile: Optional[ResumeProfile] = None,
    matches: Optional[list[RoleMatchResult]] = None,
    roadmap: Optional[LearningRoadmap] = None,
    jd_history: Optional[list[JDAnalysisReport]] = None,
    interview_reports: Optional[list[InterviewFinalReport]] = None,
) -> str:
    """Generate a clean, downloadable Markdown career summary report."""
    lines = ["# CareerCompass AI — Personalised Career Report", ""]

    if profile:
        pi = profile.personal_info
        lines.append("## 1. Candidate Profile")
        if pi.full_name:
            lines.append(f"- **Name:** {pi.full_name}")
        if pi.email:
            lines.append(f"- **Email:** {pi.email}")
        if pi.location:
            lines.append(f"- **Location:** {pi.location}")
        if pi.summary:
            lines.append(f"\n> {pi.summary}\n")
        lines.append(
            f"- **Skills:** {len(profile.explicit_skill_names())} explicit, "
            f"{len(profile.inferred_skill_names())} inferred"
        )
        lines.append(f"- **Projects:** {len(profile.projects)}")
        lines.append(f"- **Experience Entries:** {len(profile.experience)}")
        lines.append("")

    if matches:
        lines.append("## 2. Recommended Roles (Deterministic Competency Alignment)")
        lines.append("_Note: Fit index reflects skill/project alignment, not hiring probability._\n")
        for m in matches:
            lines.append(f"- **{m.role_title}** — {m.fit_score}/100 ({m.readiness_label})")
            if m.missing_core_skills:
                lines.append(f"  - Core gaps: {', '.join(m.missing_core_skills)}")
        lines.append("")

    if roadmap:
        lines.append(f"## 3. Learning Roadmap — {roadmap.target_role}")
        lines.append(f"- **Estimated Duration:** {roadmap.total_estimated_weeks} weeks")
        lines.append(f"- **Overview:** {roadmap.overview}\n")
        for p in roadmap.phases:
            lines.append(f"### Phase {p.phase_number}: {p.title} ({p.estimated_weeks}w)")
            lines.append(f"- **Focus Skills:** {', '.join(p.focus_skills)}")
            lines.append(f"- **Milestone:** {p.milestone}")
        lines.append("")

    if jd_history:
        lines.append("## 4. Job Description Analyses")
        for r in jd_history:
            lines.append(
                f"- **{r.job_title}** ({r.company or 'N/A'}) — {r.compatibility_score}/100 "
                f"| Missing required: {', '.join(r.missing_required) or 'None'}"
            )
        lines.append("")

    if interview_reports:
        lines.append("## 5. Mock Interview Summaries")
        for rep in interview_reports:
            lines.append(
                f"- **{rep.target_role}** ({rep.category}, {rep.difficulty}) — "
                f"{rep.average_score}/10 ({rep.performance_band})"
            )
        lines.append("")

    return "\n".join(lines)


def build_profile_json(profile: ResumeProfile) -> str:
    """Serialize ResumeProfile cleanly to formatted JSON."""
    return json.dumps(profile.model_dump(), indent=2)
