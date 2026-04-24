"""
API router for image upload and OCR extraction.
"""

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB, UPLOAD_DIR
from app.models.schemas import ExtractedText
from app.services.preprocessing import preprocess_image
from app.services.ocr import extract_text

router = APIRouter(prefix="/api/upload", tags=["Upload"])


@router.post("/", response_model=ExtractedText)
async def upload_and_extract(file: UploadFile = File(...)):
    """
    Upload an answer sheet image, preprocess it, and extract text via OCR.
    """
    # Validate extension
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    # Read file
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {MAX_UPLOAD_SIZE_MB} MB"
        )

    # Save to uploads directory
    save_path = UPLOAD_DIR / file.filename
    save_path.write_bytes(content)

    try:
        # Preprocess & OCR
        _original, processed = preprocess_image(str(save_path))
        result = extract_text(processed)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {e}")
