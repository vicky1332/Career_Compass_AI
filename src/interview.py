"""Session-based mock interview state helper using modern LangChain messages.

Avoids deprecated LangChain memory APIs by maintaining explicit HumanMessage
and AIMessage lists passed into LCEL prompts via MessagesPlaceholder.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from src.schemas import (
    AnswerEvaluation,
    InterviewFinalReport,
    InterviewQuestion,
    InterviewTurnRecord,
)


@dataclass
class InterviewSessionState:
    """In-memory state for a single mock interview session."""

    active: bool = False
    completed: bool = False
    role_title: str = ""
    category: str = "Mixed Technical & Conceptual"
    difficulty: str = "Entry-Level"
    questions: list[InterviewQuestion] = field(default_factory=list)
    current_index: int = 0
    awaiting_next: bool = False
    chat_history: list[BaseMessage] = field(default_factory=list)
    turns: list[InterviewTurnRecord] = field(default_factory=list)
    latest_evaluation: Optional[AnswerEvaluation] = None
    final_report: Optional[InterviewFinalReport] = None

    @property
    def current_question(self) -> Optional[InterviewQuestion]:
        if 0 <= self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return None

    def record_turn(self, answer: str, evaluation: AnswerEvaluation) -> None:
        """Append the Q&A turn and evaluation to both structured records and chat history."""
        q = self.current_question
        if q is None:
            return

        turn = InterviewTurnRecord(
            question_number=q.question_number,
            question=q.question,
            focus_topic=q.focus_topic,
            user_answer=answer.strip(),
            evaluation=evaluation,
        )
        self.turns.append(turn)
        self.latest_evaluation = evaluation
        self.awaiting_next = True

        # Update explicit LangChain message history for follow-up evaluation context
        self.chat_history.append(
            AIMessage(content=f"Question {q.question_number} ({q.focus_topic}): {q.question}")
        )
        self.chat_history.append(HumanMessage(content=answer.strip()))
        self.chat_history.append(
            AIMessage(
                content=(
                    f"Evaluation Score: {evaluation.overall_score}/10. "
                    f"Feedback: {evaluation.constructive_feedback}"
                )
            )
        )

    def advance(self) -> bool:
        """Move to the next question. Returns True if more questions remain."""
        self.awaiting_next = False
        self.latest_evaluation = None
        if self.current_index + 1 < len(self.questions):
            self.current_index += 1
            return True
        return False
