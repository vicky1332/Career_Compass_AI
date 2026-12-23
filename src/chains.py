"""Modular LCEL chains for CareerCompass AI using Google Gemini and Pydantic."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Callable, Optional

from langchain_core.documents import Document
from langchain_core.messages import BaseMessage

from src.config import get_llm
from src.prompts import (
    INTERVIEW_EVAL_PROMPT,
    INTERVIEW_QUESTION_PLAN_PROMPT,
    INTERVIEW_REPORT_PROMPT,
    JD_EXTRACTION_PROMPT,
    JD_INSIGHTS_PROMPT,
    RESUME_EXTRACTION_PROMPT,
    ROADMAP_PROMPT,
    ROLE_RATIONALE_PROMPT,
)
from src.role_matcher import compute_jd_match, merge_resume_profiles
from src.schemas import (
    AnswerEvaluation,
    BatchRoleRationaleOutput,
    ExtractedJDRequirements,
    InterviewFinalReport,
    InterviewQuestionPlan,
    InterviewTurnRecord,
    JDAnalysisReport,
    JDInsightsOutput,
    LearningRoadmap,
    ResumeProfile,
    RoleMatchResult,
    RoleRationaleOutput,
)


def summarize_profile_for_prompt(profile: ResumeProfile) -> str:
    """Create a compact, truthful text representation of a ResumeProfile for prompts."""
    lines: list[str] = []
    pi = profile.personal_info
    if pi.full_name:
        lines.append(f"Name: {pi.full_name}")
    if pi.summary:
        lines.append(f"Summary: {pi.summary}")

    if profile.education:
        lines.append("Education:")
        for edu in profile.education:
            detail = f"- {edu.degree} in {edu.field_of_study} at {edu.institution} ({edu.end_date})"
            if edu.grade:
                detail += f" | Grade: {edu.grade}"
            lines.append(detail.strip())

    explicit = profile.explicit_skill_names()
    inferred = profile.inferred_skill_names()
    if explicit:
        lines.append(f"Explicit Skills: {', '.join(explicit)}")
    if inferred:
        lines.append(f"Inferred Skills: {', '.join(inferred)}")

    if profile.experience:
        lines.append("Experience / Internships:")
        for exp in profile.experience:
            header = f"- {exp.role} at {exp.company} ({exp.duration})"
            lines.append(header)
            for h in exp.highlights[:5]:
                lines.append(f"  * {h}")
            if exp.technologies:
                lines.append(f"  Technologies: {', '.join(exp.technologies)}")

    if profile.projects:
        lines.append("Projects:")
        for proj in profile.projects:
            lines.append(f"- {proj.title}: {proj.description}")
            if proj.technologies:
                lines.append(f"  Technologies: {', '.join(proj.technologies)}")
            for out in proj.outcomes[:3]:
                lines.append(f"  * {out}")

    if profile.certifications:
        lines.append("Certifications:")
        for cert in profile.certifications:
            lines.append(f"- {cert.name} ({cert.issuer}, {cert.date})")

    return "\n".join(lines) if lines else "No profile details provided yet."


def _wrap_llm_error(exc: Exception, action: str) -> RuntimeError:
    """Convert raw provider errors into clear, actionable messages."""
    msg = str(exc)
    low = msg.lower()
    if "api_key" in low or "api key" in low or "unauthenticated" in low or "permission" in low:
        return RuntimeError(
            f"Authentication failed while {action}. Please check that GEMINI_API_KEY is valid."
        )
    if "quota" in low or "rate" in low or "429" in low or "resourceexhausted" in low:
        return RuntimeError(
            f"Gemini API rate limit or quota exceeded while {action}. Please wait briefly and retry."
        )
    if "not found" in low and "model" in low:
        return RuntimeError(
            f"The selected Gemini model is unavailable while {action}. Try switching to gemini-2.5-flash."
        )
    return RuntimeError(f"Error while {action}: {msg}")


# ---------------------------------------------------------------------------
# Feature 1: Resume Extraction Chain
# ---------------------------------------------------------------------------


def parse_resume_chunks(
    chunks: list[Document],
    model_name: Optional[str] = None,
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> ResumeProfile:
    """Run structured resume extraction on each LangChain chunk and merge cleanly."""
    if not chunks:
        raise ValueError("No document chunks provided for resume parsing.")

    try:
        llm = get_llm(model_name=model_name, temperature=0.1)
        chain = RESUME_EXTRACTION_PROMPT | llm.with_structured_output(ResumeProfile)

        extracted: list[ResumeProfile] = []
        total = len(chunks)
        if total == 1:
            if progress_callback:
                progress_callback(1, 1)
            result = chain.invoke(
                {
                    "chunk_index": 1,
                    "total_chunks": 1,
                    "resume_text": chunks[0].page_content,
                }
            )
            extracted.append(result if isinstance(result, ResumeProfile) else ResumeProfile.model_validate(result))
        else:
            # Process lengthy multi-chunk resumes concurrently for faster turnaround
            def _extract_one(idx_chunk: tuple[int, Document]) -> tuple[int, ResumeProfile]:
                i, ch = idx_chunk
                res = chain.invoke(
                    {
                        "chunk_index": i,
                        "total_chunks": total,
                        "resume_text": ch.page_content,
                    }
                )
                prof = res if isinstance(res, ResumeProfile) else ResumeProfile.model_validate(res)
                return i, prof

            results_by_idx: dict[int, ResumeProfile] = {}
            completed = 0
            with ThreadPoolExecutor(max_workers=min(4, total)) as pool:
                futures = [pool.submit(_extract_one, (i, ch)) for i, ch in enumerate(chunks, start=1)]
                for fut in as_completed(futures):
                    idx, prof = fut.result()
                    results_by_idx[idx] = prof
                    completed += 1
                    if progress_callback:
                        progress_callback(completed, total)

            extracted = [results_by_idx[i] for i in range(1, total + 1)]

        return merge_resume_profiles(extracted)
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "parsing resume") from exc


# ---------------------------------------------------------------------------
# Feature 2: Career Role Rationales Chain
# ---------------------------------------------------------------------------


def generate_role_rationales(
    profile: ResumeProfile,
    matches: list[RoleMatchResult],
    model_name: Optional[str] = None,
) -> dict[str, RoleRationaleOutput]:
    """Generate grounded qualitative explanations for deterministic role matches."""
    if not matches:
        return {}

    match_facts_lines = []
    for m in matches:
        match_facts_lines.append(
            f"- role_id: {m.role_id} | Title: {m.role_title} | Fit Index: {m.fit_score}/100 ({m.readiness_label})\n"
            f"  Matched Core: {', '.join(m.matched_core_skills) or 'None'}\n"
            f"  Missing Core: {', '.join(m.missing_core_skills) or 'None'}\n"
            f"  Matched Secondary: {', '.join(m.matched_secondary_skills) or 'None'}\n"
            f"  Relevant Projects: {', '.join(m.relevant_projects) or 'None'}"
        )

    try:
        llm = get_llm(model_name=model_name, temperature=0.25)
        chain = ROLE_RATIONALE_PROMPT | llm.with_structured_output(BatchRoleRationaleOutput)
        output = chain.invoke(
            {
                "profile_summary": summarize_profile_for_prompt(profile),
                "match_facts": "\n".join(match_facts_lines),
            }
        )
        parsed = (
            output
            if isinstance(output, BatchRoleRationaleOutput)
            else BatchRoleRationaleOutput.model_validate(output)
        )
        return {item.role_id: item for item in parsed.rationales}
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "generating role recommendations") from exc


# ---------------------------------------------------------------------------
# Feature 3: Personalised Learning Roadmap Chain
# ---------------------------------------------------------------------------


def generate_learning_roadmap(
    profile: ResumeProfile,
    role_def: dict,
    match: RoleMatchResult,
    study_pace: str = "Moderate (8-10 hours/week)",
    model_name: Optional[str] = None,
) -> LearningRoadmap:
    """Generate a tailored, gap-focused learning roadmap for a selected target role."""
    matched_all = list(dict.fromkeys(match.matched_core_skills + match.matched_secondary_skills + match.matched_bonus_skills))

    try:
        llm = get_llm(model_name=model_name, temperature=0.3)
        chain = ROADMAP_PROMPT | llm.with_structured_output(LearningRoadmap)
        output = chain.invoke(
            {
                "role_title": role_def["title"],
                "role_summary": role_def.get("summary", ""),
                "expectations": role_def.get("entry_level_expectations", ""),
                "matched_skills": ", ".join(matched_all) or "None yet",
                "inferred_skills": ", ".join(match.inferred_matches) or "None",
                "missing_core": ", ".join(match.missing_core_skills) or "None",
                "missing_secondary": ", ".join(match.missing_secondary_skills) or "None",
                "study_pace": study_pace,
                "profile_summary": summarize_profile_for_prompt(profile),
            }
        )
        roadmap = (
            output if isinstance(output, LearningRoadmap) else LearningRoadmap.model_validate(output)
        )
        roadmap.target_role = role_def["title"]
        # Ensure deterministic total weeks matches sum of phases
        if roadmap.phases:
            roadmap.total_estimated_weeks = sum(p.estimated_weeks for p in roadmap.phases)
        return roadmap
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "generating learning roadmap") from exc


# ---------------------------------------------------------------------------
# Feature 4: Job Description Analyser Chains
# ---------------------------------------------------------------------------


def analyze_job_description(
    profile: ResumeProfile,
    jd_text: str,
    include_rewrites: bool = True,
    model_name: Optional[str] = None,
) -> JDAnalysisReport:
    """Extract JD requirements, score deterministically in Python, and generate truthful insights."""
    if not jd_text or len(jd_text.strip()) < 30:
        raise ValueError("Please provide a more detailed job description (at least 30 characters).")

    try:
        llm = get_llm(model_name=model_name, temperature=0.15)

        extract_chain = JD_EXTRACTION_PROMPT | llm.with_structured_output(ExtractedJDRequirements)
        raw_req = extract_chain.invoke({"jd_text": jd_text})
        jd_req = (
            raw_req
            if isinstance(raw_req, ExtractedJDRequirements)
            else ExtractedJDRequirements.model_validate(raw_req)
        )

        # Deterministic Python matching & scoring
        det_match = compute_jd_match(profile, jd_req)

        jd_summary = (
            f"Title: {jd_req.job_title}\n"
            f"Company: {jd_req.company or 'Not specified'}\n"
            f"Required Skills: {', '.join(jd_req.required_skills) or 'None listed'}\n"
            f"Preferred Skills: {', '.join(jd_req.preferred_skills) or 'None listed'}\n"
            f"Responsibilities: {'; '.join(jd_req.key_responsibilities[:6])}\n"
            f"Education: {', '.join(jd_req.education_requirements)}"
        )
        match_summary = (
            f"Deterministic Compatibility Index: {det_match['compatibility_score']}/100\n"
            f"Matched Required: {', '.join(det_match['matched_required']) or 'None'}\n"
            f"Missing Required: {', '.join(det_match['missing_required']) or 'None'}\n"
            f"Matched Preferred: {', '.join(det_match['matched_preferred']) or 'None'}\n"
            f"Missing Preferred: {', '.join(det_match['missing_preferred']) or 'None'}"
        )

        insights_chain = JD_INSIGHTS_PROMPT | llm.with_structured_output(JDInsightsOutput)
        raw_insights = insights_chain.invoke(
            {
                "job_title": jd_req.job_title,
                "jd_summary": jd_summary,
                "match_summary": match_summary,
                "profile_summary": summarize_profile_for_prompt(profile),
                "include_rewrites": "Yes — provide an improved summary and up to 3 bullet rewrites."
                if include_rewrites
                else "No — omit improved_summary and rewritten_bullets.",
            }
        )
        insights = (
            raw_insights
            if isinstance(raw_insights, JDInsightsOutput)
            else JDInsightsOutput.model_validate(raw_insights)
        )

        return JDAnalysisReport(
            job_title=jd_req.job_title,
            company=jd_req.company,
            compatibility_score=det_match["compatibility_score"],
            matched_required=det_match["matched_required"],
            missing_required=det_match["missing_required"],
            matched_preferred=det_match["matched_preferred"],
            missing_preferred=det_match["missing_preferred"],
            partially_matched=insights.partially_matched_requirements,
            relevant_evidence=insights.relevant_evidence,
            alignment_suggestions=insights.alignment_suggestions,
            improved_summary=insights.improved_summary if include_rewrites else "",
            rewritten_bullets=insights.rewritten_bullets if include_rewrites else [],
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "analyzing job description") from exc


# ---------------------------------------------------------------------------
# Feature 5: AI Mock Interview Coach Chains
# ---------------------------------------------------------------------------


def generate_interview_questions(
    profile: ResumeProfile,
    role_title: str,
    category: str,
    difficulty: str,
    num_questions: int,
    model_name: Optional[str] = None,
) -> InterviewQuestionPlan:
    """Create a tailored mock interview question plan grounded in the candidate profile."""
    try:
        llm = get_llm(model_name=model_name, temperature=0.35)
        chain = INTERVIEW_QUESTION_PLAN_PROMPT | llm.with_structured_output(InterviewQuestionPlan)
        raw_plan = chain.invoke(
            {
                "role_title": role_title,
                "category": category,
                "difficulty": difficulty,
                "num_questions": num_questions,
                "profile_summary": summarize_profile_for_prompt(profile),
            }
        )
        plan = (
            raw_plan
            if isinstance(raw_plan, InterviewQuestionPlan)
            else InterviewQuestionPlan.model_validate(raw_plan)
        )
        # Re-number cleanly and cap to requested count
        plan.questions = plan.questions[:num_questions]
        for idx, q in enumerate(plan.questions, start=1):
            q.question_number = idx
        return plan
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "generating interview questions") from exc


def evaluate_interview_answer(
    role_title: str,
    category: str,
    difficulty: str,
    question_number: int,
    question: str,
    focus_topic: str,
    user_answer: str,
    chat_history: list[BaseMessage],
    model_name: Optional[str] = None,
) -> AnswerEvaluation:
    """Evaluate a single interview answer with conversation context via MessagesPlaceholder."""
    try:
        llm = get_llm(model_name=model_name, temperature=0.2)
        chain = INTERVIEW_EVAL_PROMPT | llm.with_structured_output(AnswerEvaluation)
        # Keep recent context (last 2 turns = 6 messages) for fast, consistent evaluation
        recent_history = chat_history[-6:] if len(chat_history) > 6 else chat_history
        raw_eval = chain.invoke(
            {
                "chat_history": recent_history,
                "role_title": role_title,
                "difficulty": difficulty,
                "category": category,
                "question_number": question_number,
                "question": question,
                "focus_topic": focus_topic,
                "user_answer": user_answer,
            }
        )
        evaluation = (
            raw_eval if isinstance(raw_eval, AnswerEvaluation) else AnswerEvaluation.model_validate(raw_eval)
        )
        # Deterministic score calculation (0–10 scale) from the 4 criteria (1–5 each)
        avg_five = (
            evaluation.technical_correctness
            + evaluation.conceptual_understanding
            + evaluation.completeness
            + evaluation.clarity
        ) / 4.0
        evaluation.overall_score = round(avg_five * 2.0, 1)
        return evaluation
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "evaluating interview answer") from exc


def generate_interview_report(
    role_title: str,
    category: str,
    difficulty: str,
    turns: list[InterviewTurnRecord],
    model_name: Optional[str] = None,
) -> InterviewFinalReport:
    """Summarize the completed mock interview session into a structured report."""
    if not turns:
        raise ValueError("Cannot generate an interview report with zero answered questions.")

    avg_score = round(sum(t.evaluation.overall_score for t in turns) / len(turns), 1)
    if avg_score >= 8.0:
        band = "Strong Performance"
    elif avg_score >= 6.5:
        band = "Solid Foundation"
    elif avg_score >= 4.5:
        band = "Developing"
    else:
        band = "Needs Focused Practice"

    transcript_lines = []
    for t in turns:
        ev = t.evaluation
        transcript_lines.append(
            f"Q{t.question_number} ({t.focus_topic}): {t.question}\n"
            f"Answer: {t.user_answer}\n"
            f"Scores — Tech: {ev.technical_correctness}/5, Concept: {ev.conceptual_understanding}/5, "
            f"Complete: {ev.completeness}/5, Clarity: {ev.clarity}/5 | Overall: {ev.overall_score}/10\n"
            f"Missing: {', '.join(ev.missing_concepts) or 'None'}\n"
            f"Feedback: {ev.constructive_feedback}"
        )

    try:
        llm = get_llm(model_name=model_name, temperature=0.25)
        chain = INTERVIEW_REPORT_PROMPT | llm.with_structured_output(InterviewFinalReport)
        raw_report = chain.invoke(
            {
                "role_title": role_title,
                "category": category,
                "difficulty": difficulty,
                "total_questions": len(turns),
                "average_score": avg_score,
                "transcript_summary": "\n\n".join(transcript_lines),
            }
        )
        report = (
            raw_report
            if isinstance(raw_report, InterviewFinalReport)
            else InterviewFinalReport.model_validate(raw_report)
        )
        # Preserve deterministic metrics
        report.target_role = role_title
        report.category = category
        report.difficulty = difficulty
        report.total_questions = len(turns)
        report.average_score = avg_score
        report.performance_band = band
        report.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        return report
    except RuntimeError:
        raise
    except Exception as exc:
        raise _wrap_llm_error(exc, "generating interview report") from exc
