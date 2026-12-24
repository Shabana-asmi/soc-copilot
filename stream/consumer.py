# ===== stream/consumer.py: Kafka-il ninnu alert eduthu analyze cheyyunnu =====
import json
import time
import requests
from kafka import KafkaConsumer

API = "http://api:8000"


def connect():                                          # Kafka ready aakunnathu vare try cheyyum
    while True:
        try:
            return KafkaConsumer("alerts", bootstrap_servers="kafka:9092",
                                 group_id="soc", auto_offset_reset="earliest",
                                 max_poll_interval_ms=900000,      # slow LLM-nu samayam
                                 max_poll_records=1,               # oru samayam oru alert
                                 value_deserializer=lambda b: json.loads(b))
        except Exception:
            print("waiting for Kafka...", flush=True)
            time.sleep(5)


for msg in connect():                                   # puthiya message varumbol
    alert = msg.value
    if alert["priority"] == "Low":                      # Low alerts vidunnu
        continue
    try:
        r = requests.post(f"{API}/alerts/{alert['alert_id']}/analyze", timeout=180)
        print("analyzed", alert["alert_id"], alert["priority"], r.status_code, flush=True)
    except requests.RequestException as e:
        print("failed", alert["alert_id"], type(e).__name__, flush=True)
    time.sleep(20)                                      # Groq free limit kazhiyathirikkaan