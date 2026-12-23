"""CareerCompass AI — Main Streamlit Application Entry Point."""

from __future__ import annotations

import streamlit as st

from src.config import DEFAULT_SCORING_WEIGHTS, SUPPORTED_MODELS, get_settings
from src.interview import InterviewSessionState
from src.ui.dashboard import render_dashboard_page
from src.ui.interview_page import render_interview_page
from src.ui.jd_page import render_jd_page
from src.ui.resume_page import render_resume_page
from src.ui.roadmap_page import render_roadmap_page
from src.ui.roles_page import render_roles_page
from src.ui.styles import inject_styles

NAV_PAGES = [
    "Dashboard",
    "Resume Analysis",
    "Career Recommendations",
    "Learning Roadmap",
    "Job Description Matching",
    "Mock Interview",
]


def _init_session_state() -> None:
    defaults = {
        "resume_profile": None,
        "resume_meta": {},
        "role_matches": [],
        "role_rationales": {},
        "scoring_weights": dict(DEFAULT_SCORING_WEIGHTS),
        "selected_role_id": None,
        "learning_roadmap": None,
        "roadmap_completed_phases": set(),
        "jd_text_input": "",
        "latest_jd_report": None,
        "jd_history": [],
        "interview_session": InterviewSessionState(),
        "interview_reports": [],
        "current_page": "Dashboard",
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def _reset_session_data() -> None:
    """Clear all ephemeral user session data safely."""
    keep_keys = set()
    for key in list(st.session_state.keys()):
        if key not in keep_keys:
            del st.session_state[key]
    _init_session_state()


def main() -> None:
    st.set_page_config(
        page_title="CareerCompass AI",
        page_icon="🧭",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_styles()
    _init_session_state()

    # Handle programmatic navigation from buttons
    if "nav_target" in st.session_state:
        target = st.session_state.pop("nav_target")
        if target in NAV_PAGES:
            st.session_state["current_page"] = target

    settings = get_settings()

    with st.sidebar:
        st.markdown(
            """
            <div class="cc-brand">
                <div class="cc-brand-icon">CC</div>
                <div>
                    <div class="cc-brand-title">CareerCompass AI</div>
                    <div class="cc-brand-sub">Career Development Platform</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Navigation
        current_idx = NAV_PAGES.index(st.session_state["current_page"]) if st.session_state["current_page"] in NAV_PAGES else 0
        selected_page = st.radio(
            "Navigation",
            options=NAV_PAGES,
            index=current_idx,
            label_visibility="collapsed",
        )
        st.session_state["current_page"] = selected_page

        st.markdown("---")

        # API Status indicator
        if settings.has_api_key:
            st.markdown(
                '<div class="cc-status-pill cc-status-ok">● Gemini API Connected</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="cc-status-pill cc-status-warn">● API Key Missing</div>',
                unsafe_allow_html=True,
            )
            st.caption("Set `GEMINI_API_KEY` in `.env` or `.streamlit/secrets.toml` to enable AI chains.")

        model_options = list(SUPPORTED_MODELS)
        if settings.model_name not in model_options:
            model_options.insert(0, settings.model_name)
        model_name = st.selectbox(
            "Gemini Model",
            options=model_options,
            index=model_options.index(settings.model_name),
            help="Select the Google Gemini model used by LangChain.",
        )

        st.markdown("---")
        # Session Progress Snapshot
        has_resume = st.session_state.get("resume_profile") is not None
        has_roadmap = st.session_state.get("learning_roadmap") is not None
        jd_count = len(st.session_state.get("jd_history", []))
        int_count = len(st.session_state.get("interview_reports", []))

        st.caption(
            f"**Session Status**\n"
            f"- Resume: {'✅ Parsed' if has_resume else '○ Pending'}\n"
            f"- Roadmap: {'✅ Ready' if has_roadmap else '○ Pending'}\n"
            f"- JD Analyses: **{jd_count}**\n"
            f"- Interviews: **{int_count}**"
        )

        st.markdown("---")
        st.caption("Privacy: Resumes are processed in temporary session memory only and are not saved permanently.")
        if st.button("Reset Session Data", use_container_width=True):
            _reset_session_data()
            st.rerun()

    # Route to active page
    if selected_page == "Dashboard":
        render_dashboard_page()
    elif selected_page == "Resume Analysis":
        render_resume_page(model_name=model_name)
    elif selected_page == "Career Recommendations":
        render_roles_page(model_name=model_name)
    elif selected_page == "Learning Roadmap":
        render_roadmap_page(model_name=model_name)
    elif selected_page == "Job Description Matching":
        render_jd_page(model_name=model_name)
    elif selected_page == "Mock Interview":
        render_interview_page(model_name=model_name)


if __name__ == "__main__":
    main()
