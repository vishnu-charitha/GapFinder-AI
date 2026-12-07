import pytest
from app.topic_mapper import map_past_paper_questions, extract_topics_from_syllabus
from app.quiz_engine import evaluate_student_answers
from app.planner import generate_adaptive_revision_plan
from app.gap_report import calculate_gap_report
from app.database import Base, engine, SessionLocal, User, TopicMap, Quiz, QuizAttempt

def test_topic_extraction_fallback():
    sample_syllabus = """
    Module 1: Machine Learning Foundations
    - Supervised Learning
    - Unsupervised Learning
    - Overfitting and Regularization
    
    Module 2: Neural Networks and Deep Learning
    - Backpropagation Algorithm
    - Activation Functions
    - Convolutional Neural Networks
    """
    topics = extract_topics_from_syllabus(sample_syllabus)
    assert len(topics) >= 2
    assert "Machine Learning" in topics[0]["topic"] or "Module 1" in topics[0]["topic"]

def test_past_paper_mapping_and_weightage():
    sample_topics = [
        {"topic": "Machine Learning Foundations", "subtopics": ["Supervised Learning", "Regularization"]},
        {"topic": "Neural Networks", "subtopics": ["Backpropagation", "CNNs"]}
    ]
    past_paper_text = """
    Q1. Explain Supervised Learning with classification and regression examples.
    Q2. What is Regularization and how does L2 prevent overfitting?
    Q3. Derive the Backpropagation weight update equations in Neural Networks.
    Q4. Compare CNNs and MLPs for computer vision tasks.
    Q5. Discuss Overfitting in Supervised Learning models.
    """
    enriched = map_past_paper_questions(user_id=1, past_paper_text=past_paper_text, topics_list=sample_topics)
    assert len(enriched) == 2
    total_weightage = sum(t["exam_weightage"] for t in enriched)
    assert total_weightage > 90 # Should be around 100%

def test_quiz_evaluation_and_grading():
    stored_questions = [
        {
            "id": "q1",
            "type": "mcq",
            "question": "What is overfitting?",
            "answer_key": "A",
            "explanation": "High variance on unseen data",
            "topic": "Machine Learning Foundations",
            "subtopic": "Regularization",
            "citation": {"filename": "ml.pdf", "page": 1, "section": "Intro"}
        },
        {
            "id": "q2",
            "type": "short_answer",
            "question": "Explain backpropagation.",
            "answer_key": "gradient descent chain rule derivative loss",
            "explanation": "Calculates gradient of loss with chain rule",
            "topic": "Neural Networks",
            "subtopic": "Backpropagation",
            "citation": {"filename": "dl.pdf", "page": 4, "section": "Training"}
        }
    ]
    
    # 1. Student answers q1 correctly, q2 partially/correctly
    user_answers = {
        "q1": "A",
        "q2": "It uses the chain rule to compute gradient descent loss derivatives."
    }
    res = evaluate_student_answers(stored_questions, user_answers)
    assert res["accuracy_percentage"] >= 90.0
    assert res["evaluations"][0]["is_correct"] is True
    
    # 2. Student fails q1
    fail_answers = {
        "q1": "C",
        "q2": "something completely unrelated"
    }
    fail_res = evaluate_student_answers(stored_questions, fail_answers)
    assert fail_res["accuracy_percentage"] < 50.0

def test_adaptive_revision_planner_never_exceeds_availability():
    # Setup test DB in memory
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    test_engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=test_engine)
    TestSession = sessionmaker(bind=test_engine)
    db = TestSession()
    
    u = User(id=99, email="test@test.com", name="Test User", hashed_password="pwd")
    db.add(u)
    
    # Add topic map
    tmap = TopicMap(
        user_id=99,
        course_name="CS101",
        hierarchy_data=[
            {"topic": "Data Structures", "exam_weightage": 40.0, "subtopics": ["Trees", "Graphs"]},
            {"topic": "Algorithms", "exam_weightage": 30.0, "subtopics": ["Sorting", "DP"]},
            {"topic": "Databases", "exam_weightage": 30.0, "subtopics": ["SQL", "Normalization"]}
        ]
    )
    db.add(tmap)
    db.commit()
    
    days = 5
    hrs_per_day = 2.0
    max_allowed = days * hrs_per_day
    
    plan = generate_adaptive_revision_plan(user_id=99, days_remaining=days, hours_per_day=hrs_per_day, db=db)
    
    assert plan["total_available_hours"] == max_allowed
    assert plan["total_allocated_hours"] <= max_allowed
    assert len(plan["daily_schedule"]) <= days
    db.close()

def test_strict_rag_refusal_when_missing():
    from app.rag import generate_grounded_answer
    # Query with non-existent user should strictly return missing refusal and no hallucinations
    res = generate_grounded_answer(user_id=999999, query="What is quantum teleportation?")
    assert res["found"] is False
    assert "This information is not available in your uploaded study materials." in res["answer"]
    assert len(res["citations"]) == 0
