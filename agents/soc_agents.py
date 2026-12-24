# ===== agents/soc_agents.py: the whole SOC Copilot pipeline as one importable file =====
import datetime
import json
import os
from pathlib import Path
from typing import TypedDict

import chromadb
import pandas as pd
import shap
from dotenv import load_dotenv
from groq import Groq
from langgraph.graph import END, StateGraph
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

# ----- 1. Paths and settings -----
ROOT = Path(__file__).resolve().parent.parent          # the project folder (one step above agents/)
load_dotenv(ROOT / ".env")                             # read the secret key from the .env file
MODEL_NAME = "openai/gpt-oss-20b"                      # the chat model we chose from Groq's list
LOG = Path(os.environ.get("AUDIT_LOG", ROOT / "ml" / "audit_log.jsonl"))   # audit log; the path can be set from outside                 # audit log: one line per human decision

GLOSSARY = {                                           # what each column really means
    "proto": "network protocol (tcp, udp or others)",
    "state": "connection status (INT = interrupted/incomplete, FIN = finished normally, CON = connected, REQ = request only, RST = reset, CLO = closed)",
    "service": "service used (http, dns, ftp ...; '-' means none)",
    "ct_dst_sport_ltm": "COUNT of recent connections to the same destination with the same source port (NOT a port number)",
    "ackdat": "TCP handshake time in seconds",
    "synack": "TCP handshake time in seconds",
    "sbytes": "bytes sent by the source",
    "dbytes": "bytes sent by the destination",
    "sload": "source data rate (bits per second)",
    "dload": "destination data rate (bits per second)",
    "smean": "mean packet size sent by the source",
    "dmean": "mean packet size sent by the destination",
    "dur": "connection duration in seconds",
    "rate": "packets per second",
    "spkts": "packets sent by the source",
    "dpkts": "packets sent by the destination",
    "response_body_len": "size of the HTTP response body",
}

# ----- 2. Load data, model, threshold, SHAP, Groq and ChromaDB (once, when the file is imported) -----
df = pd.read_parquet(ROOT / "data" / "raw" / "UNSW_NB15_testing-set.parquet")
y = df["label"]
X = df.drop(columns=["label", "attack_cat"])           # inputs only, never give the answer columns
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

model = XGBClassifier(enable_categorical=True)
model.load_model(str(ROOT / "ml" / "xgb_model.json"))  # the saved model
info = json.loads((ROOT / "ml" / "model_info.json").read_text())
THRESHOLD = info.get("threshold", 0.3)                 # our chosen cutoff
PROBS = model.predict_proba(X_test)[:, 1]              # attack probability for every test row
# puthiya (ithu paste cheyyuka)
explainer = shap.TreeExplainer(model)

# ----- Canary: puthiya model-nu 10% alerts -----
CANARY_PATH = ROOT / "ml" / "xgb_canary.json"
canary = None                                          # file illenkil canary off
if CANARY_PATH.exists():
    canary = XGBClassifier(enable_categorical=True)
    canary.load_model(str(CANARY_PATH))
    CANARY_PROBS = canary.predict_proba(X_test)[:, 1]
    canary_explainer = shap.TreeExplainer(canary)


def pick(alert_id):                                    # ee alert-nu ethu model?
    if canary is not None and alert_id % 10 == 0:      # ID 0-il avasanikkunnava (ekadesham 10%)
        return "canary", CANARY_PROBS, canary_explainer
    return "stable", PROBS, explainer

if "GROQ_API_KEY" not in os.environ:                   # fail early with a clear message
    raise RuntimeError("GROQ_API_KEY not found. Check the .env file in the project folder.")
llm = Groq(api_key=os.environ["GROQ_API_KEY"])
collection = chromadb.PersistentClient(path=str(ROOT / "rag" / "chroma_db")).get_collection("playbooks")

STORE = {}                                             # analysed alerts, so we do not call the LLM twice
PRIVATE_KEYS = ("true_label", "true_type")             # answers we keep only for our own checking


# ----- 3. Alerts -----
def priority_of(p):                                    # Triage rule: High / Medium / Low
    if p >= 0.8:
        return "High"
    return "Medium" if p >= THRESHOLD else "Low"


def list_alerts(n=10):                                 # a small sample of alerts for the dashboard
    ids = X_test.sample(n, random_state=42).index      # n random test rows (always the same ones)
    out = []
    for alert_id in ids:
        version, probs, _ = pick(int(alert_id))        # stable or canary
        p = float(probs[X_test.index.get_loc(alert_id)])
        out.append({"alert_id": int(alert_id), "attack_probability": round(p, 3), "priority": priority_of(p),
                    "model_version": version})
    return sorted(out, key=lambda a: a["attack_probability"], reverse=True)


def make_alert(alert_id):                              # probability + top 3 SHAP reasons for one row
    pos = X_test.index.get_loc(alert_id)               # position of this row (KeyError if it does not exist)
    row = X_test.iloc[[pos]]
    version, probs, exp = pick(int(alert_id))          # stable or canary
    prob = float(probs[pos])
    sv = exp(row)
    contrib = pd.Series(sv.values[0], index=X_test.columns)
    top = contrib.reindex(contrib.abs().sort_values(ascending=False).index)[:3]
    reasons = [
        f"{c} = {row.iloc[0][c]} ({'toward attack' if v > 0 else 'toward normal'}, {v:+.2f})"
        for c, v in top.items()
    ]
    return {
        "alert_id": int(alert_id),
        "model_version": version,
        "attack_probability": round(prob, 3),
        "is_attack": bool(prob >= THRESHOLD),
        "top_reasons": reasons,
        "true_label": int(y_test.iloc[pos]),           # for our checking only, agents must not use it
        "true_type": str(df.loc[alert_id, "attack_cat"]),
    }


def public(alert):                                     # remove the private answers before sending to a user
    return {k: v for k, v in alert.items() if k not in PRIVATE_KEYS}


# ----- 4. The three agents -----
def ask_llm(prompt, temperature=0.0):                  # send a prompt to the LLM, get text back
    r = llm.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        temperature=temperature,
    )
    return r.choices[0].message.content


def triage(alert):                                     # agent 1: rules, no LLM
    return {**alert, "priority": priority_of(alert["attack_probability"])}


def investigator(alert):                               # agent 2: LLM + playbook search
    facts = "\n".join(alert["top_reasons"])
    cols = [r.split(" = ")[0] for r in alert["top_reasons"]]
    glossary = "\n".join(f"- {c}: {GLOSSARY.get(c, 'no description')}" for c in cols)
    desc = ask_llm(
        "Using the glossary, describe in one plain sentence what network behaviour these clues suggest. "
        f"Do not name an attack type.\nGLOSSARY:\n{glossary}\nCLUES:\n{facts}"
    )
    res = collection.query(query_texts=[desc], n_results=3)
    titles = [m["title"] for m in res["metadatas"][0]]
    context = "\n\n".join(f"[Source: playbooks.md - {t}]\n{d}" for t, d in zip(titles, res["documents"][0]))
    analysis = ask_llm(
        "You are a SOC investigator. A model flagged a connection as an attack "
        f"(probability {alert['attack_probability']}).\n"
        f"GLOSSARY:\n{glossary}\nCLUES:\n{facts}\n\nCANDIDATE PLAYBOOKS:\n{context}\n\n"
        "Rules: read the clues with the glossary (a count is never a port number). "
        "You see only 3 clues from a model that cannot name attack types, so your confidence "
        "can only be 'low' or 'medium'. Using ONLY the playbooks, give (a) the most likely attack type, "
        "(b) one second possibility, (c) confidence and why, in 4 sentences. "
        "If no playbook fits, say 'No playbook matches'. Name the sources you used."
    )
    return {**alert, "traffic_description": desc, "investigation": analysis, "sources": titles}


def responder(alert):                                  # agent 3: LLM + playbooks, only suggests
    top2 = alert["sources"][:2]
    got = collection.get(where={"title": {"$in": top2}})
    context = "\n\n".join(got["documents"])
    advice = ask_llm(
        f"Priority: {alert['priority']}. Attack probability: {alert['attack_probability']}.\n"
        f"Investigation:\n{alert['investigation']}\n\nPLAYBOOKS:\n{context}\n\n"
        "You are a SOC responder. The attack type is uncertain. Using ONLY the playbooks, write:\n"
        "1) SAFE NOW: up to 2 actions that help whatever the attack type is.\n"
        "2) IF IT IS <type>: up to 2 actions for each candidate type.\n"
        "3) RISK: one sentence on what could go wrong if we act and the guess is wrong.\n"
        "Only suggest. Never say an action was done. Keep it under 150 words."
    )
    return {**alert, "recommendation": advice, "status": "WAITING_FOR_HUMAN_APPROVAL"}


# ----- 5. The LangGraph flow -----
class AlertState(TypedDict, total=False):              # the shared box every agent reads and writes
    alert: dict


def _build_pipeline():
    g = StateGraph(AlertState)
    g.add_node("triage", lambda s: {"alert": triage(s["alert"])})
    g.add_node("investigate", lambda s: {"alert": investigator(s["alert"])})
    g.add_node("respond", lambda s: {"alert": responder(s["alert"])})
    g.add_node("low", lambda s: {"alert": {**s["alert"], "status": "CLOSED_LOW_PRIORITY"}})
    g.set_entry_point("triage")
    g.add_conditional_edges(
        "triage",
        lambda s: "low" if s["alert"]["priority"] == "Low" else "investigate",
        {"low": "low", "investigate": "investigate"},
    )
    g.add_edge("investigate", "respond")
    g.add_edge("respond", END)
    g.add_edge("low", END)
    return g.compile()


PIPELINE = _build_pipeline()


def analyze(alert_id):                                 # run the whole flow for one alert (cached)
    if alert_id not in STORE:
        STORE[alert_id] = PIPELINE.invoke({"alert": make_alert(alert_id)})["alert"]
    return STORE[alert_id]


# ----- 6. Human decision + audit log -----
def decide(alert_id, decision, analyst="analyst1", note=""):
    if decision not in ("APPROVED", "REJECTED"):
        raise ValueError("decision must be APPROVED or REJECTED")
    alert = STORE.get(alert_id)
    if alert is None:
        raise KeyError("analyze the alert first")
    entry = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "alert_id": alert["alert_id"],
        "priority": alert["priority"],
        "attack_probability": alert["attack_probability"],
        "recommendation": alert.get("recommendation", ""),
        "decision": decision,
        "analyst": analyst,
        "note": note,
    }
    with open(LOG, "a", encoding="utf-8") as f:        # "a" = add to the end, never overwrite
        f.write(json.dumps(entry) + "\n")
    STORE[alert_id] = {**alert, "status": decision}
    return STORE[alert_id]