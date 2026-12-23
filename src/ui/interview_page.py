"""AI Mock Interview Coach page — one-by-one Q&A, evaluation, follow-ups, final report."""

from __future__ import annotations

import streamlit as st

from src.chains import (
    evaluate_interview_answer,
    generate_interview_questions,
    generate_interview_report,
)
from src.interview import InterviewSessionState
from src.reports import interview_turns_to_dataframe
from src.role_matcher import load_roles
from src.schemas import ResumeProfile
from src.ui.components import render_badges, render_empty_state, render_kpi_card, render_page_header


def _get_session() -> InterviewSessionState:
    if "interview_session" not in st.session_state or not isinstance(
        st.session_state["interview_session"], InterviewSessionState
    ):
        st.session_state["interview_session"] = InterviewSessionState()
    return st.session_state["interview_session"]


def render_interview_page(model_name: str) -> None:
    render_page_header(
        "AI Mock Interview Coach",
        "Practice one question at a time with role-specific, resume-aware questions, structured evaluation, and a final performance report.",
    )

    profile: ResumeProfile | None = st.session_state.get("resume_profile")
    if not profile:
        render_empty_state(
            "Upload your resume first",
            "Mock interview questions are tailored to your actual skills, projects, and experience.",
            button_label="Go to Resume Analysis",
            target_page="Resume Analysis",
        )
        return

    session = _get_session()
    roles = load_roles()
    role_titles = [r["title"] for r in roles]

    # --- Setup Panel when no active/completed session ---
    if not session.active and not session.completed:
        with st.container(border=True):
            st.markdown("#### Configure Your Mock Interview")
            c1, c2 = st.columns(2)
            with c1:
                role_title = st.selectbox("Target Role", role_titles)
                difficulty = st.selectbox("Difficulty Level", ["Beginner", "Entry-Level", "Intermediate"], index=1)
            with c2:
                category = st.selectbox(
                    "Interview Category",
                    [
                        "Mixed Technical & Conceptual",
                        "Core Technical",
                        "Project & Resume Deep-Dive",
                        "Scenario & Problem Solving",
                        "Behavioral & Communication",
                    ],
                )
                num_q = st.slider("Number of Questions", min_value=2, max_value=8, value=4)

            if st.button("Start Mock Interview", type="primary"):
                try:
                    with st.spinner("Preparing tailored interview questions..."):
                        plan = generate_interview_questions(
                            profile=profile,
                            role_title=role_title,
                            category=category,
                            difficulty=difficulty,
                            num_questions=num_q,
                            model_name=model_name,
                        )
                    if not plan.questions:
                        st.error("Could not generate questions. Please try again.")
                    else:
                        new_session = InterviewSessionState(
                            active=True,
                            completed=False,
                            role_title=role_title,
                            category=category,
                            difficulty=difficulty,
                            questions=plan.questions,
                        )
                        st.session_state["interview_session"] = new_session
                        st.rerun()
                except Exception as exc:
                    st.error(str(exc))
        return

    # --- Active Interview Loop ---
    if session.active and not session.completed:
        total = len(session.questions)
        current_q = session.current_question
        if current_q is None:
            session.active = False
            session.completed = True
            st.rerun()
            return

        top_l, top_r = st.columns([3, 1])
        with top_l:
            st.markdown(f"**{session.role_title}** · {session.category} · {session.difficulty}")
        with top_r:
            if st.button("End Session Early", use_container_width=True):
                if session.turns:
                    try:
                        with st.spinner("Generating final interview report..."):
                            report = generate_interview_report(
                                role_title=session.role_title,
                                category=session.category,
                                difficulty=session.difficulty,
                                turns=session.turns,
                                model_name=model_name,
                            )
                        session.final_report = report
                        reports_list = st.session_state.get("interview_reports", [])
                        reports_list.append(report)
                        st.session_state["interview_reports"] = reports_list
                    except Exception as exc:
                        st.error(str(exc))
                session.active = False
                session.completed = True
                st.rerun()

        st.progress((len(session.turns)) / total, text=f"Question {current_q.question_number} of {total}")

        with st.container(border=True):
            st.caption(f"Question {current_q.question_number} · {current_q.question_type} · Topic: {current_q.focus_topic}")
            st.markdown(f"### {current_q.question}")
            if current_q.rationale:
                st.caption(f"_Focus:_ {current_q.rationale}")

        if not session.awaiting_next:
            with st.form(f"answer_form_{current_q.question_number}"):
                user_answer = st.text_area(
                    "Your Answer",
                    height=160,
                    placeholder="Type a clear, structured answer as you would explain it in a real interview...",
                )
                submit_ans = st.form_submit_button("Submit Answer for Evaluation", type="primary")
            if submit_ans:
                if len(user_answer.strip()) < 10:
                    st.warning("Please write a slightly more detailed answer (at least 10 characters).")
                else:
                    try:
                        with st.spinner("Evaluating your response with session context..."):
                            evaluation = evaluate_interview_answer(
                                role_title=session.role_title,
                                category=session.category,
                                difficulty=session.difficulty,
                                question_number=current_q.question_number,
                                question=current_q.question,
                                focus_topic=current_q.focus_topic,
                                user_answer=user_answer,
                                chat_history=session.chat_history,
                                model_name=model_name,
                            )
                        session.record_turn(user_answer, evaluation)
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
        else:
            ev = session.latest_evaluation
            if ev:
                with st.container(border=True):
                    st.markdown(f"#### Evaluation — **{ev.overall_score:.1f} / 10**")
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Technical", f"{ev.technical_correctness}/5")
                    m2.metric("Conceptual", f"{ev.conceptual_understanding}/5")
                    m3.metric("Completeness", f"{ev.completeness}/5")
                    m4.metric("Clarity", f"{ev.clarity}/5")

                    st.markdown("**Constructive Feedback**")
                    st.write(ev.constructive_feedback)

                    if ev.missing_concepts:
                        st.markdown("**Missing Concepts to Cover**")
                        render_badges(ev.missing_concepts, tone="amber")

                    st.markdown("**Suggested Stronger Answer**")
                    st.info(ev.stronger_answer)

                    if ev.follow_up_question:
                        st.caption(f"**Follow-up question to think about:** {ev.follow_up_question}")

            is_last = session.current_index + 1 >= total
            btn_label = "Finish & Generate Final Report" if is_last else "Next Question →"
            if st.button(btn_label, type="primary"):
                if session.advance():
                    st.rerun()
                else:
                    try:
                        with st.spinner("Compiling your final interview report..."):
                            report = generate_interview_report(
                                role_title=session.role_title,
                                category=session.category,
                                difficulty=session.difficulty,
                                turns=session.turns,
                                model_name=model_name,
                            )
                        session.final_report = report
                        reports_list = st.session_state.get("interview_reports", [])
                        reports_list.append(report)
                        st.session_state["interview_reports"] = reports_list
                        session.active = False
                        session.completed = True
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
        return

    # --- Completed Interview Report ---
    report = session.final_report
    if report:
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_kpi_card("Average Score", f"{report.average_score:.1f}/10", report.performance_band)
        with k2:
            render_kpi_card("Role", report.target_role)
        with k3:
            render_kpi_card("Difficulty", report.difficulty, report.category)
        with k4:
            render_kpi_card("Questions Answered", str(report.total_questions), report.timestamp)

        with st.container(border=True):
            st.markdown("#### Executive Summary")
            st.write(report.executive_summary)

            s_l, s_r = st.columns(2)
            with s_l:
                st.markdown("**Strengths**")
                for item in report.strengths:
                    st.markdown(f"- {item}")
            with s_r:
                st.markdown("**Areas to Improve**")
                for item in report.weaknesses:
                    st.markdown(f"- {item}")

            st.markdown("**Topics to Revise**")
            render_badges(report.topics_to_revise, tone="amber")

            if report.recommended_next_steps:
                st.markdown("**Recommended Next Steps**")
                for step in report.recommended_next_steps:
                    st.markdown(f"- {step}")

    if session.turns:
        with st.container(border=True):
            st.markdown("#### Question-by-Question Breakdown")
            df = interview_turns_to_dataframe(session.turns)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.download_button(
                "Download Interview Report (.csv)",
                data=df.to_csv(index=False),
                file_name="mock_interview_results.csv",
                mime="text/csv",
            )

    if st.button("Start New Mock Interview", type="primary"):
        st.session_state["interview_session"] = InterviewSessionState()
        st.rerun()
