from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.database import QuizAttempt, TopicMap

def calculate_gap_report(user_id: int, db: Session) -> Dict[str, Any]:
    """
    HIGHEST PRIORITY FEATURE:
    Calculates topic and subtopic accuracy using actual quiz attempts.
    - Weak: below 50% (Red)
    - Medium: 50% to below 80% (Yellow)
    - Strong: 80% or above (Green)
    - Unattempted topics: Not Assessed. If high-weightage, flagged as HIGH PRIORITY.
    - Backed by actual incorrect answers and citations.
    - Priority = (1 - accuracy/100) * exam_weightage. (If unattempted, accuracy=0 -> priority = weightage).
    - Sorts weakest and highest-priority topics first.
    """
    # 1. Fetch latest topic map hierarchy
    topic_map_rec = db.query(TopicMap).filter(TopicMap.user_id == user_id).order_by(TopicMap.id.desc()).first()
    hierarchy = topic_map_rec.hierarchy_data if topic_map_rec and topic_map_rec.hierarchy_data else []
    
    # 2. Fetch all quiz attempts for this user
    attempts = db.query(QuizAttempt).filter(QuizAttempt.user_id == user_id).all()
    
    # Aggregate attempts by topic and subtopic
    # topic_stats: {topic_name: {"total_q": 0, "correct_q": 0, "incorrect_answers": [], "subtopics": {sub: {"total": 0, "correct": 0}}}}
    topic_stats = {}
    
    for att in attempts:
        evals = att.details if isinstance(att.details, list) else []
        for ev in evals:
            t = ev.get("topic", "General")
            sub = ev.get("subtopic", "General")
            is_corr = bool(ev.get("is_correct", False))
            
            if t not in topic_stats:
                topic_stats[t] = {
                    "total_q": 0,
                    "correct_q": 0,
                    "incorrect_answers": [],
                    "subtopics": {}
                }
                
            topic_stats[t]["total_q"] += 1
            if is_corr:
                topic_stats[t]["correct_q"] += 1
            else:
                topic_stats[t]["incorrect_answers"].append({
                    "question": ev.get("question", ""),
                    "user_answer": ev.get("user_answer", ""),
                    "correct_answer": ev.get("correct_answer", ""),
                    "feedback": ev.get("feedback", ""),
                    "citation": ev.get("citation", {})
                })
                
            if sub not in topic_stats[t]["subtopics"]:
                topic_stats[t]["subtopics"][sub] = {"total_q": 0, "correct_q": 0}
            topic_stats[t]["subtopics"][sub]["total_q"] += 1
            if is_corr:
                topic_stats[t]["subtopics"][sub]["correct_q"] += 1

    # Build comprehensive diagnostic diagnosis
    topics_report = []
    
    # If hierarchy exists, iterate through syllabus topics
    known_topics = set()
    for h in hierarchy:
        t_name = h.get("topic", "")
        known_topics.add(t_name)
        weightage = float(h.get("exam_weightage", 15.0))
        stats = topic_stats.get(t_name)
        
        if stats and stats["total_q"] > 0:
            accuracy = round((stats["correct_q"] / stats["total_q"]) * 100, 1)
            attempts_count = stats["total_q"]
            
            if accuracy < 50.0:
                status = "Weak"
                color = "red"
            elif accuracy < 80.0:
                status = "Medium"
                color = "yellow"
            else:
                status = "Strong"
                color = "green"
                
            priority = round((1.0 - (accuracy / 100.0)) * weightage, 2)
            
            # Subtopics breakdown
            subtopic_breakdown = []
            for sub_name in h.get("subtopics", []):
                sub_stat = stats["subtopics"].get(sub_name, {"total_q": 0, "correct_q": 0})
                if sub_stat["total_q"] > 0:
                    sub_acc = round((sub_stat["correct_q"] / sub_stat["total_q"]) * 100, 1)
                    sub_status = "Weak" if sub_acc < 50 else ("Medium" if sub_acc < 80 else "Strong")
                else:
                    sub_acc = None
                    sub_status = "Not Assessed"
                subtopic_breakdown.append({
                    "subtopic": sub_name,
                    "accuracy": sub_acc,
                    "status": sub_status,
                    "attempts": sub_stat["total_q"]
                })
                
            topics_report.append({
                "topic": t_name,
                "status": status,
                "color": color,
                "accuracy": accuracy,
                "attempts": attempts_count,
                "exam_weightage": weightage,
                "priority_score": priority,
                "incorrect_reasons": stats["incorrect_answers"],
                "subtopics_breakdown": subtopic_breakdown,
                "is_assessed": True
            })
        else:
            # Unattempted topic
            priority = round(1.0 * weightage, 2)
            topics_report.append({
                "topic": t_name,
                "status": "Not Assessed",
                "color": "gray" if weightage < 20 else "orange",
                "accuracy": None,
                "attempts": 0,
                "exam_weightage": weightage,
                "priority_score": priority,
                "incorrect_reasons": [],
                "subtopics_breakdown": [{"subtopic": s, "accuracy": None, "status": "Not Assessed", "attempts": 0} for s in h.get("subtopics", [])],
                "is_assessed": False,
                "recommendation": "High exam weightage! Take a diagnostic quiz immediately." if weightage >= 20 else "Unassessed topic."
            })
            
    # Include any tested topics not formally in hierarchy
    for t_name, stats in topic_stats.items():
        if t_name not in known_topics and stats["total_q"] > 0:
            accuracy = round((stats["correct_q"] / stats["total_q"]) * 100, 1)
            status = "Weak" if accuracy < 50 else ("Medium" if accuracy < 80 else "Strong")
            color = "red" if accuracy < 50 else ("yellow" if accuracy < 80 else "green")
            weightage = 15.0
            priority = round((1.0 - (accuracy / 100.0)) * weightage, 2)
            
            topics_report.append({
                "topic": t_name,
                "status": status,
                "color": color,
                "accuracy": accuracy,
                "attempts": stats["total_q"],
                "exam_weightage": weightage,
                "priority_score": priority,
                "incorrect_reasons": stats["incorrect_answers"],
                "subtopics_breakdown": [],
                "is_assessed": True
            })

    # SORTING MANDATE: Sort weakest and highest priority topics FIRST
    # Priority sorting key: assessed weak topics first, then high priority unassessed, then medium, then strong
    def sort_key(item):
        # Return tuple: (status order, negative priority_score)
        order = {"Weak": 0, "Not Assessed": 1, "Medium": 2, "Strong": 3}
        return (order.get(item["status"], 4), -item["priority_score"])
        
    topics_report.sort(key=sort_key)
    
    # Global summary statistics
    total_assessed = sum(1 for t in topics_report if t["is_assessed"])
    weak_count = sum(1 for t in topics_report if t["status"] == "Weak")
    medium_count = sum(1 for t in topics_report if t["status"] == "Medium")
    strong_count = sum(1 for t in topics_report if t["status"] == "Strong")
    unassessed_count = sum(1 for t in topics_report if not t["is_assessed"])
    
    overall_accuracy = None
    assessed_accs = [t["accuracy"] for t in topics_report if t["accuracy"] is not None]
    if assessed_accs:
        overall_accuracy = round(sum(assessed_accs) / len(assessed_accs), 1)

    return {
        "summary": {
            "total_topics": len(topics_report),
            "assessed_topics": total_assessed,
            "weak_topics": weak_count,
            "medium_topics": medium_count,
            "strong_topics": strong_count,
            "unassessed_topics": unassessed_count,
            "overall_accuracy": overall_accuracy,
            "total_attempts": len(attempts)
        },
        "topics": topics_report
    }

