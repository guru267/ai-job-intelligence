# 💼 AI Job Intelligence Platform

A full-stack AI career assistant built with **FastAPI**, **Streamlit**, and **Google Gemini API** that parses resumes and job descriptions, computes hybrid match scores, identifies skill gaps, and tracks job applications.

## Features
- **JWT Authentication:** Secure user registration and login.
- **Resume & JD Management:** Upload PDF resumes and save job descriptions with automated AI skill extraction.
- **Hybrid AI Resume–Job Matching:** Combines `gemini-3.5-flash-lite` structured JSON reasoning with `gemini-embedding-001` vector cosine similarity, mandatory/preferred skill breakdowns, eligibility checks, and downloadable Markdown reports.
- **Resilient AI Pipeline:** Automatic model fallback (`gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` → `gemini-3.8-flash`) to handle transient rate limits or peak demand.
- **Application Tracker & Analytics:** Visual dashboard tracking application statuses and response rates.

## Tech Stack
- **Backend:** Python, FastAPI, SQLAlchemy, SQLite, JWT (`python-jose`, `pwdlib`)
- **Frontend:** Streamlit
- **AI Integration:** Google GenAI SDK (`gemini-3.5-flash-lite`, `gemini-embedding-001`)

## How to Run Locally

### 1. Start the Backend
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # Add your GEMINI_API_KEY and JWT_SECRET_KEY
uvicorn main:app --reload
```

### 2. Start the Frontend (in a second terminal)
```bash
.\backend\venv\Scripts\activate
cd frontend
streamlit run app.py
```