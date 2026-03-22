# tbi_triage/api.py
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from tbi_triage.engine import ExamInput, evaluate_exam
import uvicorn
from fastapi.responses import FileResponse

app = FastAPI(title="TBI Triage MVP")

# Serve the static directory (put index.html in ./static)
app.mount("/static", StaticFiles(directory="static"), name="static")

class ExamRequest(BaseModel):
    casualty_id: str
    time_since_injury_minutes: int
    mechanism: str
    gcs: int
    left_pupil_size_mm: float | None = None
    right_pupil_size_mm: float | None = None
    left_pupil_reactivity: str | None = None
    right_pupil_reactivity: str | None = None
    np_i_left: float | None = None
    np_i_right: float | None = None
    left_motor_movement: bool | None = None
    right_motor_movement: bool | None = None
    hr: int | None = None
    sbp: int | None = None
    spo2: int | None = None
    loss_of_consciousness: bool = False
    repeated_vomiting: bool = False
    seizure: bool = False
    severe_headache: bool = False
    rapid_neuro_decline: bool = False
    confusion_agitation: bool = False
    time_progression: str = "stable"

@app.post("/evaluate")
def evaluate(req: ExamRequest):
    if not (3 <= req.gcs <= 15):
        raise HTTPException(status_code=400, detail="GCS must be 3-15")
    exam = ExamInput(**req.dict())
    result = evaluate_exam(exam)
    display = {
        "HEMORRHAGE_RISK": f"{result.risk_level} ({result.color})",
        "indicators_detected": result.indicators,
        "recommended_actions": result.recommended_actions
    }
    return {"display": display, "burst": result.burst_payload, "trigger_drone": result.trigger_drone, "score": result.total_score}

# root -> serve index.html
@app.get("/", include_in_schema=False)
def read_index():
    return FileResponse("static/index.html")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)