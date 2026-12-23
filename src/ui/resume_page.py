"""Resume Analysis page — upload PDF/DOCX, parse with LangChain, review & edit profile."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.chains import parse_resume_chunks
from src.config import SAMPLES_DIR, SKILL_CATEGORIES
from src.document_loader import SUPPORTED_RESUME_EXTENSIONS, process_document_bytes, process_uploaded_file
from src.reports import build_profile_json, skills_to_dataframe
from src.role_matcher import calculate_role_matches
from src.schemas import (
    CertificationItem,
    EducationItem,
    ExperienceItem,
    PersonalInfo,
    ProjectItem,
    ResumeProfile,
    SkillItem,
)
from src.ui.components import render_badges, render_page_header


def _update_profile_and_matches(profile: ResumeProfile) -> None:
    st.session_state["resume_profile"] = profile
    weights = st.session_state.get("scoring_weights")
    st.session_state["role_matches"] = calculate_role_matches(profile, weights=weights)
    # Invalidate cached LLM rationales whenever the profile changes
    st.session_state["role_rationales"] = {}


def render_resume_page(model_name: str) -> None:
    render_page_header(
        "Resume Analysis",
        "Upload a text-based PDF or DOCX resume. LangChain loaders & splitters extract a deduplicated profile that you can review and edit.",
    )

    sample_docx = SAMPLES_DIR / "sample_resume.docx"
    sample_pdf = SAMPLES_DIR / "sample_resume.pdf"

    with st.container(border=True):
        col_up, col_sample = st.columns([2.2, 1])
        with col_up:
            uploaded = st.file_uploader(
                "Upload your resume (PDF or DOCX)",
                type=["pdf", "docx"],
                help="Text-based PDFs and DOCX files are supported. Files are processed in temporary session memory only.",
            )
            parse_btn = st.button(
                "Parse Resume with AI",
                type="primary",
                disabled=uploaded is None,
                use_container_width=False,
            )

        with col_sample:
            st.markdown("**Try with synthetic sample**")
            st.caption("No resume handy? Load our clearly labeled synthetic sample resume.")
            sample_choice = None
            if sample_docx.exists() or sample_pdf.exists():
                options = []
                if sample_pdf.exists():
                    options.append("PDF")
                if sample_docx.exists():
                    options.append("DOCX")
                sample_choice = st.selectbox("Sample format", options, label_visibility="collapsed")
                if st.button("Load & Parse Sample", use_container_width=True):
                    target = sample_pdf if sample_choice == "PDF" else sample_docx
                    try:
                        with st.spinner(f"Loading {target.name} with LangChain..."):
                            doc = process_document_bytes(
                                target.read_bytes(),
                                target.name,
                                allowed_extensions=SUPPORTED_RESUME_EXTENSIONS,
                            )
                        progress = st.progress(0.0, text="Extracting structured profile...")
                        profile = parse_resume_chunks(
                            doc.chunks,
                            model_name=model_name,
                            progress_callback=lambda i, t: progress.progress(i / t, text=f"Processing chunk {i} of {t}..."),
                        )
                        progress.empty()
                        st.session_state["resume_meta"] = {
                            "filename": doc.filename,
                            "pages": doc.page_count,
                            "words": doc.word_count,
                            "chunks": len(doc.chunks),
                        }
                        _update_profile_and_matches(profile)
                        st.success(f"Sample resume parsed successfully ({len(profile.skills)} skills extracted).")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
            else:
                st.caption("Sample files not found.")

    if parse_btn and uploaded is not None:
        try:
            with st.spinner("Reading document with LangChain loader..."):
                doc = process_uploaded_file(uploaded, allowed_extensions=SUPPORTED_RESUME_EXTENSIONS)
            progress = st.progress(0.0, text="Extracting structured resume profile...")
            profile = parse_resume_chunks(
                doc.chunks,
                model_name=model_name,
                progress_callback=lambda i, t: progress.progress(i / t, text=f"Extracting chunk {i} of {t}..."),
            )
            progress.empty()
            st.session_state["resume_meta"] = {
                "filename": doc.filename,
                "pages": doc.page_count,
                "words": doc.word_count,
                "chunks": len(doc.chunks),
            }
            _update_profile_and_matches(profile)
            st.success(
                f"Resume parsed! Found {len(profile.skills)} unique skills, "
                f"{len(profile.projects)} project(s), and {len(profile.experience)} experience entry(ies)."
            )
            st.rerun()
        except Exception as exc:
            st.error(str(exc))

    profile: ResumeProfile | None = st.session_state.get("resume_profile")
    if not profile:
        st.info("Upload a resume above and click **Parse Resume with AI** to view and edit your structured career profile.")
        return

    meta = st.session_state.get("resume_meta", {})
    if meta:
        st.caption(
            f"Source: **{meta.get('filename', 'resume')}** · "
            f"{meta.get('pages', 1)} page(s) · {meta.get('words', 0)} words · "
            f"{meta.get('chunks', 1)} LangChain chunk(s) processed (ephemeral session only)."
        )

    tab_overview, tab_skills, tab_edit = st.tabs(["Profile Overview", "Categorised Skills", "Review & Edit Profile"])

    # --- Tab 1: Overview ---
    with tab_overview:
        pi = profile.personal_info
        with st.container(border=True):
            st.subheader(pi.full_name or "Name not specified")
            contact_parts = [p for p in [pi.email, pi.phone, pi.location, pi.linkedin, pi.github, pi.portfolio] if p]
            if contact_parts:
                st.caption(" · ".join(contact_parts))
            if pi.summary:
                st.write(pi.summary)

        col_a, col_b = st.columns(2)
        with col_a:
            with st.container(border=True):
                st.markdown("#### Education")
                if profile.education:
                    for edu in profile.education:
                        st.markdown(f"**{edu.degree}** — {edu.field_of_study}")
                        sub = [x for x in [edu.institution, f"{edu.start_date} – {edu.end_date}".strip(" –"), edu.grade] if x]
                        st.caption(" · ".join(sub))
                else:
                    st.caption("No education entries extracted.")

            with st.container(border=True):
                st.markdown("#### Certifications")
                if profile.certifications:
                    for cert in profile.certifications:
                        st.markdown(f"- **{cert.name}** — {cert.issuer} ({cert.date})")
                else:
                    st.caption("No certifications extracted.")

        with col_b:
            with st.container(border=True):
                st.markdown("#### Internships & Experience")
                if profile.experience:
                    for exp in profile.experience:
                        st.markdown(f"**{exp.role}** · {exp.company}")
                        st.caption(f"{exp.duration} {f'· {exp.location}' if exp.location else ''}")
                        for h in exp.highlights:
                            st.markdown(f"- {h}")
                        if exp.technologies:
                            render_badges(exp.technologies, tone="slate")
                else:
                    st.caption("No experience entries extracted.")

        with st.container(border=True):
            st.markdown("#### Projects")
            if profile.projects:
                for proj in profile.projects:
                    st.markdown(f"**{proj.title}**")
                    if proj.description:
                        st.write(proj.description)
                    if proj.outcomes:
                        for o in proj.outcomes:
                            st.markdown(f"- {o}")
                    if proj.technologies:
                        render_badges(proj.technologies, tone="indigo")
                    st.divider()
            else:
                st.caption("No project entries extracted.")

        d1, d2 = st.columns(2)
        with d1:
            st.download_button(
                "Download Profile JSON",
                data=build_profile_json(profile),
                file_name="resume_profile.json",
                mime="application/json",
                use_container_width=True,
            )
        with d2:
            st.download_button(
                "Download Skills CSV",
                data=skills_to_dataframe(profile).to_csv(index=False),
                file_name="extracted_skills.csv",
                mime="text/csv",
                use_container_width=True,
            )

    # --- Tab 2: Categorised Skills ---
    with tab_skills:
        st.caption(
            "Explicit skills were directly named in your resume. "
            "Inferred skills were strongly implied by project or work descriptions."
        )
        grouped = profile.skills_by_category()
        cols = st.columns(2)
        ordered_cats = [c for c in SKILL_CATEGORIES if c in grouped]
        for idx, cat in enumerate(ordered_cats):
            with cols[idx % 2]:
                with st.container(border=True):
                    st.markdown(f"**{cat}** ({len(grouped[cat])})")
                    explicit_s = [s.name for s in grouped[cat] if s.source == "explicit"]
                    inferred_s = [s.name for s in grouped[cat] if s.source == "inferred"]
                    if explicit_s:
                        st.caption("Explicit")
                        render_badges(explicit_s, tone="indigo")
                    if inferred_s:
                        st.caption("Inferred")
                        render_badges(inferred_s, tone="amber")

        with st.expander("View full skills table with evidence"):
            st.dataframe(skills_to_dataframe(profile), use_container_width=True, hide_index=True)

    # --- Tab 3: Review & Edit ---
    with tab_edit:
        st.caption("Correct any extraction mistakes below. Saving updates your role recommendations immediately.")
        with st.form("edit_profile_form"):
            st.markdown("##### Personal & Contact Information")
            p1, p2 = st.columns(2)
            with p1:
                full_name = st.text_input("Full Name", value=profile.personal_info.full_name)
                email = st.text_input("Email", value=profile.personal_info.email)
                location = st.text_input("Location", value=profile.personal_info.location)
            with p2:
                phone = st.text_input("Phone", value=profile.personal_info.phone)
                linkedin = st.text_input("LinkedIn", value=profile.personal_info.linkedin)
                github = st.text_input("GitHub", value=profile.personal_info.github)
            summary = st.text_area("Professional Summary", value=profile.personal_info.summary, height=90)

            st.markdown("##### Skills (add, edit, or delete rows)")
            skills_df = skills_to_dataframe(profile)
            edited_skills_df = st.data_editor(
                skills_df,
                num_rows="dynamic",
                use_container_width=True,
                column_config={
                    "Category": st.column_config.SelectboxColumn("Category", options=SKILL_CATEGORIES, required=True),
                    "Source": st.column_config.SelectboxColumn("Source", options=["Explicit", "Inferred"], required=True),
                },
            )

            submitted = st.form_submit_button("Save Profile Changes & Recalculate Fit", type="primary")
            if submitted:
                new_skills: list[SkillItem] = []
                for _, row in edited_skills_df.iterrows():
                    name = str(row.get("Skill", "") or "").strip()
                    if not name:
                        continue
                    cat = str(row.get("Category", "Development Tools") or "Development Tools")
                    if cat not in SKILL_CATEGORIES:
                        cat = "Development Tools"
                    src_raw = str(row.get("Source", "Explicit") or "Explicit").strip().lower()
                    src = "inferred" if src_raw == "inferred" else "explicit"
                    evidence = str(row.get("Evidence", "") or "").strip()
                    new_skills.append(SkillItem(name=name, category=cat, source=src, evidence=evidence))

                updated = ResumeProfile(
                    personal_info=PersonalInfo(
                        full_name=full_name.strip(),
                        email=email.strip(),
                        phone=phone.strip(),
                        location=location.strip(),
                        linkedin=linkedin.strip(),
                        github=github.strip(),
                        portfolio=profile.personal_info.portfolio,
                        summary=summary.strip(),
                    ),
                    education=[EducationItem(**e.model_dump()) for e in profile.education],
                    skills=new_skills,
                    experience=[ExperienceItem(**e.model_dump()) for e in profile.experience],
                    projects=[ProjectItem(**p.model_dump()) for p in profile.projects],
                    certifications=[CertificationItem(**c.model_dump()) for c in profile.certifications],
                )
                _update_profile_and_matches(updated)
                st.success("Profile updated and role-fit scores recalculated.")
                st.rerun()
