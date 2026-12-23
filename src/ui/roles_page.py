"""Career Recommendations page — deterministic scoring + grounded Gemini rationales."""

from __future__ import annotations

import altair as alt
import streamlit as st

from src.chains import generate_role_rationales
from src.config import DEFAULT_SCORING_WEIGHTS
from src.reports import role_matches_to_dataframe
from src.role_matcher import calculate_role_matches
from src.schemas import ResumeProfile
from src.ui.components import (
    render_badges,
    render_disclaimer,
    render_empty_state,
    render_page_header,
    score_tone,
)


def render_roles_page(model_name: str) -> None:
    render_page_header(
        "Career Role Recommendations",
        "Compare your extracted profile against six structured entry-level technology role competency profiles.",
    )

    profile: ResumeProfile | None = st.session_state.get("resume_profile")
    if not profile:
        render_empty_state(
            "No resume profile yet",
            "Upload and parse your resume first so we can calculate transparent competency alignment for each role.",
            button_label="Go to Resume Analysis",
            target_page="Resume Analysis",
        )
        return

    render_disclaimer(
        "Role-fit scores (0–100) are calculated deterministically in Python from configurable competency weights. "
        "They indicate skill and project alignment — NOT a hiring probability."
    )

    # Configurable scoring weights
    with st.expander("Configure Scoring Weights (Python Deterministic Engine)"):
        current_w = st.session_state.get("scoring_weights", dict(DEFAULT_SCORING_WEIGHTS))
        wc1, wc2, wc3, wc4, wc5 = st.columns(5)
        with wc1:
            w_core = st.number_input("Core Skills", min_value=0.0, max_value=100.0, value=float(current_w["core_skills"]), step=5.0)
        with wc2:
            w_sec = st.number_input("Secondary Skills", min_value=0.0, max_value=100.0, value=float(current_w["secondary_skills"]), step=5.0)
        with wc3:
            w_bonus = st.number_input("Bonus Skills", min_value=0.0, max_value=100.0, value=float(current_w["bonus_skills"]), step=5.0)
        with wc4:
            w_proj = st.number_input("Projects", min_value=0.0, max_value=100.0, value=float(current_w["projects"]), step=5.0)
        with wc5:
            w_edu = st.number_input("Edu & Exp", min_value=0.0, max_value=100.0, value=float(current_w["education_experience"]), step=5.0)

        col_apply, col_reset = st.columns([1.2, 1])
        with col_apply:
            if st.button("Recalculate Scores", type="primary"):
                new_weights = {
                    "core_skills": w_core,
                    "secondary_skills": w_sec,
                    "bonus_skills": w_bonus,
                    "projects": w_proj,
                    "education_experience": w_edu,
                }
                st.session_state["scoring_weights"] = new_weights
                st.session_state["role_matches"] = calculate_role_matches(profile, weights=new_weights)
                st.success("Scores updated using your custom weights (automatically normalized to 100).")
                st.rerun()
        with col_reset:
            if st.button("Reset Default Weights"):
                st.session_state["scoring_weights"] = dict(DEFAULT_SCORING_WEIGHTS)
                st.session_state["role_matches"] = calculate_role_matches(profile, weights=DEFAULT_SCORING_WEIGHTS)
                st.rerun()

    matches = st.session_state.get("role_matches") or calculate_role_matches(profile)
    st.session_state["role_matches"] = matches
    rationales = st.session_state.get("role_rationales", {})

    # Chart + Action bar
    act_l, act_r = st.columns([2, 1])
    with act_l:
        st.download_button(
            "Download Comparison Table (.csv)",
            data=role_matches_to_dataframe(matches).to_csv(index=False),
            file_name="career_role_comparison.csv",
            mime="text/csv",
        )
    with act_r:
        if st.button("Generate AI Career Advice for All Roles", type="primary", use_container_width=True):
            try:
                with st.spinner("Generating grounded career rationales with Gemini..."):
                    new_rat = generate_role_rationales(profile, matches, model_name=model_name)
                st.session_state["role_rationales"] = new_rat
                st.success("Personalised role explanations generated.")
                st.rerun()
            except Exception as exc:
                st.error(str(exc))

    # Comparison bar chart
    df_roles = role_matches_to_dataframe(matches)
    chart = (
        alt.Chart(df_roles)
        .mark_bar(cornerRadiusEnd=6, color="#4F46E5")
        .encode(
            x=alt.X("Fit Index (0-100):Q", scale=alt.Scale(domain=[0, 100])),
            y=alt.Y("Role:N", sort="-x", title=None),
            tooltip=["Role", "Fit Index (0-100)", "Readiness", "Core Matched", "Missing Core Skills"],
        )
        .properties(height=240)
    )
    st.altair_chart(chart, use_container_width=True)

    # Detailed role cards
    for idx, match in enumerate(matches):
        tone = score_tone(match.fit_score)
        with st.container(border=True):
            head_l, head_r = st.columns([3, 1.1])
            with head_l:
                st.markdown(f"### {idx + 1}. {match.role_title}")
                st.caption(f"{match.category} · {match.readiness_label}")
                st.write(match.summary)
            with head_r:
                st.metric("Fit Index", f"{match.fit_score:.1f} / 100")
                st.progress(min(1.0, match.fit_score / 100.0))

            c_left, c_right = st.columns(2)
            with c_left:
                st.markdown("**Matched Core & Secondary Skills**")
                render_badges(
                    match.matched_core_skills + match.matched_secondary_skills,
                    tone="green",
                    empty_text="No direct matches yet.",
                )
                if match.inferred_matches:
                    st.caption("Inferred (partial credit):")
                    render_badges(match.inferred_matches, tone="amber")
            with c_right:
                st.markdown("**Missing Core Skills**")
                render_badges(match.missing_core_skills, tone="rose", empty_text="All core skills covered!")
                if match.missing_secondary_skills:
                    st.caption("Missing secondary skills:")
                    render_badges(match.missing_secondary_skills[:6], tone="slate")

            # Grounded AI rationale if generated
            rat = rationales.get(match.role_id)
            if rat:
                st.info(f"**Personalised Assessment:** {rat.why_it_fits}\n\n**Next Practical Step:** {rat.next_step_tip}")
            else:
                st.caption(" • ".join(match.recommendation_reasons[:3]))

            with st.expander("View Responsibilities & Score Breakdown"):
                r_col, b_col = st.columns([1.4, 1])
                with r_col:
                    st.markdown("**Typical Responsibilities**")
                    for resp in match.responsibilities:
                        st.markdown(f"- {resp}")
                    if match.relevant_projects:
                        st.markdown("**Supporting Projects**")
                        render_badges(match.relevant_projects, tone=tone)
                with b_col:
                    bd = match.breakdown
                    st.markdown("**Transparent Score Breakdown**")
                    st.markdown(
                        f"- Core skills: **{bd.core_skills_score}**\n"
                        f"- Secondary skills: **{bd.secondary_skills_score}**\n"
                        f"- Bonus skills: **{bd.bonus_skills_score}**\n"
                        f"- Relevant projects: **{bd.projects_score}**\n"
                        f"- Education & experience: **{bd.education_experience_score}**\n"
                        f"- **Total Fit Index: {bd.total_score}/100**"
                    )

            btn_col, _ = st.columns([1.4, 3])
            with btn_col:
                if st.button(f"Build Learning Roadmap →", key=f"rm_btn_{match.role_id}"):
                    st.session_state["selected_role_id"] = match.role_id
                    st.session_state["nav_target"] = "Learning Roadmap"
                    st.rerun()
