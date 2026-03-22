# tbi_triage/simulate.py
from tbi_triage.engine import ExamInput, evaluate_exam
import json

SIM_CASES = [
    {"casualty_id":"case1","time_since_injury_minutes":10,"mechanism":"blast","gcs":7,
     "left_pupil_size_mm":6,"right_pupil_size_mm":3,"left_pupil_reactivity":"fixed","right_pupil_reactivity":"reactive",
     "left_motor_movement":False,"right_motor_movement":True,"repeated_vomiting":True,"rapid_neuro_decline":True},
    {"casualty_id":"case2","time_since_injury_minutes":20,"mechanism":"blunt","gcs":10,
     "left_pupil_size_mm":3,"right_pupil_size_mm":2,"left_pupil_reactivity":"sluggish","right_pupil_reactivity":"reactive",
     "left_motor_movement":True,"right_motor_movement":False,"severe_headache":True},
    {"casualty_id":"case3","time_since_injury_minutes":60,"mechanism":"fall","gcs":14,
     "left_pupil_size_mm":2.5,"right_pupil_size_mm":2.5,"left_pupil_reactivity":"reactive","right_pupil_reactivity":"reactive",
     "left_motor_movement":True,"right_motor_movement":True},
]

def run_simulation():
    for c in SIM_CASES:
        exam = ExamInput(**c)
        res = evaluate_exam(exam)
        print("Case:", c["casualty_id"], "Score:", res.total_score, "Risk:", res.risk_level)
        print("Indicators:", res.indicators)
        print("Actions:", res.recommended_actions)
        print("Burst:", json.dumps(res.burst_payload))
        print("---")

if __name__ == "__main__":
    run_simulation()