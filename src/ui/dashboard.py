"""Dashboard page — central overview of profile, recommendations, roadmap, JD, and interviews."""

from __future__ import annotations

import altair as alt
import streamlit as st

from src.reports import (
    build_career_summary_markdown,
    build_profile_json,
    jd_history_to_dataframe,
    role_matches_to_dataframe,
    skill_category_counts_df,
)
from src.schemas import ResumeProfile
from src.ui.components import render_badges, render_empty_state, render_kpi_card, render_page_header


def render_dashboard_page() -> None:
    render_page_header(
        "Career Dashboard",
        "Your unified snapshot of skills, role alignment, learning progress, job matches, and interview readiness.",
    )

    profile: ResumeProfile | None = st.session_state.get("resume_profile")
    matches = st.session_state.get("role_matches", [])
    roadmap = st.session_state.get("learning_roadmap")
    completed_phases: set[int] = st.session_state.get("roadmap_completed_phases", set())
    jd_history = st.session_state.get("jd_history", [])
    interview_reports = st.session_state.get("interview_reports", [])

    if not profile:
        st.markdown(
            """
            <div class="cc-hero">
                <div class="cc-hero-eyebrow">Powered by LangChain &amp; Google Gemini</div>
                <h2>Navigate Your Tech Career With Clarity</h2>
                <p>
                    Upload your resume once to extract structured skills, benchmark yourself against six
                    entry-level technology roles, generate a gap-focused learning roadmap, match job
                    descriptions truthfully, and practice role-specific mock interviews.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        cta_l, cta_r, _ = st.columns([1.4, 1.4, 2.2])
        with cta_l:
            if st.button("Upload Resume & Start →", type="primary", use_container_width=True):
                st.session_state["nav_target"] = "Resume Analysis"
                st.rerun()
        with cta_r:
            if st.button("Preview Supported Roles", use_container_width=True):
                st.session_state["nav_target"] = "Career Recommendations"
                st.rerun()

        st.markdown("#### How CareerCompass AI Works")
        steps = [
            ("1", "AI Resume Parser", "Extract education, skills (explicit vs inferred), projects, and experience from PDF or DOCX."),
            ("2", "Role Fit Scoring", "Compare your profile against 6 entry-level roles using transparent, configurable Python weights."),
            ("3", "Personalised Roadmap", "Get a phased learning plan prioritizing only the skills and projects you still need."),
            ("4", "JD Gap Analyser", "Paste or upload any job description for compatibility scoring and truthful bullet rewrites."),
            ("5", "Mock Interview Coach", "Practice one question at a time with rubric-based feedback and a final performance report."),
            ("6", "Exportable Reports", "Download Markdown summaries, structured JSON profiles, and Pandas CSV tables anytime."),
        ]
        row1 = st.columns(3)
        for col, (num, title, desc) in zip(row1, steps[:3]):
            with col:
                st.markdown(
                    f"""
                    <div class="cc-feature-card">
                        <div class="cc-feature-step">{num}</div>
                        <div class="cc-feature-title">{title}</div>
                        <div class="cc-feature-desc">{desc}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        row2 = st.columns(3)
        for col, (num, title, desc) in zip(row2, steps[3:]):
            with col:
                st.markdown(
                    f"""
                    <div class="cc-feature-card">
                        <div class="cc-feature-step">{num}</div>
                        <div class="cc-feature-title">{title}</div>
                        <div class="cc-feature-desc">{desc}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown("")
        with st.container(border=True):
            st.markdown("**Supported Entry-Level Career Tracks**")
            render_badges(
                [
                    "AI Engineer",
                    "Machine Learning Engineer",
                    "Data Scientist",
                    "Data Analyst",
                    "Python Developer",
                    "Data Engineer",
                ],
                tone="indigo",
            )
            st.caption("Privacy-first: your resume is processed in temporary session memory only and never saved permanently.")
        return

    # KPI Row
    total_skills = len(profile.skills)
    explicit_count = len(profile.explicit_skill_names())
    top_role_name = matches[0].role_title if matches else "—"
    top_role_score = f"{matches[0].fit_score:.1f}/100" if matches else "—"

    if roadmap and roadmap.phases:
        pct = int(round((len(completed_phases) / len(roadmap.phases)) * 100))
        roadmap_val = f"{pct}%"
        roadmap_note = f"{len(completed_phases)}/{len(roadmap.phases)} phases done"
    else:
        roadmap_val = "Not set"
        roadmap_note = "Generate a roadmap"

    if interview_reports:
        avg_int = sum(r.average_score for r in interview_reports) / len(interview_reports)
        int_val = f"{avg_int:.1f}/10"
        int_note = f"{len(interview_reports)} session(s)"
    else:
        int_val = "—"
        int_note = "No sessions yet"

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_kpi_card("Extracted Skills", str(total_skills), f"{explicit_count} explicit · {total_skills - explicit_count} inferred")
    with c2:
        render_kpi_card("Top Role Match", top_role_score, top_role_name)
    with c3:
        render_kpi_card("Roadmap Progress", roadmap_val, roadmap_note)
    with c4:
        render_kpi_card("Interview Average", int_val, int_note)

    st.markdown("")

    # Profile Snapshot + Quick Downloads
    left, right = st.columns([1.4, 1])
    with left:
        with st.container(border=True):
            pi = profile.personal_info
            st.subheader(pi.full_name or "Candidate Profile")
            meta = [x for x in [pi.location, pi.email, pi.linkedin] if x]
            if meta:
                st.caption(" · ".join(meta))
            if pi.summary:
                st.write(pi.summary)
            else:
                st.caption("No summary found. You can add one on the Resume Analysis page.")

            st.markdown("**Key Skill Snapshot**")
            render_badges(profile.explicit_skill_names()[:14], tone="indigo", empty_text="No explicit skills recorded.")

    with right:
        with st.container(border=True):
            st.subheader("Download Reports")
            st.caption("Export your current session data without storing anything permanently on the server.")
            md_report = build_career_summary_markdown(
                profile=profile,
                matches=matches,
                roadmap=roadmap,
                jd_history=jd_history,
                interview_reports=interview_reports,
            )
            st.download_button(
                "Download Full Career Report (.md)",
                data=md_report,
                file_name="career_compass_report.md",
                mime="text/markdown",
                use_container_width=True,
            )
            st.download_button(
                "Download Structured Profile (.json)",
                data=build_profile_json(profile),
                file_name="resume_profile.json",
                mime="application/json",
                use_container_width=True,
            )
            if matches:
                st.download_button(
                    "Download Role Fit Table (.csv)",
                    data=role_matches_to_dataframe(matches).to_csv(index=False),
                    file_name="role_recommendations.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

    st.markdown("")

    # Visualizations Row
    chart_l, chart_r = st.columns(2)
    with chart_l:
        with st.container(border=True):
            st.markdown("#### Skills by Category")
            cat_df = skill_category_counts_df(profile)
            if not cat_df.empty:
                chart = (
                    alt.Chart(cat_df)
                    .mark_bar(cornerRadiusEnd=5, color="#4F46E5")
                    .encode(
                        x=alt.X("Count:Q", title="Number of Skills"),
                        y=alt.Y("Category:N", sort="-x", title=None),
                        tooltip=["Category", "Count"],
                    )
                    .properties(height=260)
                )
                st.altair_chart(chart, use_container_width=True)
            else:
                st.caption("Add skills in Resume Analysis to see category distribution.")

    with chart_r:
        with st.container(border=True):
            st.markdown("#### Role Fit Index (0–100)")
            if matches:
                rm_df = role_matches_to_dataframe(matches)
                chart = (
                    alt.Chart(rm_df)
                    .mark_bar(cornerRadiusEnd=5, color="#0EA5E9")
                    .encode(
                        x=alt.X("Fit Index (0-100):Q", scale=alt.Scale(domain=[0, 100]), title="Competency Alignment Index"),
                        y=alt.Y("Role:N", sort="-x", title=None),
                        tooltip=["Role", "Fit Index (0-100)", "Readiness", "Core Matched"],
                    )
                    .properties(height=260)
                )
                st.altair_chart(chart, use_container_width=True)
            else:
                st.caption("Role recommendations will appear once your profile is parsed.")

    st.markdown("")

    # Recent JD & Interview Summaries
    bot_l, bot_r = st.columns(2)
    with bot_l:
        with st.container(border=True):
            st.markdown("#### Recent Job Description Analyses")
            if jd_history:
                st.dataframe(jd_history_to_dataframe(jd_history), use_container_width=True, hide_index=True)
            else:
                st.caption("No job descriptions analyzed yet. Visit Job Description Matching to compare a role.")

    with bot_r:
        with st.container(border=True):
            st.markdown("#### Mock Interview Summaries")
            if interview_reports:
                for rep in reversed(interview_reports[-5:]):
                    st.markdown(
                        f"**{rep.target_role}** · {rep.category} ({rep.difficulty}) — "
                        f"**{rep.average_score}/10** ({rep.performance_band})"
                    )
                    st.caption(f"{rep.total_questions} questions · {rep.timestamp}")
            else:
                st.caption("No completed mock interviews yet. Visit Mock Interview to start practicing.")
