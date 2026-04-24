"""
API router for the full grading pipeline.
Uploads an image, runs OCR, grades against an answer key, and returns results.
"""

from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB, UPLOAD_DIR
from app.models.schemas import GradingReport
from app.services.preprocessing import preprocess_image
from app.services.ocr import extract_text
from app.services.grader import grade_answers
from app.utils.helpers import load_answer_key, save_grading_report

router = APIRouter(prefix="/api/grade", tags=["Grading"])


@router.post("/", response_model=GradingReport)
async def grade_answer_sheet(
    file: UploadFile = File(...),
    answer_key_id: str = Form(...),
):
    """
    Full grading pipeline:
    1. Upload & preprocess image
    2. Extract text via OCR
    3. Grade against the specified answer key
    4. Return grading report with per-question feedback
    """
    # ── Validate answer key ──────────────────────────────────────────────
    answer_key = load_answer_key(answer_key_id)
    if answer_key is None:
        raise HTTPException(
            status_code=404,
            detail=f"Answer key '{answer_key_id}' not found. Create one first."
        )

    # ── Validate file ────────────────────────────────────────────────────
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Max: {MAX_UPLOAD_SIZE_MB} MB"
        )

    # ── Save uploaded file ───────────────────────────────────────────────
    save_path = UPLOAD_DIR / file.filename
    save_path.write_bytes(content)

    try:
        # ── Preprocess ───────────────────────────────────────────────────
        _original, processed = preprocess_image(str(save_path))

        # ── OCR ──────────────────────────────────────────────────────────
        extracted = extract_text(processed)

        # ── Grade ────────────────────────────────────────────────────────
        report = grade_answers(extracted, answer_key)
        report.image_filename = file.filename or ""

        # ── Persist report ───────────────────────────────────────────────
        save_grading_report(report, filename=Path(file.filename or "result").stem)

        return report

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Grading failed: {e}")


@router.get("/results")
async def get_all_results():
    """List all past grading results."""
    from app.utils.helpers import list_grading_reports
    return list_grading_reports()
