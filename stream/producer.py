# ===== stream/producer.py: alerts Kafka-ilekku ayakkunnu =====
import json
import time
import requests
from kafka import KafkaProducer

API = "http://api:8000"                                 # Docker-inte ullile API address


def connect():                                          # Kafka ready aakunnathu vare try cheyyum
    while True:
        try:
            return KafkaProducer(bootstrap_servers="kafka:9092",
                                 value_serializer=lambda v: json.dumps(v).encode())
        except Exception:
            print("waiting for Kafka...", flush=True)
            time.sleep(5)


def get_alerts():                                       # API ready aakunnathu vare try cheyyum
    while True:
        try:
            r = requests.get(API + "/alerts", params={"n": 10}, timeout=30)
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            print("waiting for API...", flush=True)
            time.sleep(5)


producer = connect()
for alert in get_alerts():                              # oro alert aayi
    producer.send("alerts", alert)                      # "alerts" topic-ilekku
    producer.flush()                                    # udane ayakkum
    print("sent", alert["alert_id"], flush=True)
    time.sleep(2)                                       # stream pole thonnan gap