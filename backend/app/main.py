import os
import shutil
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from sqlalchemy.orm import Session

from app.config import settings
from app.database import init_db, get_db, User, Document, TopicMap, Quiz, QuizAttempt, RevisionPlan
from app.auth import verify_password, get_password_hash, create_access_token, get_current_user
from app.parser import extract_text_from_pdf, extract_text_from_txt, chunk_text
from app.vector_store import vector_store
from app.rag import generate_grounded_answer
from app.topic_mapper import extract_topics_from_syllabus, map_past_paper_questions
from app.quiz_engine import generate_diagnostic_quiz, evaluate_student_answers
from app.gap_report import calculate_gap_report
from app.planner import generate_adaptive_revision_plan

# Initialize SQLite tables
init_db()

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="GapFinder AI: Diagnostic Study Assistant identifying knowledge gaps with strict RAG and data-backed diagnosis."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Schemas
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

class TutorChatRequest(BaseModel):
    query: str

class QuizGenerateRequest(BaseModel):
    topic: str
    subtopic: Optional[str] = None

class QuizSubmitRequest(BaseModel):
    quiz_id: int
    answers: dict  # {question_id: student_answer_string}

class RevisionPlanRequest(BaseModel):
    days_remaining: int
    hours_per_day: float

# Seed default demo user: student@demo.com / demo123
def seed_demo_user():
    db = next(get_db())
    try:
        user = db.query(User).filter(User.email == "student@demo.com").first()
        if not user:
            demo_user = User(
                email="student@demo.com",
                name="Demo Student",
                hashed_password=get_password_hash("demo123")
            )
            db.add(demo_user)
            db.commit()
    finally:
        db.close()

seed_demo_user()

# ================= AUTH ENDPOINTS =================
@app.post(f"{settings.API_PREFIX}/auth/register", response_model=TokenResponse)
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email is already registered.")
    new_user = User(
        email=req.email,
        name=req.name,
        hashed_password=get_password_hash(req.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    token = create_access_token(data={"sub": new_user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": new_user.id, "email": new_user.email, "name": new_user.name}
    }

@app.post(f"{settings.API_PREFIX}/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_access_token(data={"sub": user.email})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "name": user.name}
    }

@app.get(f"{settings.API_PREFIX}/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {"id": current_user.id, "email": current_user.email, "name": current_user.name}

# ================= DOCUMENT INGESTION =================
@app.post(f"{settings.API_PREFIX}/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form(...),  # "Syllabus", "Study Material", "Past Papers"
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if category not in ["Syllabus", "Study Material", "Past Papers"]:
        raise HTTPException(status_code=400, detail="Category must be 'Syllabus', 'Study Material', or 'Past Papers'.")
        
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".pdf", ".txt"]:
        raise HTTPException(status_code=400, detail="Only PDF and TXT files are supported.")
        
    user_upload_dir = os.path.join(settings.UPLOAD_DIR, str(current_user.id))
    os.makedirs(user_upload_dir, exist_ok=True)
    file_path = os.path.join(user_upload_dir, file.filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # Extract text
    if ext == ".pdf":
        pages_data = extract_text_from_pdf(file_path)
    else:
        pages_data = extract_text_from_txt(file_path)
        
    chunks = chunk_text(pages_data, chunk_size=500, chunk_overlap=100)
    
    # Generate embeddings and store in ChromaDB with metadata
    chunks_stored = vector_store.add_chunks(
        user_id=current_user.id,
        filename=file.filename,
        category=category,
        chunks=chunks
    )
    
    # Save or update record in SQLite
    existing_doc = db.query(Document).filter(
        Document.user_id == current_user.id,
        Document.filename == file.filename
    ).first()

    if existing_doc:
        existing_doc.category = category
        existing_doc.file_path = file_path
        existing_doc.total_pages = len(pages_data)
        existing_doc.chunk_count = chunks_stored
        doc_record = existing_doc
    else:
        doc_record = Document(
            user_id=current_user.id,
            filename=file.filename,
            category=category,
            file_path=file_path,
            total_pages=len(pages_data),
            chunk_count=chunks_stored
        )
        db.add(doc_record)
    db.commit()
    db.refresh(doc_record)
    
    # Auto-Trigger Syllabus Topic Extraction if category is Syllabus
    if category == "Syllabus":
        full_text = "\n".join([p["text"] for p in pages_data])
        extracted_topics = extract_topics_from_syllabus(full_text)
        
        # Check if past papers exist to map
        past_paper_doc = db.query(Document).filter(
            Document.user_id == current_user.id,
            Document.category == "Past Papers"
        ).order_by(Document.id.desc()).first()
        
        if past_paper_doc:
            if past_paper_doc.filename.lower().endswith(".pdf"):
                pp_pages = extract_text_from_pdf(past_paper_doc.file_path)
            else:
                pp_pages = extract_text_from_txt(past_paper_doc.file_path)
            pp_text = "\n".join([p["text"] for p in pp_pages])
            final_hierarchy = map_past_paper_questions(current_user.id, pp_text, extracted_topics)
        else:
            # Baseline weightages
            final_hierarchy = [
                {
                    "topic": t["topic"],
                    "subtopics": t.get("subtopics", []),
                    "description": t.get("description", f"Covering {t['topic']}"),
                    "frequency": 1,
                    "exam_weightage": round(100.0 / len(extracted_topics), 1) if extracted_topics else 20.0,
                    "questions_sample": []
                }
                for t in extracted_topics
            ]
            
        existing_tmap = db.query(TopicMap).filter(
            TopicMap.user_id == current_user.id,
            TopicMap.course_name == file.filename
        ).first()

        if existing_tmap:
            existing_tmap.hierarchy_data = final_hierarchy
        else:
            t_map = TopicMap(
                user_id=current_user.id,
                course_name=file.filename,
                hierarchy_data=final_hierarchy
            )
            db.add(t_map)
        db.commit()
        
    # Auto-trigger mapping if category is Past Papers and syllabus exists
    elif category == "Past Papers":
        syllabus_tmap = db.query(TopicMap).filter(TopicMap.user_id == current_user.id).order_by(TopicMap.id.desc()).first()
        if syllabus_tmap and syllabus_tmap.hierarchy_data:
            full_pp_text = "\n".join([p["text"] for p in pages_data])
            updated_hierarchy = map_past_paper_questions(current_user.id, full_pp_text, syllabus_tmap.hierarchy_data)
            syllabus_tmap.hierarchy_data = updated_hierarchy
            db.commit()
            
    return {
        "message": f"Successfully ingested {file.filename} into category '{category}'.",
        "document_id": doc_record.id,
        "total_pages": len(pages_data),
        "chunks_indexed": chunks_stored
    }

@app.get(f"{settings.API_PREFIX}/documents")
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.query(Document).filter(Document.user_id == current_user.id).order_by(Document.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "category": d.category,
            "total_pages": d.total_pages,
            "chunk_count": d.chunk_count,
            "created_at": d.created_at.isoformat()
        }
        for d in docs
    ]

# ================= TOPIC MAP ENDPOINTS =================
@app.get(f"{settings.API_PREFIX}/topic-map")
def get_topic_map(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tmap = db.query(TopicMap).filter(TopicMap.user_id == current_user.id).order_by(TopicMap.id.desc()).first()
    if not tmap:
        return {"course_name": None, "topics": []}
    return {
        "id": tmap.id,
        "course_name": tmap.course_name,
        "topics": tmap.hierarchy_data,
        "updated_at": tmap.updated_at.isoformat() if tmap.updated_at else None
    }

# ================= SYSTEM HEALTH & CONFIG =================
@app.get(f"{settings.API_PREFIX}/system/status")
def system_status(current_user: User = Depends(get_current_user)):
    """
    Exposes live AI configuration status cleanly.
    Never exposes API keys or secrets.
    """
    return {
        "is_ai_live": settings.is_ai_live,
        "provider": settings.DEFAULT_LLM_PROVIDER if settings.is_ai_live else "deterministic",
        "model": settings.GEMINI_MODEL if settings.is_ai_live else "deterministic-fallback",
        "has_gemini_key": bool(settings.GEMINI_API_KEY.strip()),
        "has_openrouter_key": bool(settings.OPENROUTER_API_KEY.strip()),
    }

# ================= DIAGNOSTIC QUIZ ENDPOINTS =================
@app.post(f"{settings.API_PREFIX}/quiz/generate")
def create_quiz(req: QuizGenerateRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        quiz_output = generate_diagnostic_quiz(
            user_id=current_user.id,
            topic=req.topic,
            subtopic=req.subtopic
        )
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Diagnostic Quiz Generation Error: {str(e)}")
        
    questions_with_keys = quiz_output["questions"]
    generation_mode = quiz_output.get("mode", "deterministic")
    model_used = quiz_output.get("model", "deterministic")

    # Store complete questions data with answer keys securely on backend
    quiz_record = Quiz(
        user_id=current_user.id,
        title=f"Diagnostic: {req.topic}",
        topic=req.topic,
        subtopic=req.subtopic or "",
        questions_data=questions_with_keys
    )
    db.add(quiz_record)
    db.commit()
    db.refresh(quiz_record)
    
    # Strip out answer keys to prevent client leakage
    sanitized_questions = []
    for q in questions_with_keys:
        sanitized_questions.append({
            "id": q["id"],
            "type": q.get("type", "mcq"),
            "question": q["question"],
            "options": q.get("options", []),
            "topic": q.get("topic", req.topic),
            "subtopic": q.get("subtopic", req.subtopic or "General"),
            "citation": q.get("citation", {})
        })
        
    return {
        "quiz_id": quiz_record.id,
        "topic": req.topic,
        "subtopic": req.subtopic,
        "questions": sanitized_questions,
        "mode": generation_mode,
        "model": model_used
    }

@app.post(f"{settings.API_PREFIX}/quiz/submit")
def submit_quiz(req: QuizSubmitRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    quiz = db.query(Quiz).filter(Quiz.id == req.quiz_id, Quiz.user_id == current_user.id).first()
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found or unauthorized.")
        
    eval_result = evaluate_student_answers(quiz.questions_data, req.answers)
    
    # Record attempt in SQLite
    attempt = QuizAttempt(
        user_id=current_user.id,
        quiz_id=quiz.id,
        score=eval_result["score"],
        max_score=eval_result["max_score"],
        accuracy_percentage=eval_result["accuracy_percentage"],
        details=eval_result["evaluations"]
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    
    return {
        "attempt_id": attempt.id,
        "score": eval_result["score"],
        "max_score": eval_result["max_score"],
        "accuracy_percentage": eval_result["accuracy_percentage"],
        "evaluations": eval_result["evaluations"]
    }

# ================= GAP REPORT (HIGHEST PRIORITY) =================
@app.get(f"{settings.API_PREFIX}/gap-report")
def get_gap_report(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return calculate_gap_report(user_id=current_user.id, db=db)

# ================= ADAPTIVE REVISION PLAN =================
@app.post(f"{settings.API_PREFIX}/revision-plan")
def create_or_update_revision_plan(
    req: RevisionPlanRequest, 
    current_user: User = Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    plan_data = generate_adaptive_revision_plan(
        user_id=current_user.id,
        days_remaining=req.days_remaining,
        hours_per_day=req.hours_per_day,
        db=db
    )
    
    existing = db.query(RevisionPlan).filter(RevisionPlan.user_id == current_user.id).first()
    if existing:
        existing.days_remaining = req.days_remaining
        existing.hours_per_day = req.hours_per_day
        existing.plan_data = plan_data
        db.commit()
    else:
        new_plan = RevisionPlan(
            user_id=current_user.id,
            days_remaining=req.days_remaining,
            hours_per_day=req.hours_per_day,
            plan_data=plan_data
        )
        db.add(new_plan)
        db.commit()
        
    return plan_data

@app.get(f"{settings.API_PREFIX}/revision-plan")
def get_revision_plan(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = db.query(RevisionPlan).filter(RevisionPlan.user_id == current_user.id).order_by(RevisionPlan.id.desc()).first()
    if not plan:
        # Default plan with 7 days and 3 hours/day
        return generate_adaptive_revision_plan(user_id=current_user.id, days_remaining=7, hours_per_day=3.0, db=db)
    return plan.plan_data

# ================= GROUNDED AI TUTOR =================
@app.post(f"{settings.API_PREFIX}/tutor/chat")
def tutor_chat(req: TutorChatRequest, current_user: User = Depends(get_current_user)):
    return generate_grounded_answer(user_id=current_user.id, query=req.query)

# ================= PROGRESS HISTORY & DASHBOARD =================
@app.get(f"{settings.API_PREFIX}/progress/history")
def progress_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == current_user.id).order_by(QuizAttempt.created_at.asc()).all()
    
    chart_data = []
    for att in attempts:
        quiz = db.query(Quiz).filter(Quiz.id == att.quiz_id).first()
        chart_data.append({
            "attempt_id": att.id,
            "quiz_title": quiz.title if quiz else "Quiz",
            "topic": quiz.topic if quiz else "General",
            "score": att.score,
            "max_score": att.max_score,
            "accuracy": att.accuracy_percentage,
            "date": att.created_at.strftime("%b %d, %H:%M")
        })
        
    # Get overall gap diagnosis summary
    gap_summary = calculate_gap_report(user_id=current_user.id, db=db)
    
    return {
        "chart_data": chart_data,
        "summary": gap_summary["summary"],
        "weak_topics": [t for t in gap_summary["topics"] if t["status"] == "Weak"],
        "strong_topics": [t for t in gap_summary["topics"] if t["status"] == "Strong"]
    }

