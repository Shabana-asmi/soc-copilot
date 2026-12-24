# ===== ml/retrain_flow.py: Prefect retrain flow (MLflow-il record) =====
from pathlib import Path
import mlflow
import pandas as pd
from prefect import flow, task
from sklearn.metrics import precision_score, recall_score
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parent.parent            # project folder


@task
def load_data():                                         # notebook-ile athe split
    df = pd.read_parquet(ROOT / "data" / "raw" / "UNSW_NB15_testing-set.parquet")
    X = df.drop(columns=["label", "attack_cat"])
    y = df["label"]
    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)


@task
def train(X_train, y_train):                             # puthiya (canary) model
    model = XGBClassifier(enable_categorical=True, n_estimators=200, max_depth=5)
    model.fit(X_train, y_train)
    return model


@task
def evaluate_and_save(model, X_test, y_test):
    pred = model.predict_proba(X_test)[:, 1] >= 0.3      # nammude threshold
    precision = float(precision_score(y_test, pred))
    recall = float(recall_score(y_test, pred))
    mlflow.set_tracking_uri("sqlite:///" + (ROOT / "mlflow.db").as_posix())
    mlflow.set_experiment("soc-copilot")
    with mlflow.start_run(run_name="prefect-retrain"):   # MLflow-il record
        mlflow.log_params({"n_estimators": 200, "max_depth": 5, "threshold": 0.3})
        mlflow.log_metrics({"precision": precision, "recall": recall})
    model.save_model(str(ROOT / "ml" / "xgb_canary.json"))   # pazhaya model thodunnilla
    print(f"precision={precision:.3f} recall={recall:.3f}")


@flow(name="soc-retrain")
def retrain():                                           # 3 tasks kramathil
    X_train, X_test, y_train, y_test = load_data()
    model = train(X_train, y_train)
    evaluate_and_save(model, X_test, y_test)


if __name__ == "__main__":
    retrain()