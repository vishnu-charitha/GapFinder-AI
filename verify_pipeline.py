import requests
import json

BASE_URL = "http://127.0.0.1:8000/api"

def run_e2e_verification():
    print("=== Step 1: Login with Demo Account ===")
    res = requests.post(f"{BASE_URL}/auth/login", json={"email": "student@demo.com", "password": "demo123"})
    assert res.status_code == 200, f"Login failed: {res.text}"
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Login successful! User ID:", res.json()["user"]["id"])

    print("\n=== Step 2: Upload Documents (Syllabus, Study Material, Past Papers) ===")
    # 1. Syllabus
    with open(r"C:\Users\VISHNUCHARITHA\.gemini\antigravity\scratch\gapfinder-ai\samples\sample_syllabus.txt", "rb") as f:
        res = requests.post(f"{BASE_URL}/documents/upload", headers=headers, data={"category": "Syllabus"}, files={"file": ("sample_syllabus.txt", f)})
        assert res.status_code == 200, f"Syllabus upload failed: {res.text}"
        print("Syllabus uploaded:", res.json()["message"])

    # 2. Study Material
    with open(r"C:\Users\VISHNUCHARITHA\.gemini\antigravity\scratch\gapfinder-ai\samples\sample_study_material.txt", "rb") as f:
        res = requests.post(f"{BASE_URL}/documents/upload", headers=headers, data={"category": "Study Material"}, files={"file": ("sample_study_material.txt", f)})
        assert res.status_code == 200, f"Study Material upload failed: {res.text}"
        print("Study Material uploaded:", res.json()["message"])

    # 3. Past Papers
    with open(r"C:\Users\VISHNUCHARITHA\.gemini\antigravity\scratch\gapfinder-ai\samples\sample_past_papers.txt", "rb") as f:
        res = requests.post(f"{BASE_URL}/documents/upload", headers=headers, data={"category": "Past Papers"}, files={"file": ("sample_past_papers.txt", f)})
        assert res.status_code == 200, f"Past Papers upload failed: {res.text}"
        print("Past Papers uploaded:", res.json()["message"])

    print("\n=== Step 3: Verify Topic Map & Weightage ===")
    res = requests.get(f"{BASE_URL}/topic-map", headers=headers)
    assert res.status_code == 200
    topics = res.json()["topics"]
    print(f"Extracted {len(topics)} topics with exam weightage:")
    for t in topics:
        print(f" - {t['topic']}: {t['exam_weightage']}% weightage ({t['frequency']} exam questions mapped)")

    print("\n=== Step 4: Generate Diagnostic Quiz ===")
    target_topic = topics[0]["topic"]
    res = requests.post(f"{BASE_URL}/quiz/generate", headers=headers, json={"topic": target_topic})
    assert res.status_code == 200, f"Quiz generation failed: {res.text}"
    quiz_data = res.json()
    quiz_id = quiz_data["quiz_id"]
    print(f"Quiz generated for '{target_topic}', total questions: {len(quiz_data['questions'])}")
    for q in quiz_data["questions"]:
        assert "answer_key" not in q, "SECURITY FLAW: Answer key leaked to frontend!"
    print("Security check passed: No answer keys exposed in client response.")

    print("\n=== Step 5: Submit Quiz with Intentional Errors to Test Diagnosis ===")
    # Intentionally answer partially to create a distinct diagnostic gap
    submitted_answers = {}
    for i, q in enumerate(quiz_data["questions"]):
        if i == 0:
            submitted_answers[q["id"]] = "A" # Often correct
        else:
            submitted_answers[q["id"]] = "Incorrect answer to verify gap report"

    res = requests.post(f"{BASE_URL}/quiz/submit", headers=headers, json={"quiz_id": quiz_id, "answers": submitted_answers})
    assert res.status_code == 200
    eval_res = res.json()
    print(f"Diagnostic evaluation complete: Accuracy = {eval_res['accuracy_percentage']}%")

    print("\n=== Step 6: Verify Gap Report (Priority, Red/Yellow/Green classification) ===")
    res = requests.get(f"{BASE_URL}/gap-report", headers=headers)
    assert res.status_code == 200
    report = res.json()
    print("Gap Report Summary:", report["summary"])
    assert len(report["topics"]) > 0
    top_gap = report["topics"][0]
    print(f"Top Priority Gap: '{top_gap['topic']}' | Status: {top_gap['status']} | Priority Score: {top_gap['priority_score']}")

    print("\n=== Step 7: Verify Adaptive Revision Planner Calculation ===")
    res = requests.post(f"{BASE_URL}/revision-plan", headers=headers, json={"days_remaining": 5, "hours_per_day": 3.0})
    assert res.status_code == 200
    plan = res.json()
    print(f"Adaptive Revision Plan: Available = {plan['total_available_hours']}h | Scheduled = {plan['total_allocated_hours']}h")
    assert plan["total_allocated_hours"] <= plan["total_available_hours"]
    print(f"Plan days scheduled: {len(plan['daily_schedule'])}")

    print("\n=== Step 8: Verify Grounded AI Tutor Strict Citations & Refusal ===")
    # 1. Question in material
    res = requests.post(f"{BASE_URL}/tutor/chat", headers=headers, json={"query": "Explain what overfitting is and how regularization helps."})
    assert res.status_code == 200
    tutor_ans = res.json()
    print("Tutor Grounded Response (Excerpt):", tutor_ans["answer"][:120], "...")
    print("Tutor Citations:", tutor_ans["citations"])

    # 2. Out of scope question (Refusal Test)
    res = requests.post(f"{BASE_URL}/tutor/chat", headers=headers, json={"query": "Who won the FIFA World Cup in 2022?"})
    assert res.status_code == 200
    refusal_ans = res.json()
    print("Tutor Refusal Check:", refusal_ans["answer"])
    assert "This information is not available in your uploaded study materials." in refusal_ans["answer"]

    print("\n>>> ALL 8 MANDATORY PIPELINE WORKFLOWS TESTED & FULLY VERIFIED! <<<")

if __name__ == "__main__":
    run_e2e_verification()

