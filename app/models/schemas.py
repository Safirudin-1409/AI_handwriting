"""
Pydantic models / schemas for the grading system.
"""

from __future__ import annotations
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


# ─── Enums ──────────────────────────────────────────────────────────────────

class AnswerType(str, Enum):
    MCQ = "mcq"
    SHORT = "short"
    ESSAY = "essay"


# ─── Answer Key Models ─────────────────────────────────────────────────────

class QuestionItem(BaseModel):
    """A single question in the answer key."""
    question_number: int = Field(..., ge=1, description="Question number")
    question_text: str = Field("", description="Optional question text for context")
    expected_answer: str = Field(..., min_length=1, description="Expected answer")
    marks: float = Field(..., gt=0, description="Maximum marks for this question")
    answer_type: AnswerType = Field(AnswerType.SHORT, description="Type of answer")
    keywords: list[str] = Field(default_factory=list, description="Keywords for partial matching (optional)")


class AnswerKey(BaseModel):
    """Complete answer key for a subject/exam."""
    id: str = Field("", description="Unique identifier (auto-generated)")
    title: str = Field(..., min_length=1, description="Title of the exam/test")
    subject: str = Field("", description="Subject name")
    total_marks: float = Field(0, description="Auto-calculated total marks")
    questions: list[QuestionItem] = Field(..., min_length=1, description="List of questions")

    def model_post_init(self, __context):
        if self.total_marks == 0:
            self.total_marks = sum(q.marks for q in self.questions)


# ─── OCR Result Models ─────────────────────────────────────────────────────

class ExtractedText(BaseModel):
    """Text extracted from the answer sheet via OCR."""
    raw_text: str = Field(..., description="Full raw OCR text")
    parsed_answers: dict[int, str] = Field(
        default_factory=dict,
        description="Parsed answers keyed by question number"
    )
    confidence: float = Field(0.0, description="Average OCR confidence")


# ─── Grading Result Models ─────────────────────────────────────────────────

class QuestionResult(BaseModel):
    """Grading result for a single question."""
    question_number: int
    question_text: str = ""
    expected_answer: str
    student_answer: str = Field("", description="Answer extracted from the sheet")
    marks_obtained: float = 0.0
    max_marks: float
    match_score: float = Field(0.0, description="Similarity score (0–100)")
    feedback: str = ""
    answer_type: AnswerType = AnswerType.SHORT


class GradingReport(BaseModel):
    """Complete grading report for a submission."""
    answer_key_id: str
    answer_key_title: str = ""
    image_filename: str = ""
    total_marks_obtained: float = 0.0
    total_max_marks: float = 0.0
    percentage: float = 0.0
    grade: str = ""
    results: list[QuestionResult] = Field(default_factory=list)
    raw_ocr_text: str = ""
    summary_feedback: str = ""

    def calculate_totals(self):
        self.total_marks_obtained = round(sum(r.marks_obtained for r in self.results), 2)
        self.total_max_marks = round(sum(r.max_marks for r in self.results), 2)
        if self.total_max_marks > 0:
            self.percentage = round(
                (self.total_marks_obtained / self.total_max_marks) * 100, 2
            )
        self.grade = self._compute_grade(self.percentage)

    @staticmethod
    def _compute_grade(pct: float) -> str:
        if pct >= 90:
            return "A+"
        elif pct >= 80:
            return "A"
        elif pct >= 70:
            return "B+"
        elif pct >= 60:
            return "B"
        elif pct >= 50:
            return "C"
        elif pct >= 40:
            return "D"
        else:
            return "F"
