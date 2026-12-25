
# AI-Powered SOC Copilot

An AI assistant that helps security analysts handle alerts: it detects attacks with machine learning, explains why, looks up security knowledge, and suggests a response. A human analyst approves every action.

## Problem
Security Operations Centers (SOCs) receive thousands of alerts every day and most are false alarms. Analysts cannot check them all, so real attacks can be missed.

## Architecture
```mermaid
flowchart LR
  D[UNSW-NB15] --> M[XGBoost + SHAP]
  M --> API[FastAPI]
  API --> P[Kafka producer] --> K[Kafka] --> C[Consumer] --> API
  API --> AG[Triage - Investigator - Responder]
  PB[(Playbooks in ChromaDB)] --> AG
  AG --> UI[Streamlit: human approval] --> LOG[(Audit log)]
  API --> PR[Prometheus] --> G[Grafana]
  PF[Prefect retrain + MLflow] --> CN[Canary model] --> API
```

## Features
- XGBoost detector with SHAP explanations, MLflow tracking, tuned threshold (0.3)
- RAG over response playbooks, three LangGraph agents, human approval and audit log
- FastAPI, Streamlit, Docker, pytest, GitHub Actions CI
- Kafka alert stream, Prometheus + Grafana monitoring, Prefect retraining, canary model

## Dataset
UNSW-NB15 (testing set, parquet): 82,332 network connections, 36 columns, labelled normal or attack.

## Results so far
| Metric | Value |
|---|---|
| Accuracy | 0.943 |
| Attack precision | 0.97 |
| Attack recall | 0.92 |
| False alarms | 251 of 7,400 normal connections (about 3.4%) |
| Missed attacks | 690 of 9,067 attacks |

Removing the `state` column (the top feature in the importance chart) changed accuracy only from 0.9429 to 0.9423, so the model does not depend on a single column.

<!-- threshold tuning results -->
## Threshold tuning
The default cutoff is 0.5. Lowering it catches more attacks but raises false alarms. We chose **0.3**, because a missed attack costs more than a false alarm.

| Threshold | Precision | Recall | Missed attacks | False alarms |
|---|---|---|---|---|
| 0.2 | 0.874 | 0.980 | 185 | 1278 |
| 0.3 (chosen) | 0.922 | 0.959 | 368 | 734 |
| 0.4 | 0.952 | 0.943 | 513 | 436 |
| 0.5 | 0.971 | 0.924 | 690 | 251 |
| 0.6 | 0.986 | 0.905 | 863 | 115 |

At 0.3, 322 more attacks are caught than at 0.5, at the cost of 483 more false alarms (false-alarm rate about 9.9%).

<!--  RAG section -->
## RAG (security knowledge search)
The Investigator agent looks up response steps in `rag/docs/playbooks.md`: 10 short playbooks, one per attack type (Reconnaissance, DoS, Exploits, Fuzzers, Backdoor, Shellcode, Worms, Analysis, Generic, Brute Force), with MITRE ATT&CK technique IDs. The playbooks were written for this project; technique names and IDs come from attack.mitre.org.

- Each playbook is one chunk, stored in ChromaDB (`rag/chroma_db`).
- A question is matched by meaning, and the LLM (Groq, `openai/gpt-oss-20b`) answers only from the retrieved chunks and names its source.
- If the answer is not in the playbooks, it says "Not found in playbooks".

**Retrieval test:** 10 hand-written questions (without the attack name in the question). Correct playbook ranked first: 10/10; within the top 2: 10/10.

<!-- README: agents section -->
## Agents (LangGraph)
An alert (attack probability + top 3 SHAP reasons) goes through three agents:
1. **Triage** (rules): High (probability 0.8 or more), Medium (0.3 or more), Low (below 0.3). Low alerts stop here with no LLM call.
2. **Investigator** (LLM + RAG): describes the traffic in plain words, searches the playbooks and guesses the attack type, with a confidence of low or medium.
3. **Responder** (LLM + RAG): suggests actions from the playbooks, split into "safe now" and "if it is X". It only suggests and never executes anything.

A human analyst then approves or rejects, and every decision is written to an audit log (`ml/audit_log.jsonl`: time, analyst, decision, note).

## Tech stack
Python, pandas, XGBoost, SHAP, MLflow, scikit-learn, ChromaDB, LangGraph, Groq, FastAPI, Streamlit, Docker, pytest, GitHub Actions, Kafka, Prometheus, Grafana, Prefect.

## How to run
1. Clone the repository. Put the UNSW-NB15 parquet file in `data/raw`.
2. Create `.env` with `GROQ_API_KEY=your_key`.
3. Build `rag/chroma_db` by running `notebooks/02_rag.ipynb`.
4. `docker compose up -d --build`
5. Dashboard http://localhost:8501, API docs http://localhost:8000/docs, Grafana http://localhost:3000

Kafka stream: `docker compose --profile stream up -d --build`

Retrain (canary model): `pip install prefect`, then `python ml/retrain_flow.py`, then rebuild.

### Run tests
`pip install pytest httpx`, then `python -m pytest -v`

## Limitations
- The model is trained and tested on one public dataset, so real traffic results may be lower.

- The decision threshold is chosen on the test set; a separate validation set would be better.

- Not yet tested on attack types the model has not seen.

- The RAG test questions were written by us for our own playbooks, so the 10/10 score is optimistic.

- When the answer is not found, the sources shown are only the nearest chunks, not real sources; a distance cutoff would fix this.

- The Investigator sees only 3 SHAP clues and the model cannot name attack types, so its type guess can be wrong (in our first test the true type was Exploits and it guessed Reconnaissance). A human approves every action.

- The API has no login yet; ports are bound to localhost only.

- `tokenizers` is pinned below 1.0 because 1.0 broke ChromaDB's default embeddings.
- The canary only routes about 10% of alert IDs to the new model; there is no automatic comparison or rollback.

- Kafka runs as a single local broker, for demonstration only.

## Canary model
Retrained with Prefect (200 trees, depth 5): precision 0.927, recall 0.962 at threshold 0.3, compared with 0.922 and 0.959 for the stable model. About 10% of alerts use it.

## Screenshots
![Dashboard](docs/dashboard.png)
![Grafana](docs/grafana.png)