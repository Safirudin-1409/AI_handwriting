"""
Streamlit frontend for the AI Answer Sheet Grading System.
Run with:  streamlit run frontend/app.py
"""

import json
import streamlit as st
import requests

# ─── Configuration ──────────────────────────────────────────────────────────
API_BASE = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="AI Answer Sheet Grader",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ─────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="st-"] {
    font-family: 'Inter', sans-serif;
}

.main-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 2rem;
    border-radius: 16px;
    color: white;
    text-align: center;
    margin-bottom: 2rem;
    box-shadow: 0 8px 32px rgba(102, 126, 234, 0.25);
}

.main-header h1 {
    margin: 0;
    font-size: 2rem;
    font-weight: 700;
}

.main-header p {
    margin: 0.5rem 0 0;
    opacity: 0.9;
    font-size: 1rem;
}

.result-card {
    background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
    padding: 1.5rem;
    border-radius: 12px;
    margin: 1rem 0;
    border-left: 4px solid #667eea;
}

.score-badge {
    display: inline-block;
    padding: 0.5rem 1.2rem;
    border-radius: 24px;
    font-weight: 700;
    font-size: 1.3rem;
    color: white;
    margin: 0.5rem 0;
}

.grade-a { background: linear-gradient(135deg, #11998e, #38ef7d); }
.grade-b { background: linear-gradient(135deg, #2193b0, #6dd5ed); }
.grade-c { background: linear-gradient(135deg, #f7971e, #ffd200); color: #333; }
.grade-d { background: linear-gradient(135deg, #eb3349, #f45c43); }
.grade-f { background: linear-gradient(135deg, #8e2de2, #4a00e0); }

.question-correct {
    background: #d4edda;
    border-left: 4px solid #28a745;
    padding: 1rem;
    border-radius: 8px;
    margin: 0.5rem 0;
}

.question-partial {
    background: #fff3cd;
    border-left: 4px solid #ffc107;
    padding: 1rem;
    border-radius: 8px;
    margin: 0.5rem 0;
}

.question-wrong {
    background: #f8d7da;
    border-left: 4px solid #dc3545;
    padding: 1rem;
    border-radius: 8px;
    margin: 0.5rem 0;
}

.question-empty {
    background: #e2e3e5;
    border-left: 4px solid #6c757d;
    padding: 1rem;
    border-radius: 8px;
    margin: 0.5rem 0;
}

div[data-testid="stMetricValue"] {
    font-size: 1.8rem;
    font-weight: 700;
}
</style>
""", unsafe_allow_html=True)


# ─── Header ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>📝 AI Answer Sheet Grader</h1>
    <p>Upload handwritten answer sheets • Automatic OCR • Instant grading with feedback</p>
</div>
""", unsafe_allow_html=True)


# ─── Sidebar Navigation ────────────────────────────────────────────────────
page = st.sidebar.radio(
    "Navigation",
    ["🎯 Grade Answer Sheet", "📋 Manage Answer Keys", "📊 Past Results"],
    label_visibility="collapsed",
)


# =============================================================================
# PAGE 1: Grade Answer Sheet
# =============================================================================
if page == "🎯 Grade Answer Sheet":
    st.markdown("### 🎯 Grade an Answer Sheet")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("#### 1️⃣ Select Answer Key")
        try:
            keys_response = requests.get(f"{API_BASE}/api/answer-keys/")
            answer_keys = keys_response.json() if keys_response.status_code == 200 else []
        except requests.ConnectionError:
            st.error("⚠️ Cannot connect to the backend. Make sure the FastAPI server is running.")
            st.code("uvicorn app.main:app --reload", language="bash")
            answer_keys = []

        if answer_keys:
            selected_key = st.selectbox(
                "Choose an answer key",
                options=answer_keys,
                format_func=lambda x: f"{x['title']} ({x['question_count']} Q, {x['total_marks']} marks)",
            )
        else:
            st.warning("No answer keys found. Create one in 'Manage Answer Keys' first.")
            selected_key = None

    with col2:
        st.markdown("#### 2️⃣ Upload Answer Sheet")
        uploaded_file = st.file_uploader(
            "Upload a handwritten answer sheet image",
            type=["png", "jpg", "jpeg", "bmp", "tiff", "webp"],
            help="Supported formats: PNG, JPG, JPEG, BMP, TIFF, WEBP",
        )

        if uploaded_file:
            st.image(uploaded_file, caption="Uploaded Answer Sheet", use_container_width=True)

    st.markdown("---")

    # Grade button
    if st.button("🚀 Grade Now", type="primary", use_container_width=True, disabled=not (selected_key and uploaded_file)):
        if selected_key and uploaded_file:
            with st.spinner("🔄 Processing... (OCR + Grading may take 30-60 seconds on first run)"):
                try:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    data = {"answer_key_id": selected_key["id"]}

                    response = requests.post(f"{API_BASE}/api/grade/", files=files, data=data)

                    if response.status_code == 200:
                        report = response.json()
                        st.session_state["last_report"] = report
                        st.success("✅ Grading complete!")
                    else:
                        st.error(f"❌ Grading failed: {response.json().get('detail', 'Unknown error')}")

                except requests.ConnectionError:
                    st.error("⚠️ Cannot connect to backend server.")

    # Display results
    if "last_report" in st.session_state:
        report = st.session_state["last_report"]

        st.markdown("---")
        st.markdown("### 📊 Grading Results")

        # Score overview
        grade = report.get("grade", "F")
        grade_class = {
            "A+": "grade-a", "A": "grade-a",
            "B+": "grade-b", "B": "grade-b",
            "C": "grade-c",
            "D": "grade-d",
            "F": "grade-f",
        }.get(grade, "grade-f")

        col_a, col_b, col_c, col_d = st.columns(4)
        with col_a:
            st.metric("Total Score", f"{report['total_marks_obtained']}/{report['total_max_marks']}")
        with col_b:
            st.metric("Percentage", f"{report['percentage']}%")
        with col_c:
            st.markdown(f'<div class="score-badge {grade_class}">{grade}</div>', unsafe_allow_html=True)
        with col_d:
            correct_count = sum(1 for r in report["results"] if r["marks_obtained"] == r["max_marks"])
            st.metric("Correct", f"{correct_count}/{len(report['results'])}")

        # Summary feedback
        st.info(report.get("summary_feedback", ""))

        # Per-question results
        st.markdown("### 📝 Question-by-Question Breakdown")

        for result in report.get("results", []):
            score_ratio = result["marks_obtained"] / result["max_marks"] if result["max_marks"] > 0 else 0
            if not result["student_answer"]:
                css_class = "question-empty"
            elif score_ratio >= 1.0:
                css_class = "question-correct"
            elif score_ratio > 0:
                css_class = "question-partial"
            else:
                css_class = "question-wrong"

            st.markdown(f"""
            <div class="{css_class}">
                <strong>Q{result['question_number']}</strong>
                ({result['answer_type'].upper()}) —
                <strong>{result['marks_obtained']}/{result['max_marks']}</strong> marks
                (Match: {result['match_score']}%)
                <br>
                <em>Student's Answer:</em> {result.get('student_answer', 'N/A') or '<em>Not detected</em>'}
                <br>
                <em>Expected:</em> {result['expected_answer']}
                <br>
                <strong>{result['feedback']}</strong>
            </div>
            """, unsafe_allow_html=True)

        # Raw OCR text (expandable)
        with st.expander("🔍 Raw OCR Text"):
            st.text(report.get("raw_ocr_text", "No text extracted."))


# =============================================================================
# PAGE 2: Manage Answer Keys
# =============================================================================
elif page == "📋 Manage Answer Keys":
    st.markdown("### 📋 Manage Answer Keys")

    tab_create, tab_view = st.tabs(["➕ Create New", "📄 View Existing"])

    # ── Create Tab ───────────────────────────────────────────────────────
    with tab_create:
        st.markdown("#### Create a New Answer Key")

        title = st.text_input("Exam Title *", placeholder="e.g., Midterm Exam 2026")
        subject = st.text_input("Subject", placeholder="e.g., Mathematics")
        num_questions = st.number_input("Number of Questions", min_value=1, max_value=50, value=5)

        st.markdown("---")
        st.markdown("#### Define Questions")

        questions = []
        for i in range(int(num_questions)):
            st.markdown(f"**Question {i + 1}**")
            cols = st.columns([1, 2, 1, 1])
            with cols[0]:
                q_type = st.selectbox(
                    "Type",
                    ["mcq", "short", "essay"],
                    key=f"type_{i}",
                    label_visibility="collapsed",
                )
            with cols[1]:
                expected = st.text_input(
                    "Expected Answer *",
                    key=f"answer_{i}",
                    placeholder="Expected answer",
                )
            with cols[2]:
                marks = st.number_input(
                    "Marks",
                    min_value=0.5,
                    max_value=100.0,
                    value=2.0,
                    step=0.5,
                    key=f"marks_{i}",
                )
            with cols[3]:
                keywords = st.text_input(
                    "Keywords (comma-sep)",
                    key=f"kw_{i}",
                    placeholder="key1, key2",
                )

            question_text = st.text_input(
                "Question Text (optional)",
                key=f"qtext_{i}",
                placeholder=f"What is the question for Q{i+1}?",
            )

            questions.append({
                "question_number": i + 1,
                "question_text": question_text,
                "expected_answer": expected,
                "marks": marks,
                "answer_type": q_type,
                "keywords": [k.strip() for k in keywords.split(",") if k.strip()] if keywords else [],
            })

        st.markdown("---")
        if st.button("💾 Save Answer Key", type="primary", use_container_width=True):
            if not title:
                st.error("Please enter an exam title.")
            elif not all(q["expected_answer"] for q in questions):
                st.error("Please fill in all expected answers.")
            else:
                payload = {
                    "title": title,
                    "subject": subject,
                    "questions": questions,
                }
                try:
                    resp = requests.post(f"{API_BASE}/api/answer-keys/", json=payload)
                    if resp.status_code == 200:
                        result = resp.json()
                        st.success(f"✅ Answer key saved! ID: `{result['id']}`")
                        st.json(result)
                    else:
                        st.error(f"Failed: {resp.json().get('detail', resp.text)}")
                except requests.ConnectionError:
                    st.error("⚠️ Cannot connect to backend server.")

    # ── View Tab ─────────────────────────────────────────────────────────
    with tab_view:
        st.markdown("#### Existing Answer Keys")
        try:
            resp = requests.get(f"{API_BASE}/api/answer-keys/")
            if resp.status_code == 200:
                keys = resp.json()
                if not keys:
                    st.info("No answer keys created yet.")
                for key in keys:
                    with st.expander(f"📄 {key['title']} — {key['subject']} ({key['question_count']} Q, {key['total_marks']} marks)"):
                        st.write(f"**ID:** `{key['id']}`")

                        # Fetch full details
                        detail_resp = requests.get(f"{API_BASE}/api/answer-keys/{key['id']}")
                        if detail_resp.status_code == 200:
                            full_key = detail_resp.json()
                            for q in full_key.get("questions", []):
                                st.write(
                                    f"**Q{q['question_number']}** ({q['answer_type']}, {q['marks']} marks): "
                                    f"{q['expected_answer']}"
                                )

                        if st.button(f"🗑️ Delete", key=f"del_{key['id']}"):
                            del_resp = requests.delete(f"{API_BASE}/api/answer-keys/{key['id']}")
                            if del_resp.status_code == 200:
                                st.success("Deleted!")
                                st.rerun()
        except requests.ConnectionError:
            st.error("⚠️ Cannot connect to backend server.")


# =============================================================================
# PAGE 3: Past Results
# =============================================================================
elif page == "📊 Past Results":
    st.markdown("### 📊 Past Grading Results")

    try:
        resp = requests.get(f"{API_BASE}/api/grade/results")
        if resp.status_code == 200:
            results = resp.json()
            if not results:
                st.info("No grading results yet. Grade an answer sheet first!")
            else:
                for r in results:
                    grade = r.get("grade", "F")
                    grade_emoji = {"A+": "🌟", "A": "⭐", "B+": "👏", "B": "👍", "C": "📚", "D": "⚠️", "F": "❌"}.get(grade, "❓")

                    with st.expander(
                        f"{grade_emoji} {r.get('image_filename', 'Unknown')} — "
                        f"{r['total_marks_obtained']}/{r['total_max_marks']} "
                        f"({r['percentage']}%) Grade: {grade}"
                    ):
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Score", f"{r['total_marks_obtained']}/{r['total_max_marks']}")
                        with col2:
                            st.metric("Percentage", f"{r['percentage']}%")
                        with col3:
                            st.metric("Grade", grade)
                        st.write(f"**Answer Key:** {r.get('answer_key_title', 'N/A')}")
    except requests.ConnectionError:
        st.error("⚠️ Cannot connect to backend server.")


# ─── Sidebar Info ───────────────────────────────────────────────────────────
st.sidebar.markdown("---")
st.sidebar.markdown("""
### ℹ️ How to Use
1. **Create** an answer key in *Manage Answer Keys*
2. **Upload** a handwritten answer sheet image
3. **Grade** and view detailed per-question feedback

### 🔧 Backend Status
""")

try:
    health = requests.get(f"{API_BASE}/health", timeout=3)
    if health.status_code == 200:
        st.sidebar.success("🟢 Backend is running")
    else:
        st.sidebar.error("🔴 Backend error")
except:
    st.sidebar.error("🔴 Backend offline")
    st.sidebar.code("uvicorn app.main:app --reload", language="bash")
