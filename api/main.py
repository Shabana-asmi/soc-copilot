# ===== api/main.py: the web API around the SOC Copilot pipeline =====
from typing import Literal
import traceback
from fastapi import FastAPI, HTTPException
from prometheus_client import Counter, Histogram, make_asgi_app
from pydantic import BaseModel

from agents import soc_agents as core                      # our pipeline file (loads model, data, LLM once)

app = FastAPI(title="SOC Copilot API", version="1.0")      # the web app object
app.mount("/metrics", make_asgi_app())                     # Prometheus vaayikkunna page

ANALYSES = Counter("soc_analyses", "Analyzed alerts", ["priority"])      # priority ennam
DECISIONS = Counter("soc_decisions", "Human decisions", ["decision"])    # approve/reject ennam
SECONDS = Histogram("soc_analyze_seconds", "Time for one analysis",
                    buckets=(1, 5, 10, 20, 30, 60, 120))                 # ethra samayam eduthu


class Decision(BaseModel):                                 # the shape of data a human decision must have
    decision: Literal["APPROVED", "REJECTED"]              # only these two words are allowed
    analyst: str = "analyst1"                              # who decided (default if not given)
    note: str = ""                                         # optional comment


@app.get("/health")                                        # check that the API is alive
def health():
    return {"status": "ok", "threshold": core.THRESHOLD, "test_rows": len(core.X_test)}


@app.get("/alerts")                                        # list a few alerts, highest score first
def alerts(n: int = 10):
    if not 1 <= n <= 50:
        raise HTTPException(status_code=400, detail="n must be between 1 and 50")
    return core.list_alerts(n)


@app.post("/alerts/{alert_id}/analyze")                    # run Triage -> Investigator -> Responder
def analyze_alert(alert_id: int):
    try:
        with SECONDS.time():                               # samayam alakkum
            result = core.public(core.analyze(alert_id))   # public() hides the true answers
        ANALYSES.labels(result.get("priority", "unknown")).inc()     # count +1
        return result
    except KeyError:
        raise HTTPException(status_code=404, detail="alert not found")
    except Exception as e:                      # LLM or internet problem
        traceback.print_exc()                   # show the full error in the logs
        raise HTTPException(status_code=502, detail=f"analysis failed: {type(e).__name__}")

@app.post("/alerts/{alert_id}/decision")                   # human approves or rejects
def decide_alert(alert_id: int, body: Decision):
    try:
        result = core.public(core.decide(alert_id, body.decision, body.analyst, body.note))
        DECISIONS.labels(body.decision).inc()              # count +1
        return result
    except KeyError:
        raise HTTPException(status_code=409, detail="analyze the alert first")