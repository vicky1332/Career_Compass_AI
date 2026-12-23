"""Job Description Matching page — compare pasted/uploaded JDs truthfully against resume."""

from __future__ import annotations

import streamlit as st

from src.chains import analyze_job_description
from src.config import SAMPLES_DIR
from src.document_loader import SUPPORTED_JD_EXTENSIONS, process_uploaded_file
from src.reports import jd_history_to_dataframe
from src.schemas import JDAnalysisReport, ResumeProfile
from src.ui.components import render_badges, render_disclaimer, render_empty_state, render_kpi_card, render_page_header


def render_jd_page(model_name: str) -> None:
    render_page_header(
        "Job Description Matching",
        "Compare a target job description against your resume for transparent compatibility scoring, gap analysis, and truthful bullet rewrites.",
    )

    profile: ResumeProfile | None = st.session_state.get("resume_profile")
    if not profile:
        render_empty_state(
            "Upload your resume first",
            "We need your extracted resume profile to compare skills, experience, and projects against a job description.",
            button_label="Go to Resume Analysis",
            target_page="Resume Analysis",
        )
        return

    render_disclaimer(
        "Compatibility scores (0–100) are calculated deterministically in Python (75% required skills, 25% preferred skills). "
        "All rewritten summaries and bullet points remain strictly truthful to your original resume."
    )

    with st.container(border=True):
        input_mode = st.radio(
            "Job description input",
            ["Paste Text", "Upload File (PDF / DOCX / TXT)"],
            horizontal=True,
            key="jd_input_mode",
        )
        jd_text = ""

        if input_mode == "Paste Text":
            sample_jd_path = SAMPLES_DIR / "sample_jd.txt"
            col_lbl, col_sample = st.columns([3, 1.2])
            with col_sample:
                if sample_jd_path.exists() and st.button("Load Sample JD", use_container_width=True):
                    st.session_state["jd_text_input"] = sample_jd_path.read_text(encoding="utf-8")
                    st.rerun()
            jd_text = st.text_area(
                "Paste the full job description",
                value=st.session_state.get("jd_text_input", ""),
                height=210,
                placeholder="Paste responsibilities, required skills, preferred qualifications...",
            )
            st.session_state["jd_text_input"] = jd_text
        else:
            jd_file = st.file_uploader(
                "Upload job description",
                type=["pdf", "docx", "txt"],
                accept_multiple_files=False,
                key="jd_file_uploader",
                help="Supported formats: text-based PDF, DOCX, and TXT files (max 200 MB).",
            )
            if jd_file is not None:
                file_sig = (jd_file.name, jd_file.size)
                if st.session_state.get("jd_uploaded_sig") != file_sig:
                    try:
                        with st.spinner(f"Reading {jd_file.name}..."):
                            doc = process_uploaded_file(
                                jd_file,
                                allowed_extensions=SUPPORTED_JD_EXTENSIONS,
                            )
                        st.session_state["jd_uploaded_sig"] = file_sig
                        st.session_state["jd_uploaded_text"] = doc.full_text
                        st.session_state["jd_uploaded_meta"] = {
                            "filename": doc.filename,
                            "word_count": doc.word_count,
                            "page_count": doc.page_count,
                            "char_count": doc.char_count,
                            "file_type": doc.file_type,
                        }
                        st.session_state.pop("jd_upload_error", None)
                    except Exception as exc:
                        st.session_state["jd_uploaded_sig"] = file_sig
                        st.session_state["jd_uploaded_text"] = ""
                        st.session_state["jd_uploaded_meta"] = None
                        st.session_state["jd_upload_error"] = str(exc)

                if st.session_state.get("jd_upload_error"):
                    st.error(st.session_state["jd_upload_error"])
                elif st.session_state.get("jd_uploaded_text"):
                    meta = st.session_state.get("jd_uploaded_meta") or {}
                    jd_text = st.session_state["jd_uploaded_text"]
                    page_count = meta.get("page_count", 1)
                    st.success(
                        f"Loaded **{meta.get('filename', jd_file.name)}** "
                        f"({meta.get('file_type', 'DOC')}, {page_count} page(s), "
                        f"{meta.get('word_count', len(jd_text.split()))} words — full document sent to AI)."
                    )
                    with st.expander("Preview full extracted text"):
                        st.text_area(
                            "Extracted text (complete document)",
                            value=jd_text,
                            height=280,
                            disabled=True,
                            label_visibility="collapsed",
                        )
            else:
                st.session_state.pop("jd_uploaded_sig", None)
                st.session_state.pop("jd_uploaded_text", None)
                st.session_state.pop("jd_uploaded_meta", None)
                st.session_state.pop("jd_upload_error", None)
                st.caption("Select a text-based PDF, DOCX, or TXT file from your computer, or switch to **Paste Text**.")

        include_rewrites = st.checkbox(
            "Generate truthful improved professional summary & rewritten bullets",
            value=True,
            key="jd_include_rewrites",
        )
        analyze_btn = st.button(
            "Analyze Job Match",
            type="primary",
            disabled=len(jd_text.strip()) < 30,
            key="jd_analyze_btn",
        )

    if analyze_btn:
        try:
            with st.spinner("Extracting JD requirements & computing deterministic compatibility..."):
                report = analyze_job_description(
                    profile=profile,
                    jd_text=jd_text,
                    include_rewrites=include_rewrites,
                    model_name=model_name,
                )
            st.session_state["latest_jd_report"] = report
            history: list[JDAnalysisReport] = st.session_state.get("jd_history", [])
            history.append(report)
            st.session_state["jd_history"] = history
            st.success(f"Analysis complete for {report.job_title} ({report.compatibility_score}/100).")
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    report: JDAnalysisReport | None = st.session_state.get("latest_jd_report")
    if not report:
        return

    st.markdown("---")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Compatibility Index", f"{report.compatibility_score:.1f}/100", report.job_title)
    with k2:
        render_kpi_card("Matched Required", str(len(report.matched_required)), f"{len(report.missing_required)} missing")
    with k3:
        render_kpi_card("Matched Preferred", str(len(report.matched_preferred)), f"{len(report.missing_preferred)} missing")
    with k4:
        render_kpi_card("Partial Matches", str(len(report.partially_matched)), report.company or "Target company")

    st.progress(min(1.0, report.compatibility_score / 100.0))

    c_l, c_r = st.columns(2)
    with c_l:
        with st.container(border=True):
            st.markdown("#### Matching Skills")
            st.caption("Required")
            render_badges(report.matched_required, tone="green", empty_text="No required skills matched.")
            st.caption("Preferred")
            render_badges(report.matched_preferred, tone="indigo", empty_text="No preferred skills matched.")
    with c_r:
        with st.container(border=True):
            st.markdown("#### Missing Skills")
            st.caption("Required (high priority)")
            render_badges(report.missing_required, tone="rose", empty_text="All required skills covered!")
            st.caption("Preferred (nice to have)")
            render_badges(report.missing_preferred, tone="amber", empty_text="All preferred skills covered!")

    e_l, e_r = st.columns(2)
    with e_l:
        with st.container(border=True):
            st.markdown("#### Relevant Resume Evidence")
            if report.relevant_evidence:
                for ev in report.relevant_evidence:
                    st.markdown(f"- {ev}")
            else:
                st.caption("No specific supporting evidence highlighted.")
            if report.partially_matched:
                st.markdown("**Partially Matched Requirements**")
                for pm in report.partially_matched:
                    st.markdown(f"- {pm}")
    with e_r:
        with st.container(border=True):
            st.markdown("#### Suggestions to Improve Alignment")
            if report.alignment_suggestions:
                for sug in report.alignment_suggestions:
                    st.markdown(f"- {sug}")
            else:
                st.caption("No additional suggestions.")

    if report.improved_summary or report.rewritten_bullets:
        with st.container(border=True):
            st.markdown("#### Truthful Resume Refinement Suggestions")
            st.caption("Written strictly from facts already in your resume — nothing fabricated.")
            if report.improved_summary:
                st.markdown("**Suggested Professional Summary**")
                st.info(report.improved_summary)
            if report.rewritten_bullets:
                st.markdown("**Rewritten Experience / Project Descriptions**")
                for b in report.rewritten_bullets:
                    st.markdown(f"**{b.original_context}**")
                    bc1, bc2 = st.columns(2)
                    with bc1:
                        st.caption("Original")
                        st.write(b.original_text)
                    with bc2:
                        st.caption("Improved (Truthful Rewrite)")
                        st.success(b.improved_text)
                    if b.why_better:
                        st.caption(f"Why it helps: {b.why_better}")

    history = st.session_state.get("jd_history", [])
    if len(history) > 1:
        with st.expander(f"Analysis History ({len(history)} total)"):
            st.dataframe(jd_history_to_dataframe(history), use_container_width=True, hide_index=True)
