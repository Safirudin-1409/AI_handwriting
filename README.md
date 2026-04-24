# 📝 AI Answer Sheet Grading System

An AI-powered system that evaluates uploaded images of handwritten answer sheets against an answer key and returns graded results with detailed feedback.

## ✨ Features

- **OCR Extraction** — Extracts handwritten text from answer sheet images using EasyOCR
- **Multi-type Grading** — Supports MCQ, short answer, and essay questions
- **Smart Matching** — Fuzzy string matching with keyword support for partial credit
- **AI Essay Grading** — Optional Gemini API integration for semantic essay evaluation
- **Beautiful UI** — Streamlit frontend with color-coded results and grade badges
- **REST API** — FastAPI backend with auto-generated Swagger docs

## 🏗️ Architecture

```
Image Upload → OpenCV Preprocessing → EasyOCR → Answer Parsing → Grading Engine → Results + Feedback
```

## 🚀 Setup

### 1. Create a virtual environment

```bash
cd "AI Mini Project"
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. (Optional) Configure Gemini API for essay grading

```bash
copy .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 4. Start the backend

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000` with Swagger docs at `/docs`.

### 5. Start the frontend

```bash
streamlit run frontend/app.py
```

## 📋 Usage

1. **Create an Answer Key** — Go to "Manage Answer Keys" and add questions with expected answers
2. **Upload an Answer Sheet** — Go to "Grade Answer Sheet", select an answer key, and upload an image
3. **View Results** — See per-question scores, feedback, and overall grade

## 📁 Project Structure

```
AI Mini Project/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # Configuration & settings
│   ├── routers/
│   │   ├── upload.py         # Image upload & OCR endpoint
│   │   ├── answer_key.py     # Answer key CRUD endpoints
│   │   └── grading.py        # Full grading pipeline endpoint
│   ├── services/
│   │   ├── preprocessing.py  # OpenCV image preprocessing
│   │   ├── ocr.py            # EasyOCR text extraction
│   │   └── grader.py         # Grading engine (MCQ/short/essay)
│   ├── models/
│   │   └── schemas.py        # Pydantic data models
│   └── utils/
│       └── helpers.py        # File I/O utilities
├── answer_keys/              # JSON answer key storage
├── uploads/                  # Uploaded images
├── results/                  # Saved grading reports
├── frontend/
│   └── app.py                # Streamlit UI
├── requirements.txt
└── .env.example
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/upload/` | Upload image & extract text via OCR |
| GET | `/api/answer-keys/` | List all answer keys |
| POST | `/api/answer-keys/` | Create a new answer key |
| GET | `/api/answer-keys/{id}` | Get answer key by ID |
| PUT | `/api/answer-keys/{id}` | Update answer key |
| DELETE | `/api/answer-keys/{id}` | Delete answer key |
| POST | `/api/grade/` | Upload image + grade against answer key |
| GET | `/api/grade/results` | List past grading results |

## 🛠️ Tech Stack

- **Backend**: FastAPI + Uvicorn
- **OCR**: EasyOCR + OpenCV
- **Grading**: FuzzyWuzzy + Google Gemini (optional)
- **Frontend**: Streamlit
- **Storage**: JSON files
