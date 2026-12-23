# ===== dashboard/app.py: Streamlit screen for the SOC Copilot =====
import os
import pandas as pd
import requests
import streamlit as st

API = st.sidebar.text_input("API address", os.environ.get("API_URL", "http://127.0.0.1:8000"))   # API_URL decides where the API is   # where the API is running

st.title("SOC Copilot")
st.caption("AI triages alerts and suggests actions. A human makes the final decision.")


def call(method, path, **kwargs):                       # one helper to talk to the API
    try:
        r = requests.request(method, API + path, timeout=120, **kwargs)
        r.raise_for_status()                            # turn 404, 409, 502 ... into errors
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("Cannot reach the API. Is uvicorn running on port 8000?")
    except requests.exceptions.HTTPError as e:
        st.error(f"API error {e.response.status_code}: {e.response.text[:200]}")
    return None


# ----- 1. Alert list -----
if st.button("Load alerts") or "alerts" not in st.session_state:
    data = call("GET", "/alerts", params={"n": 10})
    if data:
        st.session_state["alerts"] = data               # keep it in memory between clicks

alerts = st.session_state.get("alerts", [])
if alerts:
    st.subheader("Alerts (highest score first)")
    st.dataframe(pd.DataFrame(alerts), hide_index=True)
    alert_id = st.selectbox("Pick an alert", [a["alert_id"] for a in alerts])
    if st.button("Analyze with agents"):
        with st.spinner("Triage, Investigator and Responder are working (20-40 seconds)..."):
            res = call("POST", f"/alerts/{alert_id}/analyze")
        if res:
            st.session_state["result"] = res

# ----- 2. Result of the analysis -----
res = st.session_state.get("result")
if res:
    st.divider()
    st.subheader(f"Alert {res['alert_id']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Priority", res["priority"])
    c2.metric("Attack probability", res["attack_probability"])
    c3.metric("Status", res.get("status", ""))

    st.write("**Why the model flagged it (top 3 SHAP reasons)**")
    for reason in res["top_reasons"]:
        st.write("-", reason)

    if "investigation" in res:                          # Low priority alerts skip the LLM agents
        st.write("**Investigation**")
        st.write(res["investigation"])
        st.write("**Suggested response (nothing is executed)**")
        st.write(res["recommendation"])
        st.caption("Playbooks searched (best matches): " + ", ".join(res["sources"]))

    # ----- 3. Human decision -----
    if res.get("status") == "WAITING_FOR_HUMAN_APPROVAL":
        st.write("**Your decision**")
        analyst = st.text_input("Analyst name", "analyst1")
        note = st.text_input("Note (optional)")
        b1, b2 = st.columns(2)
        for label, col in (("APPROVED", b1), ("REJECTED", b2)):
            if col.button(label):
                out = call("POST", f"/alerts/{res['alert_id']}/decision",
                           json={"decision": label, "analyst": analyst, "note": note})
                if out:
                    st.session_state["result"] = out    # show the new status
                    st.rerun()
    elif res.get("status") in ("APPROVED", "REJECTED"):
        st.success(f"Decision recorded: {res['status']} (saved in the audit log)")