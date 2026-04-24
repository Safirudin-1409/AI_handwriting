"""
FastAPI application entry point for the AI Answer Sheet Grading System.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import upload, answer_key, grading

app = FastAPI(
    title="AI Answer Sheet Grading System",
    description=(
        "Upload handwritten answer sheets, extract text via OCR, "
        "and grade them against an answer key with detailed feedback."
    ),
    version="1.0.0",
)

# ─── CORS ───────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ────────────────────────────────────────────────────────────────
app.include_router(upload.router)
app.include_router(answer_key.router)
app.include_router(grading.router)


@app.get("/")
async def root():
    return {
        "message": "AI Answer Sheet Grading System",
        "docs": "/docs",
        "endpoints": {
            "upload_and_ocr": "POST /api/upload/",
            "answer_keys": "GET /api/answer-keys/",
            "grade": "POST /api/grade/",
            "results": "GET /api/grade/results",
        },
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
