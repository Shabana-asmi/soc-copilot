<!-- README.md: project introduction, results and plan -->
# AI-Powered SOC Copilot

An AI assistant that helps security analysts handle alerts: it detects attacks with machine learning, explains why, looks up security knowledge, and suggests a response. A human analyst approves every action.

## Problem
Security Operations Centers (SOCs) receive thousands of alerts every day and most are false alarms. Analysts cannot check them all, so real attacks can be missed.

## Solution (planned architecture)
1. **ML detector:** XGBoost model trained on network traffic, explained with SHAP
2. **RAG:** searches MITRE ATT&CK and response playbooks, with sources
3. **Agents (LangGraph):** Triage, Investigator and Responder agents, with human approval and an audit log
4. **Serving:** FastAPI backend, Streamlit dashboard, Docker
5. **Production tools:** Kafka, Grafana, Prefect, canary rollout, CI/CD

## Progress
- [x] Data exploration (EDA)
- [x] XGBoost detector
- [x] SHAP explanations
- [x] Experiment tracking with MLflow
- [x] Model saved for the API
- [x] Threshold tuning
- [x] RAG
- [X] Agents
- [X] API and dashboard
- [X] Docker, tests, CI/CD
- [ ] Kafka, Grafana, Prefect, canary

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
Python, pandas, XGBoost, SHAP, MLflow, scikit-learn, ChromaDB, LangGraph, Groq, FastAPI, Streamlit, Docker, pytest. Planned: Kafka, Grafana, Prefect, GitHub Actions.

## How to run
1. Clone the repository and create a virtual environment: `python -m venv venv`
2. Activate it: `venv\Scripts\activate`
3. Install libraries: `pip install -r requirements.txt`
4. Put the UNSW-NB15 parquet file in `data/raw`
5. Open `notebooks/01_eda.ipynb` and run all cells
### Run with Docker
1. Create a `.env` file with `GROQ_API_KEY=your_key`
2. Make sure the dataset is in `data/raw`, and the trained model (`ml`) and `rag/chroma_db` exist
3. Run `docker compose up --build`
4. Dashboard: http://localhost:8501, API docs: http://localhost:8000/docs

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
## Canary model
Retrained with Prefect (200 trees, depth 5): precision 0.927, recall 0.962 at threshold 0.3, compared with 0.922 and 0.959 for the stable model. About 10% of alerts use it.

## Screenshots
![Dashboard](docs/dashboard.png)
![Grafana](docs/grafana.png)
