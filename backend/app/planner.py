from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.gap_report import calculate_gap_report

def generate_adaptive_revision_plan(
    user_id: int, 
    days_remaining: int, 
    hours_per_day: float, 
    db: Session
) -> Dict[str, Any]:
    """
    ADAPTIVE REVISION PLANNER:
    - Inputs: days_remaining, hours_per_day
    - Calculates total available study hours = days_remaining * hours_per_day.
    - Uses Priority = (1 - accuracy) * exam_weightage.
    - If unattempted, accuracy defaults to 0% (or baseline) -> high priority if weightage is high.
    - Dynamically reduces time spent on mastered (strong >= 80%) topics.
    - Allocates realistic daily study hours distributed across remaining days.
    - NEVER exceeds student's total available hours.
    - Updates dynamically after every quiz attempt.
    """
    if days_remaining <= 0:
        days_remaining = 1
    if hours_per_day <= 0:
        hours_per_day = 1.0
        
    total_available_hours = round(days_remaining * hours_per_day, 1)
    
    # Fetch diagnostic gap report
    report = calculate_gap_report(user_id=user_id, db=db)
    topics = report["topics"]
    
    if not topics:
        # Default placeholder topics if no syllabus or quizzes yet
        return {
            "days_remaining": days_remaining,
            "hours_per_day": hours_per_day,
            "total_available_hours": total_available_hours,
            "total_allocated_hours": 0.0,
            "daily_schedule": [],
            "topic_allocations": [],
            "recommendation": "Upload syllabus and study materials to generate tailored revision schedule."
        }
        
    # Calculate weighted priority sum
    total_priority = sum(max(t["priority_score"], 0.5) for t in topics)
    if total_priority <= 0:
        total_priority = 1.0
        
    topic_allocations = []
    allocated_sum = 0.0
    
    for t in topics:
        p_score = max(t["priority_score"], 0.5)
        # Weight share
        fraction = p_score / total_priority
        # Mastered topics reduction: if strong (>=80%), cap allocated time to a quick review pass (at most 10% of total)
        if t["status"] == "Strong":
            fraction = min(fraction, 0.08)
            
        hours = round(fraction * total_available_hours, 1)
        # Ensure minimum study chunk if weak or high priority
        if (t["status"] in ["Weak", "Not Assessed"] and hours < 0.5 and total_available_hours >= 1.0):
            hours = 0.5
            
        allocated_sum += hours
        topic_allocations.append({
            "topic": t["topic"],
            "status": t["status"],
            "accuracy": t["accuracy"],
            "exam_weightage": t["exam_weightage"],
            "priority_score": t["priority_score"],
            "allocated_hours": hours,
            "target_subtopics": [s["subtopic"] for s in t.get("subtopics_breakdown", []) if s.get("status") in ["Weak", "Not Assessed"]]
        })
        
    # Normalize allocations to strictly never exceed available hours
    current_alloc_sum = sum(a["allocated_hours"] for a in topic_allocations)
    if current_alloc_sum > total_available_hours and current_alloc_sum > 0:
        ratio = total_available_hours / current_alloc_sum
        for a in topic_allocations:
            a["allocated_hours"] = round(a["allocated_hours"] * ratio, 1)
            
    final_allocated = round(sum(a["allocated_hours"] for a in topic_allocations), 1)

    # Distribute topics across the days
    daily_schedule = []
    # Sort topics by highest allocated hours first
    sorted_allocs = sorted(topic_allocations, key=lambda x: x["allocated_hours"], reverse=True)
    
    daily_capacity = hours_per_day
    day_idx = 1
    current_day_tasks = []
    current_day_hours = 0.0
    
    for a in sorted_allocs:
        hrs_left = a["allocated_hours"]
        while hrs_left > 0 and day_idx <= days_remaining:
            available_slot = daily_capacity - current_day_hours
            if available_slot <= 0.2:
                # Move to next day
                daily_schedule.append({
                    "day": day_idx,
                    "target_hours": round(current_day_hours, 1),
                    "sessions": current_day_tasks
                })
                day_idx += 1
                current_day_tasks = []
                current_day_hours = 0.0
                continue
                
            slot_used = min(hrs_left, available_slot)
            current_day_tasks.append({
                "topic": a["topic"],
                "status": a["status"],
                "hours": round(slot_used, 1),
                "focus": f"Master key concepts & resolve quiz gap errors in {a['topic']}" if a["status"] == "Weak" else f"Comprehensive review of {a['topic']}"
            })
            current_day_hours += slot_used
            hrs_left = round(hrs_left - slot_used, 1)
            
    if current_day_tasks and day_idx <= days_remaining:
        daily_schedule.append({
            "day": day_idx,
            "target_hours": round(current_day_hours, 1),
            "sessions": current_day_tasks
        })
        
    # Fill remaining days if any with practice/mock test
    while len(daily_schedule) < days_remaining:
        d = len(daily_schedule) + 1
        daily_schedule.append({
            "day": d,
            "target_hours": daily_capacity,
            "sessions": [{
                "topic": "Comprehensive Retest & Exam Simulation",
                "status": "Review",
                "hours": daily_capacity,
                "focus": "Take diagnostic retests to confirm eliminated gaps."
            }]
        })

    return {
        "days_remaining": days_remaining,
        "hours_per_day": hours_per_day,
        "total_available_hours": total_available_hours,
        "total_allocated_hours": final_allocated,
        "daily_schedule": daily_schedule,
        "topic_allocations": topic_allocations
    }

