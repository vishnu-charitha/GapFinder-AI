# GapFinder AI

An AI-powered learning gap diagnostic and adaptive revision platform. Upload syllabi, study materials, and past exam papers to map topics, generate diagnostic quizzes, identify knowledge gaps, and receive a personalized revision plan backed by a grounded RAG tutor.

## Features
- **Material Management**: Upload and parse PDF and text documents (syllabi, study notes, past papers).
- **Topic Mapping**: Automatically extracts syllabus topics and maps past-paper questions to topic coverage.
- **Diagnostic Quiz Engine**: Generates targeted quizzes and evaluates student responses.
- **Gap Diagnosis Report**: Computes topic mastery scores and highlights high-priority learning gaps.
- **Adaptive Revision Planner**: Builds a structured study schedule prioritized by gap severity.
- **Grounded AI Tutor**: Answers student questions using RAG over uploaded study materials via ChromaDB and Sentence Transformers.
- **Authentication**: JWT-based user registration and login.

## Architecture
- **Backend**: FastAPI (`backend/app/main.py`) with SQLAlchemy + SQLite (`backend/data/gapfinder.db`) for relational data and ChromaDB (`backend/data/chromadb/`) for vector embeddings.
- **Frontend**: React 19 + Vite (`frontend/src/`) communicating with the backend over REST (`/api/*`) via Axios.

## Tech Stack
- **Backend**: Python, FastAPI, Uvicorn, SQLAlchemy, PyJWT, Passlib/bcrypt, ChromaDB, Sentence-Transformers, Google Generative AI (`google-generativeai`), PyPDF, Pytest
- **Frontend**: React 19, Vite 8, Axios, Lucide React, Recharts

## Installation & Environment Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Copy `backend/.env.example` to `backend/.env` and configure your keys:
- `ENV=development` (set to `production` when deploying)
- `SECRET_KEY` (required in production)
- `GEMINI_API_KEY` or `OPENROUTER_API_KEY`
- `CORS_ORIGINS` (comma-separated allowed frontend origins)

### 2. Frontend
```bash
cd frontend
npm install
```
Copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_URL` (defaults to `http://localhost:8000/api`).

## Local Development
Start the backend:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```
Start the frontend:
```bash
cd frontend
npm run dev
```

## Running Tests
```bash
cd backend
pytest
```

## Deployment Preparation
1. Set `ENV=production` and a strong `SECRET_KEY` in your backend environment.
2. Configure `CORS_ORIGINS` to your deployed frontend domain(s).
3. Set `VITE_API_URL` in `frontend/.env` to your deployed backend `/api` URL, then run `npm run build` in `frontend/`.
