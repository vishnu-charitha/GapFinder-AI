import uuid
import json
import re
from typing import List, Dict, Any, Optional
from app.vector_store import vector_store
from app.llm import call_llm, clean_json_output, AIError
from app.config import settings

QUIZ_GENERATION_PROMPT = """Generate a diagnostic quiz consisting of 4 questions (3 Multiple Choice Questions and 1 Short Answer Question) based STRICTLY on the provided study material excerpts.

CRITICAL INSTRUCTIONS:
1. ONLY generate questions directly supported by the given excerpts.
2. For each question, cite the exact source: filename, page, and section.
3. For MCQs:
   - Provide 4 options labeled A), B), C), D)
   - Indicate the single correct letter in "answer_key" (e.g., "A", "B", "C", or "D")
   - Provide an in-depth "explanation" explaining why the correct answer is right and why the distractors are wrong, citing the excerpt.
4. For Short Answer:
   - Provide the key conceptual terms expected in "answer_key"
   - Provide a comprehensive rubric "explanation" referencing the excerpt.
5. Set "topic" and "subtopic" to the specified values.

Return ONLY a valid JSON array of objects with this schema:
[
  {
    "id": "q1",
    "type": "mcq",
    "question": "Question text?",
    "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
    "answer_key": "A",
    "explanation": "Detailed explanation citing the source document...",
    "topic": "Topic Name",
    "subtopic": "Subtopic Name",
    "citation": {
      "filename": "document.pdf",
      "page": 1,
      "section": "Section Heading"
    }
  },
  {
    "id": "q4",
    "type": "short_answer",
    "question": "Explain the concept of...",
    "answer_key": "Expected key concepts and terms",
    "explanation": "Detailed concept explanation citing source...",
    "topic": "Topic Name",
    "subtopic": "Subtopic Name",
    "citation": {
      "filename": "document.pdf",
      "page": 1,
      "section": "Section Heading"
    }
  }
]
"""

def generate_diagnostic_quiz(
    user_id: int, 
    topic: str, 
    subtopic: Optional[str] = None
) -> Dict[str, Any]:
    """
    Retrieves user study materials for the topic/subtopic and generates a diagnostic quiz.
    Uses Google Gemini Live when key is provided, or deterministic fallback if unconfigured.
    Returns: {"questions": [...], "mode": "live" | "deterministic", "model": str}
    """
    search_query = f"{topic} {subtopic if subtopic else ''}"
    chunks = vector_store.query_study_materials(user_id=user_id, query=search_query, top_k=4)
    
    if not chunks:
        raise ValueError("No relevant Study Material found. Please upload Study Material documents first.")
        
    context = "\n\n".join([
        f"[SOURCE: {c['filename']}, Page {c['page']}, Section: {c['section'][:40]}...]\n{c['text']}"
        for c in chunks
    ])
    
    prompt = f"""Target Topic: {topic}
Target Subtopic: {subtopic or 'General'}

Study Material Excerpts:
------------------------
{context}
------------------------

{QUIZ_GENERATION_PROMPT}
"""
    
    # Try Live Gemini Generation
    if settings.is_ai_live:
        try:
            llm_res = call_llm(prompt=prompt)
            cleaned = clean_json_output(llm_res["text"])
            quiz_data = json.loads(cleaned)
            if isinstance(quiz_data, list) and len(quiz_data) > 0:
                # Assign fresh unique IDs
                for idx, q in enumerate(quiz_data):
                    q["id"] = f"q_{idx+1}_{uuid.uuid4().hex[:6]}"
                    if "citation" not in q or not q["citation"]:
                        q["citation"] = {
                            "filename": chunks[0]["filename"],
                            "page": chunks[0]["page"],
                            "section": chunks[0]["section"][:40]
                        }
                return {
                    "questions": quiz_data,
                    "mode": "live",
                    "model": settings.GEMINI_MODEL
                }
        except AIError as ae:
            raise ae
        except Exception as parse_err:
            print(f"Warning: Gemini JSON parsing failed ({parse_err}), falling back to deterministic template.")

    # Deterministic Test Mode Fallback (Deterministic Mode Available)
    c = chunks[0]
    fname = c["filename"]
    page = c["page"]
    section = c["section"][:40]
    
    fallback_quiz = [
        {
            "id": f"q_1_{uuid.uuid4().hex[:6]}",
            "type": "mcq",
            "question": f"[Test Mode] According to {fname} (Section: {section}), which of the following statements is accurate regarding {topic}?",
            "options": [
                f"A) {c['text'][:90].strip()}...",
                "B) The concept is fundamentally obsolete and not utilized in modern systems.",
                "C) The mechanism acts inversely without requiring any structural parameters.",
                "D) None of the above conditions apply according to the study material."
            ],
            "answer_key": "A",
            "explanation": f"According to {fname} on page {page} ({section}), the core principle is: {c['text'][:150]}...",
            "topic": topic,
            "subtopic": subtopic or "Core Principles",
            "citation": {"filename": fname, "page": page, "section": section}
        },
        {
            "id": f"q_2_{uuid.uuid4().hex[:6]}",
            "type": "mcq",
            "question": f"[Test Mode] In the context of {subtopic or topic}, what primary functionality is highlighted in the study material?",
            "options": [
                "A) Static data elimination without verification",
                f"B) Structured processing based on: {c['text'][40:120].strip()}...",
                "C) Random non-deterministic execution",
                "D) Completely ungrounded theoretical models"
            ],
            "answer_key": "B",
            "explanation": f"Source document {fname} (Page {page}) emphasizes structured execution over uncontrolled processes.",
            "topic": topic,
            "subtopic": subtopic or "Applications",
            "citation": {"filename": fname, "page": page, "section": section}
        },
        {
            "id": f"q_3_{uuid.uuid4().hex[:6]}",
            "type": "short_answer",
            "question": f"[Test Mode] Explain the core function of {topic} as described in Section '{section}' of {fname}.",
            "answer_key": f"{c['text'][:100]}",
            "explanation": f"Full explanation from {fname}, Page {page}: {c['text'][:200]}...",
            "topic": topic,
            "subtopic": subtopic or "Detailed Analysis",
            "citation": {"filename": fname, "page": page, "section": section}
        }
    ]
    return {
        "questions": fallback_quiz,
        "mode": "deterministic",
        "model": "deterministic"
    }

def evaluate_student_answers(
    stored_questions: List[Dict[str, Any]], 
    student_answers: Dict[str, str]
) -> Dict[str, Any]:
    """
    Evaluates student answers against stored backend answer keys.
    Uses LLM for nuanced short-answer rubric assessment when AI key is available.
    PREVENTS ANSWER KEY LEAKAGE before submission.
    """
    total_questions = len(stored_questions)
    correct_count = 0.0
    evaluations = []
    
    for q in stored_questions:
        qid = q["id"]
        q_type = q.get("type", "mcq")
        user_ans = student_answers.get(qid, "").strip()
        expected = q.get("answer_key", "").strip()
        explanation = q.get("explanation", "")
        citation = q.get("citation", {})
        topic = q.get("topic", "General")
        subtopic = q.get("subtopic", "General")
        
        is_correct = False
        feedback = ""
        
        if q_type == "mcq":
            user_letter = user_ans[:1].upper() if user_ans else ""
            expected_letter = expected[:1].upper()
            if user_letter == expected_letter:
                is_correct = True
                correct_count += 1.0
                feedback = f"Correct! {explanation}"
            else:
                is_correct = False
                feedback = f"Incorrect. You selected '{user_ans}', but the correct answer is '{expected}'. {explanation}"
        else:
            # Short Answer: Try Live AI Grading first if key present
            ai_graded = False
            if settings.is_ai_live and len(user_ans) > 5:
                try:
                    eval_prompt = f"""Evaluate this student's short answer against the reference rubric and source material.
Question: {q['question']}
Reference Answer / Concepts: {expected}
Source Explanation: {explanation}
Student Answer: {user_ans}

Instructions:
Score from 0.0 to 1.0. If student shows sound understanding of key concepts, award >= 0.7.
Return ONLY valid JSON:
{{"score": 1.0, "is_correct": true, "feedback": "Detailed explanation of student's strengths and missing gaps citing reference"}}
"""
                    llm_res = call_llm(prompt=eval_prompt)
                    clean = clean_json_output(llm_res["text"])
                    grade_data = json.loads(clean)
                    is_correct = bool(grade_data.get("is_correct", False))
                    s_val = float(grade_data.get("score", 0.0))
                    correct_count += s_val
                    feedback = grade_data.get("feedback", explanation)
                    ai_graded = True
                except Exception:
                    ai_graded = False
                    
            if not ai_graded:
                # Semantic / keyword overlap rubric
                expected_keywords = [w.lower() for w in re.findall(r'\b\w{4,}\b', expected)]
                user_words = set(re.findall(r'\b\w{4,}\b', user_ans.lower()))
                overlap = [kw for kw in expected_keywords if kw in user_words]
                
                if len(expected_keywords) > 0 and len(overlap) / len(expected_keywords) >= 0.25:
                    is_correct = True
                    correct_count += 1.0
                    feedback = f"Good explanation! Matched core concepts: {', '.join(overlap[:4])}. {explanation}"
                elif len(user_ans) > 20:
                    is_correct = True
                    correct_count += 0.7  # Partial credit
                    feedback = f"Partially correct. {explanation}"
                else:
                    is_correct = False
                    feedback = f"Incomplete or incorrect. Key expected concept: {expected}. {explanation}"
                    
        evaluations.append({
            "question_id": qid,
            "question": q["question"],
            "type": q_type,
            "user_answer": user_ans,
            "correct_answer": expected,
            "is_correct": is_correct,
            "feedback": feedback,
            "topic": topic,
            "subtopic": subtopic,
            "citation": citation
        })
        
    accuracy = round((correct_count / total_questions) * 100, 1) if total_questions > 0 else 0.0
    
    return {
        "score": round(correct_count, 1),
        "max_score": total_questions,
        "accuracy_percentage": accuracy,
        "evaluations": evaluations,
        "mode": "live" if settings.is_ai_live else "deterministic"
    }
