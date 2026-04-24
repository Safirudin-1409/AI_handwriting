"""
OCR service using EasyOCR for handwritten text extraction.
Includes answer parsing logic to map extracted text to question numbers.
"""

import re
import easyocr
import numpy as np

from app.config import OCR_LANGUAGES
from app.models.schemas import ExtractedText


# ─── Lazy-loaded singleton reader ───────────────────────────────────────────
_reader: easyocr.Reader | None = None


def _get_reader() -> easyocr.Reader:
    """Get or create the EasyOCR reader (loaded once)."""
    global _reader
    if _reader is None:
        _reader = easyocr.Reader(OCR_LANGUAGES, gpu=False)
    return _reader


# ─── Core OCR Function ─────────────────────────────────────────────────────

def extract_text(image: np.ndarray) -> ExtractedText:
    """
    Run OCR on a preprocessed image and parse answers by question number.

    Args:
        image: Preprocessed image (grayscale numpy array).

    Returns:
        ExtractedText with raw text, parsed answers, and confidence.
    """
    reader = _get_reader()

    # EasyOCR returns list of (bbox, text, confidence)
    results = reader.readtext(image, detail=1, paragraph=False)

    if not results:
        return ExtractedText(raw_text="", parsed_answers={}, confidence=0.0)

    # Build raw text and compute average confidence
    lines: list[str] = []
    total_confidence = 0.0

    for _bbox, text, conf in results:
        lines.append(text.strip())
        total_confidence += conf

    raw_text = "\n".join(lines)
    avg_confidence = round(total_confidence / len(results) * 100, 2) if results else 0.0

    # Parse question-number → answer mappings
    parsed_answers = _parse_answers(raw_text)

    return ExtractedText(
        raw_text=raw_text,
        parsed_answers=parsed_answers,
        confidence=avg_confidence,
    )


# ─── Answer Parsing ────────────────────────────────────────────────────────

# Patterns that indicate a question number, e.g.:
#   "1. answer"   "1) answer"   "Q1: answer"   "Q1. answer"
#   "1 answer"    "Ans 1: answer"   "1- answer"
_Q_NUM_PATTERN = re.compile(
    r"^(?:Q|Ans|q|ans)?\.?\s*(\d{1,3})\s*[.\-:)]\s*(.*)",
    re.IGNORECASE,
)


def _parse_answers(raw_text: str) -> dict[int, str]:
    """
    Parse raw OCR text into a dict mapping question numbers to answers.

    Strategy:
    1. Try to match lines to question numbers using regex.
    2. Lines that don't match a new question number are appended
       to the most recent question's answer (multi-line answers).
    """
    answers: dict[int, str] = {}
    current_q: int | None = None

    for line in raw_text.split("\n"):
        line = line.strip()
        if not line:
            continue

        match = _Q_NUM_PATTERN.match(line)
        if match:
            q_num = int(match.group(1))
            answer_text = match.group(2).strip()
            answers[q_num] = answer_text
            current_q = q_num
        elif current_q is not None:
            # Continuation of the previous answer
            answers[current_q] += " " + line
        else:
            # Lines before any question number — store under question 0
            # (will be ignored during grading)
            answers.setdefault(0, "")
            answers[0] += " " + line

    # Clean up whitespace
    return {k: v.strip() for k, v in answers.items() if k > 0}
