# tbi_triage/engine.py
from dataclasses import dataclass
from typing import Dict, List, Any

@dataclass
class ExamInput:
    casualty_id: str
    time_since_injury_minutes: int
    mechanism: str  # blast, blunt, penetrating, fall, unknown
    gcs: int
    left_pupil_size_mm: float = None
    right_pupil_size_mm: float = None
    left_pupil_reactivity: str = None  # reactive / sluggish / fixed / unknown
    right_pupil_reactivity: str = None
    np_i_left: float = None
    np_i_right: float = None
    left_motor_movement: bool = None
    right_motor_movement: bool = None
    hr: int = None
    sbp: int = None
    spo2: int = None
    loss_of_consciousness: bool = False
    repeated_vomiting: bool = False
    seizure: bool = False
    severe_headache: bool = False
    rapid_neuro_decline: bool = False
    confusion_agitation: bool = False
    time_progression: str = "stable"  # stable / worsening / improving

@dataclass
class ScoringResult:
    total_score: int
    risk_level: str
    color: str
    indicators: List[str]
    recommended_actions: List[str]
    burst_payload: Dict[str, Any]
    trigger_drone: bool

WEIGHTS = {
    "gcs_le_8": 5,
    "gcs_9_12": 3,
    "unilateral_fixed_dilated_pupil": 6,
    "pupil_asymmetry": 4,
    "abnormal_npi": 4,
    "motor_asymmetry": 3,
    "rapid_neuro_decline": 5,
    "blast_injury": 2,
    "penetrating_injury": 4,
    "repeated_vomiting": 2,
    "seizure": 3,
    "severe_headache": 1,
    "loss_of_consciousness": 2
}

RISK_BANDS = [
    (0, 4, "LOW", "GREEN"),
    (5, 8, "MODERATE", "YELLOW"),
    (9, 12, "HIGH", "ORANGE"),
    (13, 999, "CRITICAL", "RED")
]

DEFAULT_ACTIONS = {
    "LOW": ["Monitor patient", "Reassess in 30 minutes"],
    "MODERATE": ["Frequent neurological checks", "Prepare escalation and evacuation readiness"],
    "HIGH": ["Prepare airway management", "Request resupply", "Flag for evacuation priority"],
    "CRITICAL": ["Immediate evacuation priority", "Trigger drone resupply (if available)", "Alert command"]
}

def extract_indicators(exam: ExamInput) -> Dict[str, Any]:
    ind = {}
    ind['gcs_le_8'] = exam.gcs <= 8
    ind['gcs_9_12'] = 9 <= exam.gcs <= 12

    if exam.left_pupil_size_mm is not None and exam.right_pupil_size_mm is not None:
        ind['pupil_asymmetry'] = abs(exam.left_pupil_size_mm - exam.right_pupil_size_mm) >= 1.0
    else:
        ind['pupil_asymmetry'] = (exam.left_pupil_reactivity != exam.right_pupil_reactivity) if (exam.left_pupil_reactivity and exam.right_pupil_reactivity) else False

    ind['unilateral_fixed_dilated_pupil'] = (
        ((exam.left_pupil_reactivity == 'fixed' and exam.left_pupil_size_mm is not None and exam.left_pupil_size_mm >= 5) and (exam.right_pupil_reactivity != 'fixed'))
        or
        ((exam.right_pupil_reactivity == 'fixed' and exam.right_pupil_size_mm is not None and exam.right_pupil_size_mm >= 5) and (exam.left_pupil_reactivity != 'fixed'))
    )

    ind['abnormal_npi'] = False
    if exam.np_i_left is not None and exam.np_i_right is not None:
        ind['abnormal_npi'] = (exam.np_i_left < 3) or (exam.np_i_right < 3)
    elif exam.np_i_left is not None:
        ind['abnormal_npi'] = exam.np_i_left < 3
    elif exam.np_i_right is not None:
        ind['abnormal_npi'] = exam.np_i_right < 3

    ind['motor_asymmetry'] = False
    if exam.left_motor_movement is not None and exam.right_motor_movement is not None:
        ind['motor_asymmetry'] = exam.left_motor_movement != exam.right_motor_movement

    ind['blast_injury'] = exam.mechanism.lower() == 'blast'
    ind['penetrating_injury'] = exam.mechanism.lower() == 'penetrating'

    ind['repeated_vomiting'] = exam.repeated_vomiting
    ind['seizure'] = exam.seizure
    ind['severe_headache'] = exam.severe_headache
    ind['loss_of_consciousness'] = exam.loss_of_consciousness
    ind['rapid_neuro_decline'] = exam.rapid_neuro_decline

    return ind

def compute_score(indicators: Dict[str, bool]) -> (int, List[str]):
    total = 0
    hits = []
    for k, w in WEIGHTS.items():
        if indicators.get(k):
            total += w
            hits.append(k)
    return total, hits

def map_score_to_risk(total_score: int):
    for lo, hi, level, color in RISK_BANDS:
        if lo <= total_score <= hi:
            return level, color
    return "UNKNOWN", "GRAY"

def generate_burst(exam: ExamInput, level: str, total_score: int, indicators: Dict[str,bool]) -> Dict[str,Any]:
    payload = {
        "casualty_id": exam.casualty_id,
        "risk_level": level,
        "priority_flag": 1 if level in ("CRITICAL","HIGH") else 0,
        "recommended_kit": "TBI_CRITICAL" if level == "CRITICAL" else ("TBI_HIGH" if level == "HIGH" else "TBI_STANDARD"),
        "mechanism": exam.mechanism,
        "gcs": exam.gcs,
        "pupil_status": "asymmetric" if indicators.get("pupil_asymmetry") else "symmetric",
        "motor_asymmetry": bool(indicators.get("motor_asymmetry")),
        "total_score": total_score
    }
    return payload

def evaluate_exam(exam: ExamInput) -> ScoringResult:
    indicators = extract_indicators(exam)
    total, hits = compute_score(indicators)
    level, color = map_score_to_risk(total)
    actions = DEFAULT_ACTIONS.get(level, ["Monitor and reassess"])

    if level in ("HIGH","CRITICAL"):
        if exam.gcs <= 8 and "Prepare airway management" not in actions:
            actions.insert(0, "Prepare airway management")
    if indicators.get("abnormal_npi"):
        actions.append("Consider pupillometer-guided monitoring")

    trigger_drone = (level == "CRITICAL")
    burst_payload = generate_burst(exam, level, total, indicators)

    friendly = {
        "gcs_le_8": "GCS ≤ 8",
        "gcs_9_12": "GCS 9–12",
        "unilateral_fixed_dilated_pupil": "Unilateral fixed dilated pupil",
        "pupil_asymmetry": "Pupil asymmetry",
        "abnormal_npi": "Abnormal NPi (<3)",
        "motor_asymmetry": "Motor asymmetry",
        "rapid_neuro_decline": "Rapid neurological decline",
        "blast_injury": "Blast mechanism",
        "penetrating_injury": "Penetrating mechanism",
        "repeated_vomiting": "Repeated vomiting",
        "seizure": "Seizure activity",
        "severe_headache": "Severe headache",
        "loss_of_consciousness": "Loss of consciousness"
    }
    detected = [friendly[k] for k in hits if k in friendly]

    return ScoringResult(
        total_score=total,
        risk_level=level,
        color=color,
        indicators=detected,
        recommended_actions=actions,
        burst_payload=burst_payload,
        trigger_drone=trigger_drone
    )