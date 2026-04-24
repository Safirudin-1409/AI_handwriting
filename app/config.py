"""
Application configuration and settings.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ─── Directories ────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
ANSWER_KEYS_DIR = BASE_DIR / "answer_keys"
RESULTS_DIR = BASE_DIR / "results"

# Create directories if they don't exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ANSWER_KEYS_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# ─── OCR Settings ───────────────────────────────────────────────────────────
OCR_LANGUAGES = os.getenv("OCR_LANGUAGE", "en").split(",")

# ─── Gemini API (Optional — for essay grading) ─────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.0-flash"

# ─── Grading Thresholds ────────────────────────────────────────────────────
FUZZY_MATCH_THRESHOLD = 75          # Minimum fuzzy-match score (0–100) to accept an answer
PARTIAL_CREDIT_THRESHOLD = 50       # Score above which partial credit is given

# ─── Allowed Upload Extensions ──────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}
MAX_UPLOAD_SIZE_MB = 10
