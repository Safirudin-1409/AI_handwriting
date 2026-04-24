"""
Grading engine — evaluates student answers against the answer key.

Supports:
- MCQ / Exact match grading
- Short answer grading via fuzzy string matching
- Essay grading via Gemini API (optional) or keyword matching fallback
"""

from fuzzywuzzy import fuzz

from app.config import (
    FUZZY_MATCH_THRESHOLD,
    PARTIAL_CREDIT_THRESHOLD,
    GEMINI_API_KEY,
    GEMINI_MODEL,
)
from app.models.schemas import (
    AnswerKey,
    AnswerType,
    ExtractedText,
    GradingReport,
    QuestionResult,
)


# ─── Public API ─────────────────────────────────────────────────────────────

def grade_answers(
    extracted: ExtractedText,
    answer_key: AnswerKey,
) -> GradingReport:
    """
    Grade extracted student answers against the answer key.

    Returns a GradingReport with per-question results and totals.
    """
    results: list[QuestionResult] = []

    for question in answer_key.questions:
        student_answer = extracted.parsed_answers.get(question.question_number, "")

        if question.answer_type == AnswerType.MCQ:
            result = _grade_mcq(question.question_number, student_answer, question)
        elif question.answer_type == AnswerType.SHORT:
            result = _grade_short_answer(question.question_number, student_answer, question)
        elif question.answer_type == AnswerType.ESSAY:
            result = _grade_essay(question.question_number, student_answer, question)
        else:
            result = _grade_short_answer(question.question_number, student_answer, question)

        results.append(result)

    report = GradingReport(
        answer_key_id=answer_key.id,
        answer_key_title=answer_key.title,
        results=results,
        raw_ocr_text=extracted.raw_text,
    )
    report.calculate_totals()
    report.summary_feedback = _generate_summary_feedback(report)
    return report


# ─── MCQ Grading ────────────────────────────────────────────────────────────

def _grade_mcq(q_num: int, student_answer: str, question) -> QuestionResult:
    """Grade an MCQ question via exact match (case-insensitive)."""
    expected = question.expected_answer.strip().lower()
    given = student_answer.strip().lower()

    # For MCQ, also handle single letter answers like "A", "B", "C", "D"
    # Extract just the letter if the student wrote something like "a)" or "(a)"
    given_clean = _extract_mcq_choice(given)
    expected_clean = _extract_mcq_choice(expected)

    is_correct = given_clean == expected_clean
    match_score = 100.0 if is_correct else 0.0
    marks = question.marks if is_correct else 0.0

    feedback = "✅ Correct!" if is_correct else f"❌ Incorrect. Expected: {question.expected_answer}"
    if not student_answer.strip():
        feedback = "⚠️ No answer detected."

    return QuestionResult(
        question_number=q_num,
        question_text=question.question_text,
        expected_answer=question.expected_answer,
        student_answer=student_answer,
        marks_obtained=marks,
        max_marks=question.marks,
        match_score=match_score,
        feedback=feedback,
        answer_type=AnswerType.MCQ,
    )


def _extract_mcq_choice(text: str) -> str:
    """Extract the MCQ choice letter from text like 'a)', '(b)', 'c.', or just 'a'."""
    import re
    text = text.strip().lower()
    match = re.match(r"[(\s]*([a-d])[)\.\s]?", text)
    return match.group(1) if match else text


# ─── Short Answer Grading ──────────────────────────────────────────────────

def _grade_short_answer(q_num: int, student_answer: str, question) -> QuestionResult:
    """Grade a short answer using fuzzy string matching."""
    if not student_answer.strip():
        return QuestionResult(
            question_number=q_num,
            question_text=question.question_text,
            expected_answer=question.expected_answer,
            student_answer="",
            marks_obtained=0.0,
            max_marks=question.marks,
            match_score=0.0,
            feedback="⚠️ No answer detected for this question.",
            answer_type=AnswerType.SHORT,
        )

    expected = question.expected_answer.strip().lower()
    given = student_answer.strip().lower()

    # Use token_sort_ratio for word-order-independent matching
    token_score = fuzz.token_sort_ratio(expected, given)
    # Also check partial ratio for substring matching
    partial_score = fuzz.partial_ratio(expected, given)
    # Use the higher score
    match_score = max(token_score, partial_score)

    # Check keywords if provided
    keyword_bonus = 0.0
    if question.keywords:
        found = sum(1 for kw in question.keywords if kw.lower() in given)
        keyword_bonus = (found / len(question.keywords)) * 20  # Up to 20 bonus

    final_score = min(match_score + keyword_bonus, 100.0)

    # Calculate marks
    if final_score >= FUZZY_MATCH_THRESHOLD:
        marks = question.marks
        feedback = "✅ Correct!"
    elif final_score >= PARTIAL_CREDIT_THRESHOLD:
        ratio = (final_score - PARTIAL_CREDIT_THRESHOLD) / (FUZZY_MATCH_THRESHOLD - PARTIAL_CREDIT_THRESHOLD)
        marks = round(question.marks * ratio, 2)
        feedback = f"🔶 Partially correct ({final_score:.0f}% match). Expected: {question.expected_answer}"
    else:
        marks = 0.0
        feedback = f"❌ Incorrect ({final_score:.0f}% match). Expected: {question.expected_answer}"

    return QuestionResult(
        question_number=q_num,
        question_text=question.question_text,
        expected_answer=question.expected_answer,
        student_answer=student_answer,
        marks_obtained=marks,
        max_marks=question.marks,
        match_score=round(final_score, 2),
        feedback=feedback,
        answer_type=AnswerType.SHORT,
    )


# ─── Essay Grading ─────────────────────────────────────────────────────────

def _grade_essay(q_num: int, student_answer: str, question) -> QuestionResult:
    """
    Grade an essay answer.
    Uses Gemini API if available, otherwise falls back to keyword matching.
    """
    if not student_answer.strip():
        return QuestionResult(
            question_number=q_num,
            question_text=question.question_text,
            expected_answer=question.expected_answer,
            student_answer="",
            marks_obtained=0.0,
            max_marks=question.marks,
            match_score=0.0,
            feedback="⚠️ No answer detected for this question.",
            answer_type=AnswerType.ESSAY,
        )

    if GEMINI_API_KEY:
        return _grade_essay_with_gemini(q_num, student_answer, question)
    else:
        return _grade_essay_with_keywords(q_num, student_answer, question)


def _grade_essay_with_keywords(q_num: int, student_answer: str, question) -> QuestionResult:
    """Fallback essay grading using keyword matching and length heuristics."""
    given = student_answer.strip().lower()
    expected = question.expected_answer.strip().lower()

    # Fuzzy match score
    fuzzy_score = fuzz.token_set_ratio(expected, given)

    # Keyword matching
    keyword_score = 0.0
    if question.keywords:
        found = sum(1 for kw in question.keywords if kw.lower() in given)
        keyword_score = (found / len(question.keywords)) * 100

    # Length factor — penalise very short answers
    expected_words = len(expected.split())
    given_words = len(given.split())
    length_ratio = min(given_words / max(expected_words, 1), 1.5)
    length_factor = min(length_ratio, 1.0)

    # Combined score
    if question.keywords:
        combined = (fuzzy_score * 0.4 + keyword_score * 0.6) * length_factor
    else:
        combined = fuzzy_score * length_factor

    combined = min(combined, 100.0)
    marks = round(question.marks * (combined / 100), 2)

    feedback_parts = [f"Match: {combined:.0f}%"]
    if question.keywords:
        found_kws = [kw for kw in question.keywords if kw.lower() in given]
        missing_kws = [kw for kw in question.keywords if kw.lower() not in given]
        if found_kws:
            feedback_parts.append(f"Keywords found: {', '.join(found_kws)}")
        if missing_kws:
            feedback_parts.append(f"Missing keywords: {', '.join(missing_kws)}")

    return QuestionResult(
        question_number=q_num,
        question_text=question.question_text,
        expected_answer=question.expected_answer,
        student_answer=student_answer,
        marks_obtained=marks,
        max_marks=question.marks,
        match_score=round(combined, 2),
        feedback=" | ".join(feedback_parts),
        answer_type=AnswerType.ESSAY,
    )


def _grade_essay_with_gemini(q_num: int, student_answer: str, question) -> QuestionResult:
    """Grade an essay using the Gemini API for semantic evaluation."""
    try:
        import google.generativeai as genai

        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(GEMINI_MODEL)

        prompt = f"""You are a teacher grading a student's answer.

Question: {question.question_text or 'N/A'}
Expected Answer / Model Answer: {question.expected_answer}
Student's Answer: {student_answer}
Maximum Marks: {question.marks}
{"Keywords to look for: " + ", ".join(question.keywords) if question.keywords else ""}

Grade the student's answer and respond in EXACTLY this format (no extra text):
MARKS: <number>
SCORE: <0-100>
FEEDBACK: <one or two sentences of constructive feedback>
"""
        response = model.generate_content(prompt)
        text = response.text.strip()

        # Parse response
        marks = 0.0
        score = 0.0
        feedback = ""

        for line in text.split("\n"):
            line = line.strip()
            if line.upper().startswith("MARKS:"):
                try:
                    marks = float(line.split(":", 1)[1].strip())
                    marks = min(marks, question.marks)  # Cap at max marks
                except ValueError:
                    pass
            elif line.upper().startswith("SCORE:"):
                try:
                    score = float(line.split(":", 1)[1].strip())
                except ValueError:
                    pass
            elif line.upper().startswith("FEEDBACK:"):
                feedback = line.split(":", 1)[1].strip()

        return QuestionResult(
            question_number=q_num,
            question_text=question.question_text,
            expected_answer=question.expected_answer,
            student_answer=student_answer,
            marks_obtained=marks,
            max_marks=question.marks,
            match_score=score,
            feedback=f"🤖 AI: {feedback}" if feedback else "🤖 AI-graded.",
            answer_type=AnswerType.ESSAY,
        )

    except Exception as e:
        # On failure, fall back to keyword-based grading
        result = _grade_essay_with_keywords(q_num, student_answer, question)
        result.feedback += f" (Gemini unavailable: {e})"
        return result


# ─── Summary ────────────────────────────────────────────────────────────────

def _generate_summary_feedback(report: GradingReport) -> str:
    """Generate an overall summary feedback string."""
    pct = report.percentage
    if pct >= 90:
        return f"🌟 Outstanding performance! Score: {report.total_marks_obtained}/{report.total_max_marks} ({pct}%)"
    elif pct >= 75:
        return f"👏 Great job! Score: {report.total_marks_obtained}/{report.total_max_marks} ({pct}%)"
    elif pct >= 60:
        return f"👍 Good effort. Score: {report.total_marks_obtained}/{report.total_max_marks} ({pct}%)"
    elif pct >= 40:
        return f"📚 Needs improvement. Score: {report.total_marks_obtained}/{report.total_max_marks} ({pct}%)"
    else:
        return f"⚠️ Significant revision needed. Score: {report.total_marks_obtained}/{report.total_max_marks} ({pct}%)"
