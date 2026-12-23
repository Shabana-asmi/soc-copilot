from fastapi.testclient import TestClient
from api.main import app, core

client = TestClient(app)


def fail_with(error):                    # a fake function that only raises an error
    def fake(*args):
        raise error
    return fake


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_alerts_limit():
    assert client.get("/alerts?n=0").status_code == 400
    assert client.get("/alerts?n=51").status_code == 400


def test_unknown_alert(monkeypatch):
    monkeypatch.setattr(core, "analyze", fail_with(KeyError()))
    assert client.post("/alerts/1/analyze").status_code == 404


def test_llm_failure(monkeypatch):
    monkeypatch.setattr(core, "analyze", fail_with(RuntimeError()))
    assert client.post("/alerts/1/analyze").status_code == 502


def test_decision_before_analyze(monkeypatch):
    monkeypatch.setattr(core, "decide", fail_with(KeyError()))
    body = {"decision": "APPROVED", "analyst": "test", "note": "test"}
    assert client.post("/alerts/1/decision", json=body).status_code == 409