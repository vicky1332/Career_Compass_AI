"""Pydantic v2 schemas for structured LLM outputs and application state."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Resume Parsing Schemas
# ---------------------------------------------------------------------------


class PersonalInfo(BaseModel):
    full_name: str = Field(default="", description="Candidate full name if explicitly stated.")
    email: str = Field(default="", description="Email address if explicitly stated.")
    phone: str = Field(default="", description="Phone number if explicitly stated.")
    location: str = Field(default="", description="City, state, or country if explicitly stated.")
    linkedin: str = Field(default="", description="LinkedIn URL or handle if explicitly stated.")
    github: str = Field(default="", description="GitHub URL or handle if explicitly stated.")
    portfolio: str = Field(default="", description="Portfolio or personal website URL if stated.")
    summary: str = Field(default="", description="Professional summary or objective from the resume.")


class EducationItem(BaseModel):
    degree: str = Field(default="", description="Degree or qualification name.")
    institution: str = Field(default="", description="University, college, or school name.")
    field_of_study: str = Field(default="", description="Major or specialization.")
    start_date: str = Field(default="", description="Start year or date if stated.")
    end_date: str = Field(default="", description="Graduation year, end date, or 'Present'.")
    grade: str = Field(default="", description="GPA, CGPA, or percentage if explicitly stated.")


class SkillItem(BaseModel):
    name: str = Field(..., description="Canonical name of the skill or technology.")
    category: Literal[
        "Programming",
        "Databases",
        "Data Analysis",
        "Machine Learning",
        "Deep Learning",
        "NLP",
        "Generative AI",
        "Cloud & MLOps",
        "Development Tools",
        "Soft Skills",
    ] = Field(default="Development Tools", description="Standardized skill category.")
    source: Literal["explicit", "inferred"] = Field(
        default="explicit",
        description="'explicit' if directly named in the resume, 'inferred' if strongly implied by project/work descriptions.",
    )
    evidence: str = Field(
        default="",
        description="Short phrase quoting or summarizing where the skill appears in the resume.",
    )


class ExperienceItem(BaseModel):
    role: str = Field(default="", description="Job title or internship role.")
    company: str = Field(default="", description="Company or organization name.")
    duration: str = Field(default="", description="Date range as stated in the resume.")
    location: str = Field(default="", description="Location or Remote if stated.")
    highlights: list[str] = Field(
        default_factory=list,
        description="Concise bullet points describing factual responsibilities and achievements.",
    )
    technologies: list[str] = Field(
        default_factory=list,
        description="Technologies or tools explicitly used in this role.",
    )


class ProjectItem(BaseModel):
    title: str = Field(default="", description="Project title.")
    description: str = Field(default="", description="Factual description of what the project does.")
    technologies: list[str] = Field(
        default_factory=list,
        description="Technologies, libraries, or tools explicitly mentioned for this project.",
    )
    outcomes: list[str] = Field(
        default_factory=list,
        description="Measured outcomes, metrics, or key features explicitly stated.",
    )
    url: str = Field(default="", description="Repository or demo link if stated.")


class CertificationItem(BaseModel):
    name: str = Field(default="", description="Certification or course title.")
    issuer: str = Field(default="", description="Issuing organization.")
    date: str = Field(default="", description="Completion date or year if stated.")


class ResumeProfile(BaseModel):
    """Unified, deduplicated structured resume profile."""

    personal_info: PersonalInfo = Field(default_factory=PersonalInfo)
    education: list[EducationItem] = Field(default_factory=list)
    skills: list[SkillItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)

    def explicit_skill_names(self) -> list[str]:
        return [s.name for s in self.skills if s.source == "explicit"]

    def inferred_skill_names(self) -> list[str]:
        return [s.name for s in self.skills if s.source == "inferred"]

    def all_skill_names(self) -> list[str]:
        return [s.name for s in self.skills]

    def skills_by_category(self) -> dict[str, list[SkillItem]]:
        grouped: dict[str, list[SkillItem]] = {}
        for skill in self.skills:
            grouped.setdefault(skill.category, []).append(skill)
        return grouped


# ---------------------------------------------------------------------------
# Career Role Recommendation Schemas
# ---------------------------------------------------------------------------


class RoleFitBreakdown(BaseModel):
    """Transparent deterministic breakdown for a single role."""

    core_skills_score: float = Field(default=0.0, ge=0.0)
    secondary_skills_score: float = Field(default=0.0, ge=0.0)
    bonus_skills_score: float = Field(default=0.0, ge=0.0)
    projects_score: float = Field(default=0.0, ge=0.0)
    education_experience_score: float = Field(default=0.0, ge=0.0)
    total_score: float = Field(default=0.0, ge=0.0, le=100.0)


class RoleMatchResult(BaseModel):
    """Deterministic Python evaluation of a candidate against a target role."""

    role_id: str
    role_title: str
    category: str
    summary: str
    responsibilities: list[str]
    fit_score: float = Field(..., ge=0.0, le=100.0)
    readiness_label: str
    matched_core_skills: list[str] = Field(default_factory=list)
    missing_core_skills: list[str] = Field(default_factory=list)
    matched_secondary_skills: list[str] = Field(default_factory=list)
    missing_secondary_skills: list[str] = Field(default_factory=list)
    matched_bonus_skills: list[str] = Field(default_factory=list)
    inferred_matches: list[str] = Field(default_factory=list)
    relevant_projects: list[str] = Field(default_factory=list)
    breakdown: RoleFitBreakdown
    recommendation_reasons: list[str] = Field(default_factory=list)


class RoleRationaleOutput(BaseModel):
    """LLM-generated qualitative explanation grounded in deterministic match facts."""

    role_id: str
    why_it_fits: str = Field(..., description="2-3 sentence factual explanation grounded in the candidate profile.")
    key_strengths: list[str] = Field(default_factory=list, description="Top 3 strengths evidenced in the resume.")
    priority_gaps: list[str] = Field(default_factory=list, description="Top 3 missing or weakly evidenced areas.")
    next_step_tip: str = Field(default="", description="One concrete, practical next action for this role.")


class BatchRoleRationaleOutput(BaseModel):
    rationales: list[RoleRationaleOutput] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Learning Roadmap Schemas
# ---------------------------------------------------------------------------


class LearningResource(BaseModel):
    title: str = Field(..., description="Name of the documentation, course, book, or tutorial.")
    resource_type: str = Field(default="Documentation", description="e.g., Documentation, Course, Book, Interactive Lab.")
    url_hint: str = Field(default="", description="Well-known official site or platform (do not invent deep URLs).")


class RoadmapPhase(BaseModel):
    phase_number: int = Field(..., ge=1)
    title: str = Field(..., description="Short phase title.")
    estimated_weeks: int = Field(..., ge=1)
    focus_skills: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list, description="Ordered learning topics to study.")
    practical_exercises: list[str] = Field(default_factory=list)
    project_suggestion: str = Field(default="", description="Concrete hands-on mini-project tying this phase together.")
    milestone: str = Field(default="", description="Clear, verifiable completion milestone.")
    resources: list[LearningResource] = Field(default_factory=list)


class LearningRoadmap(BaseModel):
    target_role: str
    overview: str = Field(..., description="Personalized summary explaining the roadmap sequence.")
    total_estimated_weeks: int = Field(..., ge=1)
    skills_already_covered: list[str] = Field(default_factory=list)
    skills_to_improve: list[str] = Field(default_factory=list)
    phases: list[RoadmapPhase] = Field(default_factory=list)
    capstone_project: str = Field(default="", description="End-to-end portfolio capstone idea tailored to the role.")
    revision_notes: list[str] = Field(
        default_factory=list,
        description="Optional light revision suggestions for skills already present but weakly evidenced.",
    )


# ---------------------------------------------------------------------------
# Job Description Analyser Schemas
# ---------------------------------------------------------------------------


class ExtractedJDRequirements(BaseModel):
    job_title: str = Field(default="Target Role")
    company: str = Field(default="")
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    key_responsibilities: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    experience_level: str = Field(default="")


class RewrittenBullet(BaseModel):
    original_context: str = Field(..., description="Project or role name this rewrite applies to.")
    original_text: str = Field(..., description="Original bullet or description from the resume.")
    improved_text: str = Field(
        ...,
        description="Truthful, clearer, keyword-aligned rewrite using ONLY facts from the original resume.",
    )
    why_better: str = Field(default="", description="Brief explanation of the improvement.")


class JDInsightsOutput(BaseModel):
    partially_matched_requirements: list[str] = Field(default_factory=list)
    relevant_evidence: list[str] = Field(
        default_factory=list,
        description="Specific projects, coursework, or experience bullets supporting the JD.",
    )
    alignment_suggestions: list[str] = Field(
        default_factory=list,
        description="Actionable resume edits and learning steps to improve alignment truthfully.",
    )
    improved_summary: str = Field(
        default="",
        description="Optional truthful professional summary tailored to this JD using only resume facts.",
    )
    rewritten_bullets: list[RewrittenBullet] = Field(default_factory=list)


class JDAnalysisReport(BaseModel):
    """Combined deterministic + LLM job description comparison result."""

    job_title: str
    company: str = ""
    compatibility_score: float = Field(..., ge=0.0, le=100.0)
    matched_required: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    matched_preferred: list[str] = Field(default_factory=list)
    missing_preferred: list[str] = Field(default_factory=list)
    partially_matched: list[str] = Field(default_factory=list)
    relevant_evidence: list[str] = Field(default_factory=list)
    alignment_suggestions: list[str] = Field(default_factory=list)
    improved_summary: str = ""
    rewritten_bullets: list[RewrittenBullet] = Field(default_factory=list)
    timestamp: str = ""


# ---------------------------------------------------------------------------
# Mock Interview Coach Schemas
# ---------------------------------------------------------------------------


class InterviewQuestion(BaseModel):
    question_number: int = Field(..., ge=1)
    question: str = Field(..., description="Clear, role-relevant interview question.")
    focus_topic: str = Field(..., description="Primary skill or project topic tested.")
    question_type: Literal["Technical", "Conceptual", "Project Deep-Dive", "Scenario", "Behavioral"] = "Technical"
    rationale: str = Field(default="", description="Why this question is relevant to the candidate or role.")


class InterviewQuestionPlan(BaseModel):
    questions: list[InterviewQuestion] = Field(default_factory=list)


class AnswerEvaluation(BaseModel):
    technical_correctness: int = Field(..., ge=1, le=5)
    conceptual_understanding: int = Field(..., ge=1, le=5)
    completeness: int = Field(..., ge=1, le=5)
    clarity: int = Field(..., ge=1, le=5)
    overall_score: float = Field(default=0.0, ge=0.0, le=10.0)
    constructive_feedback: str = Field(..., description="Balanced, actionable feedback on the candidate's answer.")
    missing_concepts: list[str] = Field(default_factory=list)
    stronger_answer: str = Field(..., description="A well-structured example of a stronger answer.")
    follow_up_question: Optional[str] = Field(
        default=None,
        description="Optional short follow-up question if a concept needs probing.",
    )


class InterviewTurnRecord(BaseModel):
    question_number: int
    question: str
    focus_topic: str
    user_answer: str
    evaluation: AnswerEvaluation


class InterviewFinalReport(BaseModel):
    target_role: str
    category: str
    difficulty: str
    total_questions: int
    average_score: float = Field(..., ge=0.0, le=10.0)
    performance_band: str
    executive_summary: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    topics_to_revise: list[str] = Field(default_factory=list)
    recommended_next_steps: list[str] = Field(default_factory=list)
    timestamp: str = ""
