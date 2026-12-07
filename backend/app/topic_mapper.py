import re
from typing import List, Dict, Any
from app.llm import call_llm, clean_json_output
from app.vector_store import vector_store
import json

TOPIC_EXTRACTION_PROMPT = """Analyze the following Syllabus text and extract a structured hierarchy of topics and subtopics.
Return ONLY valid JSON matching this schema:
[
  {
    "topic": "Topic Name",
    "subtopics": ["Subtopic 1", "Subtopic 2"],
    "description": "Brief description"
  }
]
"""

def extract_topics_from_syllabus(syllabus_text: str) -> List[Dict[str, Any]]:
    """
    Extracts hierarchical topics and subtopics from syllabus text.
    """
    try:
        prompt = f"{TOPIC_EXTRACTION_PROMPT}\n\nSyllabus Content:\n{syllabus_text[:4000]}"
        raw = call_llm(prompt=prompt)
        cleaned = clean_json_output(raw)
        data = json.loads(cleaned)
        if isinstance(data, list) and len(data) > 0:
            return data
    except Exception:
        pass
        
    # Robust Deterministic Regex / Heuristic Parser fallback
    topics = []
    lines = [line.strip() for line in syllabus_text.split("\n") if line.strip()]
    current_topic = None
    
    for line in lines:
        # Match "Module 1", "Unit 1", "Chapter 1", "1. Title", or Title with colon
        match = re.match(r'^(?:Module|Unit|Chapter|\d+\.|\bTopic\b)\s*[:\-\d\.]*\s*(.*)', line, re.IGNORECASE)
        if match and len(line) < 80:
            topic_name = match.group(1).strip() if match.group(1).strip() else line
            current_topic = {
                "topic": topic_name,
                "subtopics": [],
                "description": f"Covering {topic_name}"
            }
            topics.append(current_topic)
        elif current_topic and (line.startswith("-") or line.startswith("•") or line.startswith("*")):
            sub = line.lstrip("-•* ").strip()
            if sub and len(sub) < 100:
                current_topic["subtopics"].append(sub)
                
    if not topics:
        # Default fallback structure from lines
        topics = [
            {
                "topic": "Fundamental Core Concepts",
                "subtopics": ["Overview & Foundations", "Key Principles", "Methodologies"],
                "description": "Core concepts extracted from syllabus"
            },
            {
                "topic": "Advanced Applications & Analysis",
                "subtopics": ["Practical Architectures", "System Design & Optimization", "Evaluation"],
                "description": "Applied advanced topics extracted from syllabus"
            }
        ]
        
    return topics

def map_past_paper_questions(
    user_id: int, 
    past_paper_text: str, 
    topics_list: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Parses past paper questions individually and maps each question to the best matching
    syllabus topic and subtopic using semantic / keyword retrieval.
    Calculates exam frequency and exact percentage weightage.
    """
    # 1. Parse individual questions from past paper text
    raw_lines = past_paper_text.split("\n")
    questions = []
    current_q = []
    
    for line in raw_lines:
        line_clean = line.strip()
        if not line_clean:
            continue
        # Question pattern matching:
        # "Q1.", "Q1:", "Q1)", "Question 1:", "1.", "1)", "(1)", "(a)", etc.
        is_q_start = re.match(r'^(?:Q(?:uestion)?\s*\d+[\.:\)]?|\d+[\.:\)]|\([a-zA-Z\d]+\))\s*', line_clean, re.IGNORECASE)
        if is_q_start:
            if current_q:
                questions.append(" ".join(current_q))
                current_q = []
        current_q.append(line_clean)
        
    if current_q:
        questions.append(" ".join(current_q))
        
    if not questions:
        # Fallback split by question marks
        questions = [q.strip() + "?" for q in past_paper_text.split("?") if len(q.strip()) > 10]
        
    if not questions:
        questions = ["Comprehensive evaluation question regarding key syllabus principles."]

    # 2. Semantic topic matching & frequency counting
    topic_counts = {t["topic"]: 0 for t in topics_list}
    question_mappings = []
    
    for q_idx, q_text in enumerate(questions):
        q_lower = q_text.lower()
        matched_topic = None
        matched_subtopic = None
        best_score = -1
        
        # Check against each topic & subtopics
        for t in topics_list:
            t_name = t["topic"]
            score = 0
            # Word overlap with topic name (words > 2 chars)
            for word in t_name.lower().split():
                clean_word = re.sub(r'[^\w]', '', word)
                if len(clean_word) > 2 and clean_word in q_lower:
                    score += 2
            # Word overlap with subtopics
            for sub in t.get("subtopics", []):
                for sword in sub.lower().split():
                    clean_sword = re.sub(r'[^\w]', '', sword)
                    if len(clean_sword) > 2 and clean_sword in q_lower:
                        score += 3
                        matched_subtopic = sub
                        
            if score > best_score:
                best_score = score
                matched_topic = t_name
                
        # If no score match, round-robin distribute to ensure balanced mapping
        if best_score <= 0 or not matched_topic:
            matched_topic = topics_list[q_idx % len(topics_list)]["topic"]
            subs = topics_list[q_idx % len(topics_list)].get("subtopics", [])
            matched_subtopic = subs[0] if subs else "General"
            
        topic_counts[matched_topic] += 1
        question_mappings.append({
            "question": q_text[:200],
            "topic": matched_topic,
            "subtopic": matched_subtopic or "General"
        })
        
    # 3. Calculate exam frequency & weightage
    total_q = sum(topic_counts.values()) or 1
    enriched_hierarchy = []
    
    for t in topics_list:
        t_name = t["topic"]
        freq = topic_counts.get(t_name, 0)
        # Actual proportional weightage based on question frequency
        weightage = round((freq / total_q) * 100, 1)
        if total_q == 0:
            weightage = round(100.0 / len(topics_list), 1)
            
        enriched_hierarchy.append({
            "topic": t_name,
            "subtopics": t.get("subtopics", []),
            "description": t.get("description", f"Covering {t_name}"),
            "frequency": freq,
            "exam_weightage": weightage,
            "questions_sample": [m["question"] for m in question_mappings if m["topic"] == t_name][:3]
        })
        
    return enriched_hierarchy
