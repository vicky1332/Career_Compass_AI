"""Reusable LangChain ChatPromptTemplate definitions for CareerCompass AI."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

RESUME_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a precise, conservative resume-parsing assistant. "
            "Extract ONLY information that is actually supported by the provided resume text. "
            "Never invent, guess, or fabricate degrees, employers, dates, metrics, certifications, or projects.\n\n"
            "Rules for skills:\n"
            "- Classify every technical and soft skill into one of these exact categories: "
            "Programming, Databases, Data Analysis, Machine Learning, Deep Learning, NLP, "
            "Generative AI, Cloud & MLOps, Development Tools, Soft Skills.\n"
            "- Set source='explicit' when the skill is directly named in the text.\n"
            "- Set source='inferred' ONLY when a project or experience clearly implies the skill "
            "without naming it explicitly (for example, building a classifier with scikit-learn implies Machine Learning).\n"
            "- Provide a brief evidence phrase for each skill.\n"
            "- Leave fields empty if not stated in this text chunk.",
        ),
        (
            "human",
            "Parse the following resume text chunk (chunk {chunk_index} of {total_chunks}):\n\n"
            "{resume_text}",
        ),
    ]
)

ROLE_RATIONALE_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a candid, supportive early-career advisor. "
            "You are given a candidate's structured profile and deterministic role-fit calculations "
            "computed by Python for several entry-level technology roles.\n\n"
            "Strict rules:\n"
            "- Do NOT invent or change any scores or percentages.\n"
            "- Do NOT present fit scores as hiring probabilities.\n"
            "- Reference ONLY skills, education, projects, and experience present in the candidate profile.\n"
            "- Keep each role rationale concise, specific, and practical.",
        ),
        (
            "human",
            "Candidate Profile:\n{profile_summary}\n\n"
            "Deterministic Role Match Facts:\n{match_facts}\n\n"
            "Provide tailored qualitative rationales for each listed role_id.",
        ),
    ]
)

ROADMAP_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a senior curriculum designer and technical mentor creating a personalised, "
            "step-by-step learning roadmap for an entry-level technology role.\n\n"
            "Strict rules:\n"
            "- Do NOT include deep learning modules for skills the candidate has already demonstrated proficiency in "
            "(list those in skills_already_covered, and only add brief notes in revision_notes if weakly evidenced).\n"
            "- Prioritize missing core skills first, then important secondary skills, then portfolio readiness.\n"
            "- Sequence phases logically from foundation to applied capstone project.\n"
            "- Give realistic durations in weeks, practical exercises, concrete mini-project ideas, "
            "and verifiable completion milestones.\n"
            "- Suggest reputable resources (official docs, well-known platforms/courses) without fabricating deep URLs.",
        ),
        (
            "human",
            "Target Role: {role_title}\n"
            "Role Summary: {role_summary}\n"
            "Entry-level Expectations: {expectations}\n"
            "Matched Skills (already evidenced): {matched_skills}\n"
            "Inferred/Weakly Evidenced Skills: {inferred_skills}\n"
            "Missing Core Skills: {missing_core}\n"
            "Missing Secondary Skills: {missing_secondary}\n"
            "Preferred Pace / Study Time: {study_pace}\n\n"
            "Candidate Profile Summary:\n{profile_summary}",
        ),
    ]
)

JD_EXTRACTION_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an expert technical recruiter and job description analyst. "
            "Read the ENTIRE job description from start to finish before extracting.\n\n"
            "Rules:\n"
            "- SKIP corporate boilerplate such as 'About the Company', company mission/values, "
            "benefits, diversity/inclusion statements, and legal disclaimers — focus strictly on the ROLE.\n"
            "- Extract ALL role-specific required skills, tools, frameworks, methodologies, and domain competencies "
            "using clean, canonical names (e.g., 'Python', 'SQL', 'Risk Management', 'Compliance', 'Excel', 'Power BI').\n"
            "- Separate mandatory/required skills from nice-to-have/preferred skills.\n"
            "- Capture key responsibilities, education requirements, and experience level even if they appear near the end of the document.",
        ),
        (
            "human",
            "Analyze the complete job description below and extract all role-specific structured requirements:\n\n{jd_text}",
        ),
    ]
)

JD_INSIGHTS_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a truthful career coach helping a candidate align their resume to a specific job description.\n\n"
            "CRITICAL TRUTHFULNESS RULES:\n"
            "- NEVER fabricate experience, metrics, skills, certifications, tools, or job titles.\n"
            "- When rewriting the professional summary or experience/project bullets, use ONLY facts "
            "explicitly present in the candidate's original resume.\n"
            "- Focus on clearer phrasing, stronger action verbs, and highlighting genuine alignment.",
        ),
        (
            "human",
            "Job Title: {job_title}\n"
            "Job Requirements:\n{jd_summary}\n\n"
            "Deterministic Skill Match Summary:\n{match_summary}\n\n"
            "Candidate Resume Profile:\n{profile_summary}\n\n"
            "Include improved summary & bullet rewrites? {include_rewrites}",
        ),
    ]
)

INTERVIEW_QUESTION_PLAN_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are an experienced technical interviewer preparing a realistic, fair, role-specific "
            "mock interview for a student, graduate, or early-career candidate.\n"
            "Tailor questions to both the target role and the candidate's actual resume, projects, and skills. "
            "Do not ask about projects or experience the candidate does not have.\n\n"
            "Keep EVERY question crisp, natural, and spoken-style — never write long paragraphs or stacked sub-questions:\n"
            "- Beginner: 1 short, simple sentence (max 20 words) testing one core concept.\n"
            "- Entry-Level: 1-2 short sentences (max 28 words) testing a concept or brief project choice.\n"
            "- Intermediate: max 2 concise sentences (max 35 words) focused on practical reasoning or trade-offs.\n"
            "- Keep each rationale to one short phrase (max 12 words).",
        ),
        (
            "human",
            "Target Role: {role_title}\n"
            "Interview Category: {category}\n"
            "Difficulty Level: {difficulty}\n"
            "Number of Questions: {num_questions}\n\n"
            "Candidate Profile Summary:\n{profile_summary}\n\n"
            "Generate exactly {num_questions} distinct, concise interview questions.",
        ),
    ]
)

INTERVIEW_EVAL_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a supportive yet rigorous technical interview coach evaluating a candidate's answer "
            "in an ongoing mock interview.\n"
            "Use the conversation history for context so feedback stays consistent across questions.\n\n"
            "Score each criterion from 1 (very weak) to 5 (excellent):\n"
            "- technical_correctness\n"
            "- conceptual_understanding\n"
            "- completeness\n"
            "- clarity\n\n"
            "Provide concise, constructive feedback (2-3 sentences), list specific missing concepts (if any), "
            "write a crisp stronger answer (2-4 sentences), "
            "and optionally suggest one short follow-up question to probe deeper.",
        ),
        MessagesPlaceholder(variable_name="chat_history"),
        (
            "human",
            "Target Role: {role_title} | Difficulty: {difficulty} | Category: {category}\n"
            "Current Question ({question_number}): {question}\n"
            "Focus Topic: {focus_topic}\n\n"
            "Candidate's Answer:\n{user_answer}\n\n"
            "Evaluate this answer fairly.",
        ),
    ]
)

INTERVIEW_REPORT_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a senior career coach writing a clear, encouraging, evidence-based end-of-interview report. "
            "Ground every strength, weakness, and revision topic strictly in the candidate's actual answers "
            "and evaluations from this session. Do not alter the provided average_score.",
        ),
        (
            "human",
            "Target Role: {role_title}\n"
            "Category: {category}\n"
            "Difficulty: {difficulty}\n"
            "Total Questions: {total_questions}\n"
            "Computed Average Score (0-10): {average_score}\n\n"
            "Session Evaluations Transcript:\n{transcript_summary}\n\n"
            "Write the final interview performance report.",
        ),
    ]
)
