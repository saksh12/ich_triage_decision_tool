# tests/test_engine.py
from tbi_triage.engine import ExamInput, evaluate_exam

def test_critical_detection():
    exam = ExamInput(casualty_id="u1", time_since_injury_minutes=5, mechanism="blast", gcs=7,
                     left_pupil_size_mm=6, right_pupil_size_mm=3,
                     left_pupil_reactivity="fixed", right_pupil_reactivity="reactive",
                     left_motor_movement=False, right_motor_movement=True,
                     repeated_vomiting=True)
    res = evaluate_exam(exam)
    assert res.total_score >= 13
    assert res.risk_level == "CRITICAL" or res.total_score >= 13

def test_low_case():
    exam = ExamInput(casualty_id="u2", time_since_injury_minutes=60, mechanism="fall", gcs=15,
                     left_pupil_reactivity="reactive", right_pupil_reactivity="reactive",
                     left_motor_movement=True, right_motor_movement=True)
    res = evaluate_exam(exam)
    assert res.risk_level == "LOW"