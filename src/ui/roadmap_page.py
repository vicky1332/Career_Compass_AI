"""Personalised Learning Roadmap page with phase tracking and downloads."""

from __future__ import annotations

import streamlit as st

from src.chains import generate_learning_roadmap
from src.reports import roadmap_to_dataframe
from src.role_matcher import calculate_role_matches, load_roles
from src.schemas import LearningRoadmap, ResumeProfile
from src.ui.components import render_badges, render_empty_state, render_kpi_card, render_page_header


def render_roadmap_page(model_name: str) -> None:
    render_page_header(
        "Personalised Learning Roadmap",
        "Select your target role to get a gap-focused, phased learning plan tailored to what you already know.",
    )

    profile: ResumeProfile | None = st.session_state.get("resume_profile")
    if not profile:
        render_empty_state(
            "Upload your resume first",
            "We compare your current skills against the target role so we never waste your time on topics you already know.",
            button_label="Go to Resume Analysis",
            target_page="Resume Analysis",
        )
        return

    roles = load_roles()
    role_map = {r["id"]: r for r in roles}
    matches = st.session_state.get("role_matches") or calculate_role_matches(profile)
    match_map = {m.role_id: m for m in matches}

    default_role_id = st.session_state.get("selected_role_id")
    if default_role_id not in role_map:
        default_role_id = matches[0].role_id if matches else roles[0]["id"]

    role_ids = list(role_map.keys())
    default_idx = role_ids.index(default_role_id)

    with st.container(border=True):
        c1, c2, c3 = st.columns([1.8, 1.5, 1.2])
        with c1:
            selected_id = st.selectbox(
                "Target Role",
                options=role_ids,
                index=default_idx,
                format_func=lambda rid: f"{role_map[rid]['title']} ({match_map[rid].fit_score:.0f}/100)",
            )
            st.session_state["selected_role_id"] = selected_id
        with c2:
            study_pace = st.selectbox(
                "Weekly Study Pace",
                options=[
                    "Light (4-6 hours/week)",
                    "Moderate (8-10 hours/week)",
                    "Intensive (15-20 hours/week)",
                ],
                index=1,
            )
        with c3:
            st.markdown("<div style='height:1.65rem'></div>", unsafe_allow_html=True)
            gen_btn = st.button("Generate Roadmap", type="primary", use_container_width=True)

    if gen_btn:
        try:
            with st.spinner(f"Designing personalised roadmap for {role_map[selected_id]['title']}..."):
                roadmap = generate_learning_roadmap(
                    profile=profile,
                    role_def=role_map[selected_id],
                    match=match_map[selected_id],
                    study_pace=study_pace,
                    model_name=model_name,
                )
            st.session_state["learning_roadmap"] = roadmap
            st.session_state["roadmap_completed_phases"] = set()
            st.success(f"Roadmap ready for {roadmap.target_role} ({roadmap.total_estimated_weeks} weeks).")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    roadmap: LearningRoadmap | None = st.session_state.get("learning_roadmap")
    if not roadmap:
        sel_match = match_map[selected_id]
        with st.container(border=True):
            st.markdown(f"#### Readiness Preview: {sel_match.role_title}")
            st.markdown("**Already covered:**")
            render_badges(sel_match.matched_core_skills + sel_match.matched_secondary_skills, tone="green")
            st.markdown("**Gaps this roadmap will prioritize:**")
            render_badges(sel_match.missing_core_skills, tone="rose", empty_text="No core gaps — focus will be depth & portfolio!")
        return

    completed: set[int] = st.session_state.get("roadmap_completed_phases", set())
    total_phases = max(1, len(roadmap.phases))
    pct = int(round((len(completed) / total_phases) * 100))

    # Summary KPIs
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Target Role", roadmap.target_role)
    with k2:
        render_kpi_card("Estimated Duration", f"{roadmap.total_estimated_weeks} weeks", f"{len(roadmap.phases)} learning phases")
    with k3:
        render_kpi_card("Progress", f"{pct}%", f"{len(completed)}/{len(roadmap.phases)} phases completed")
    with k4:
        render_kpi_card("Skills to Build", str(len(roadmap.skills_to_improve)), f"{len(roadmap.skills_already_covered)} already covered")

    st.progress(pct / 100.0)

    with st.container(border=True):
        st.markdown("#### Roadmap Overview")
        st.write(roadmap.overview)
        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown("**Skills Already Covered (Skipped from Deep Modules)**")
            render_badges(roadmap.skills_already_covered, tone="green")
        with sc2:
            st.markdown("**Priority Skills to Improve**")
            render_badges(roadmap.skills_to_improve, tone="rose")
        if roadmap.revision_notes:
            st.markdown("**Light Revision Notes (Weakly Evidenced Skills)**")
            for note in roadmap.revision_notes:
                st.caption(f"• {note}")

    # Phase Cards with Progress Checkboxes
    st.markdown("### Learning Phases")
    updated_completed = set(completed)
    for phase in roadmap.phases:
        is_done = phase.phase_number in completed
        with st.container(border=True):
            h_l, h_r = st.columns([3.5, 1])
            with h_l:
                st.markdown(f"#### Phase {phase.phase_number}: {phase.title}")
                st.caption(f"Estimated duration: **{phase.estimated_weeks} week(s)**")
            with h_r:
                checked = st.checkbox(
                    "Completed",
                    value=is_done,
                    key=f"phase_done_{roadmap.target_role}_{phase.phase_number}",
                )
                if checked:
                    updated_completed.add(phase.phase_number)
                else:
                    updated_completed.discard(phase.phase_number)

            render_badges(phase.focus_skills, tone="indigo")

            p1, p2 = st.columns(2)
            with p1:
                st.markdown("**Ordered Topics**")
                for topic in phase.topics:
                    st.markdown(f"- {topic}")
                if phase.practical_exercises:
                    st.markdown("**Practical Exercises**")
                    for ex in phase.practical_exercises:
                        st.markdown(f"- {ex}")
            with p2:
                if phase.project_suggestion:
                    st.markdown("**Mini-Project Suggestion**")
                    st.info(phase.project_suggestion)
                if phase.milestone:
                    st.markdown("**Completion Milestone**")
                    st.success(phase.milestone)
                if phase.resources:
                    st.markdown("**Recommended Resources**")
                    for res in phase.resources:
                        hint = f" — _{res.url_hint}_" if res.url_hint else ""
                        st.markdown(f"- **{res.title}** ({res.resource_type}){hint}")

    if updated_completed != completed:
        st.session_state["roadmap_completed_phases"] = updated_completed
        st.rerun()

    if roadmap.capstone_project:
        with st.container(border=True):
            st.markdown("#### Portfolio Capstone Project")
            st.write(roadmap.capstone_project)

    st.download_button(
        "Download Roadmap (.csv)",
        data=roadmap_to_dataframe(roadmap).to_csv(index=False),
        file_name=f"roadmap_{roadmap.target_role.lower().replace(' ', '_')}.csv",
        mime="text/csv",
    )
