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
- [ ] Threshold tuning
- [ ] RAG
- [ ] Agents
- [ ] API and dashboard
- [ ] Docker, tests, CI/CD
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

## Tech stack
Python, pandas, XGBoost, SHAP, MLflow, scikit-learn. Planned: ChromaDB, LangGraph, FastAPI, Streamlit, Docker, Kafka, Grafana, Prefect, GitHub Actions.

## How to run
1. Clone the repository and create a virtual environment: `python -m venv venv`
2. Activate it: `venv\Scripts\activate`
3. Install libraries: `pip install -r requirements.txt`
4. Put the UNSW-NB15 parquet file in `data/raw`
5. Open `notebooks/01_eda.ipynb` and run all cells

## Limitations
- The model is trained and tested on one public dataset, so real traffic results may be lower.
- The decision threshold is chosen on the test set; a separate validation set would be better.
- Not yet tested on attack types the model has not seen.