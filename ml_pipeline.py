"""
OSPF Hello Protocol & Neighbor Stability - Real Machine Learning Pipeline
=========================================================================
Generates an RFC 2328-grounded OSPF telemetry dataset, trains and evaluates:
  1. RandomForestClassifier (6-class supervised failure & stability predictor)
  2. IsolationForest (unsupervised timing anomaly detector trained on healthy data)

Saves:
  - data/ospf_dataset.csv
  - models/ospf_rf_classifier.joblib
  - models/ospf_iso_forest.joblib
  - models/metrics.json
"""

import json
import os
from datetime import datetime
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")

FEATURE_COLUMNS = [
    "delta_t",              # Inter-arrival time since last Hello (seconds)
    "jitter",               # Rolling std dev of inter-arrival times (seconds)
    "dead_remaining_ratio", # dead_remaining / dead_interval (0.0 to 1.0)
    "missed_hellos",        # Consecutive missed Hello packets
    "timer_mismatch",       # 1 if advertised Hello/Dead != local expected, else 0
    "exstart_stuck",        # 1 if stuck in EXSTART/EXCHANGE (MTU mismatch), else 0
    "flap_rate_5m",         # Number of state flaps in last 5 minutes
]

CLASS_LABELS = {
    0: "HEALTHY",
    1: "CONGESTION_JITTER",
    2: "PACKET_LOSS_DEGRADING",
    3: "ADJACENCY_DOWN",
    4: "TIMER_MISMATCH",
    5: "MTU_MISMATCH_EXSTART",
}


def generate_ospf_dataset(samples_per_class: int = 450, seed: int = 42) -> pd.DataFrame:
    """
    Generates a realistic RFC 2328 OSPF Hello telemetry dataset across 6 operational states.
    """
    rng = np.random.default_rng(seed)
    rows = []

    # Class 0: HEALTHY (Hello ~10s, low jitter, dead timer 75%-100%, 0 missed)
    for _ in range(samples_per_class):
        delta_t = np.clip(rng.normal(10.0, 0.25), 9.0, 11.2)
        jitter = np.clip(rng.normal(0.12, 0.08), 0.01, 0.45)
        dead_ratio = np.clip(1.0 - (delta_t / 40.0) + rng.normal(0.0, 0.03), 0.72, 1.0)
        rows.append([delta_t, jitter, dead_ratio, 0, 0, 0, 0, 0])

    # Class 1: CONGESTION_JITTER (Hello arrives, but irregular 6s-16s, high jitter)
    for _ in range(samples_per_class):
        delta_t = np.clip(rng.normal(11.8, 2.4), 6.0, 18.5)
        jitter = np.clip(rng.normal(2.2, 0.85), 0.7, 5.5)
        dead_ratio = np.clip(1.0 - (delta_t / 40.0), 0.52, 0.88)
        missed = 1 if delta_t > 14.5 else 0
        flaps = int(rng.choice([0, 0, 1]))
        rows.append([delta_t, jitter, dead_ratio, missed, 0, 0, flaps, 1])

    # Class 2: PACKET_LOSS_DEGRADING (1 to 3 consecutive Hellos missed, dead timer draining)
    for _ in range(samples_per_class):
        missed = int(rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20]))
        delta_t = np.clip(missed * 10.0 + rng.uniform(1.0, 9.5), 11.5, 38.5)
        jitter = np.clip(rng.normal(3.5, 1.2), 1.0, 8.0)
        dead_ratio = np.clip(1.0 - (delta_t / 40.0), 0.04, 0.70)
        flaps = int(rng.choice([0, 1, 2]))
        rows.append([delta_t, jitter, dead_ratio, missed, 0, 0, flaps, 2])

    # Class 3: ADJACENCY_DOWN (Dead timer expired >= 40s, 4+ Hellos missed)
    for _ in range(samples_per_class):
        delta_t = np.clip(rng.uniform(40.0, 90.0), 40.0, 90.0)
        jitter = np.clip(rng.uniform(4.0, 15.0), 4.0, 15.0)
        dead_ratio = 0.0
        missed = int(delta_t // 10)
        flaps = int(rng.integers(1, 6))
        rows.append([delta_t, jitter, dead_ratio, missed, 0, 0, flaps, 3])

    # Class 4: TIMER_MISMATCH (Neighbor sends Hello every 5s or 30s instead of 10s)
    for _ in range(samples_per_class):
        if rng.random() < 0.65:
            delta_t = np.clip(rng.normal(5.0, 0.25), 4.0, 6.0)
        else:
            delta_t = np.clip(rng.normal(30.0, 0.5), 28.0, 32.0)
        jitter = np.clip(rng.normal(0.3, 0.25), 0.02, 1.5)
        dead_ratio = np.clip(rng.uniform(0.0, 0.95), 0.0, 0.95)
        missed = int(rng.choice([0, 1, 2, 4]))
        flaps = int(rng.integers(0, 4))
        rows.append([delta_t, jitter, dead_ratio, missed, 1, 0, flaps, 4])

    # Class 5: MTU_MISMATCH_EXSTART (Hellos arrive normally ~10s, but stuck in EXSTART)
    for _ in range(samples_per_class):
        delta_t = np.clip(rng.normal(10.0, 0.35), 8.5, 11.5)
        jitter = np.clip(rng.normal(0.2, 0.15), 0.02, 0.8)
        dead_ratio = np.clip(rng.uniform(0.70, 0.99), 0.70, 0.99)
        flaps = int(rng.integers(0, 5))
        rows.append([delta_t, jitter, dead_ratio, 0, 0, 1, flaps, 5])

    df = pd.DataFrame(rows, columns=FEATURE_COLUMNS + ["label"])
    df["label_name"] = df["label"].map(CLASS_LABELS)
    return df.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def train_and_evaluate(samples_per_class: int = 450) -> dict:
    """Generates dataset, trains both ML models, evaluates metrics, and persists artifacts."""
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)

    df = generate_ospf_dataset(samples_per_class=samples_per_class)
    dataset_path = os.path.join(DATA_DIR, "ospf_dataset.csv")
    df.to_csv(dataset_path, index=False)

    X = df[FEATURE_COLUMNS]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # 1. Supervised Random Forest Classifier
    rf = RandomForestClassifier(
        n_estimators=150,
        max_depth=12,
        random_state=42,
        class_weight="balanced",
    )
    rf.fit(X_train, y_train)
    y_pred = rf.predict(X_test)

    acc = float(accuracy_score(y_test, y_pred))
    f1 = float(f1_score(y_test, y_pred, average="weighted"))
    cm = confusion_matrix(y_test, y_pred).tolist()
    report = classification_report(
        y_test,
        y_pred,
        target_names=[CLASS_LABELS[i] for i in range(len(CLASS_LABELS))],
        output_dict=True,
    )

    # 2. Unsupervised Isolation Forest (trained strictly on HEALTHY traffic)
    X_healthy = df[df["label"] == 0][["delta_t", "jitter", "dead_remaining_ratio"]]
    iso = IsolationForest(
        n_estimators=120,
        contamination=0.05,
        random_state=42,
    )
    iso.fit(X_healthy)

    # Save trained models
    joblib.dump(rf, os.path.join(MODELS_DIR, "ospf_rf_classifier.joblib"))
    joblib.dump(iso, os.path.join(MODELS_DIR, "ospf_iso_forest.joblib"))

    feature_importances = {
        col: round(float(imp), 4)
        for col, imp in zip(FEATURE_COLUMNS, rf.feature_importances_)
    }

    metrics = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "accuracy": round(acc * 100.0, 2),
        "weighted_f1": round(f1 * 100.0, 2),
        "classes": [CLASS_LABELS[i] for i in range(len(CLASS_LABELS))],
        "confusion_matrix": cm,
        "feature_importances": feature_importances,
        "per_class_metrics": {
            CLASS_LABELS[i]: {
                "precision": round(report[CLASS_LABELS[i]]["precision"] * 100.0, 2),
                "recall": round(report[CLASS_LABELS[i]]["recall"] * 100.0, 2),
                "f1": round(report[CLASS_LABELS[i]]["f1-score"] * 100.0, 2),
            }
            for i in range(len(CLASS_LABELS))
        },
    }

    with open(os.path.join(MODELS_DIR, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


class OSPFMLPredictor:
    """Runtime inference wrapper that loads persisted ML models and predicts live stability."""

    def __init__(self):
        rf_path = os.path.join(MODELS_DIR, "ospf_rf_classifier.joblib")
        iso_path = os.path.join(MODELS_DIR, "ospf_iso_forest.joblib")
        metrics_path = os.path.join(MODELS_DIR, "metrics.json")

        if not (os.path.exists(rf_path) and os.path.exists(iso_path)):
            self.metrics = train_and_evaluate()
        else:
            with open(metrics_path, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)

        self.rf: RandomForestClassifier = joblib.load(rf_path)
        self.iso: IsolationForest = joblib.load(iso_path)

    def reload(self):
        self.metrics = train_and_evaluate()
        self.rf = joblib.load(os.path.join(MODELS_DIR, "ospf_rf_classifier.joblib"))
        self.iso = joblib.load(os.path.join(MODELS_DIR, "ospf_iso_forest.joblib"))
        return self.metrics

    def predict(
        self,
        delta_t: float,
        jitter: float,
        dead_remaining_ratio: float,
        missed_hellos: int,
        timer_mismatch: int = 0,
        exstart_stuck: int = 0,
        flap_rate_5m: int = 0,
    ) -> dict:
        row_df = pd.DataFrame(
            [
                [
                    delta_t,
                    jitter,
                    dead_remaining_ratio,
                    missed_hellos,
                    timer_mismatch,
                    exstart_stuck,
                    flap_rate_5m,
                ]
            ],
            columns=FEATURE_COLUMNS,
        )

        pred_idx = int(self.rf.predict(row_df)[0])
        proba = self.rf.predict_proba(row_df)[0]
        pred_label = CLASS_LABELS[pred_idx]
        confidence = round(float(proba[pred_idx]) * 100.0, 1)

        # Unsupervised anomaly score (0.0 = very normal, 1.0 = severe anomaly)
        iso_df = pd.DataFrame(
            [[delta_t, jitter, dead_remaining_ratio]],
            columns=["delta_t", "jitter", "dead_remaining_ratio"],
        )
        raw_iso = float(self.iso.decision_function(iso_df)[0])
        anomaly_score = round(float(np.clip(1.0 - (raw_iso + 0.25) / 0.50, 0.0, 1.0)), 2)

        # Composite Neighbor Stability Index (NSI 0-100%)
        healthy_prob = float(proba[0])
        nsi = 100.0 * healthy_prob * (1.0 - 0.35 * anomaly_score)
        if pred_label == "ADJACENCY_DOWN":
            nsi = 0.0
        elif pred_label in ("TIMER_MISMATCH", "MTU_MISMATCH_EXSTART"):
            nsi = min(nsi, 25.0)
        nsi = round(float(np.clip(nsi, 0.0, 100.0)), 1)

        return {
            "predicted_class": pred_label,
            "confidence": confidence,
            "anomaly_score": anomaly_score,
            "stability_index": nsi,
            "class_probabilities": {
                CLASS_LABELS[i]: round(float(proba[i]) * 100.0, 1)
                for i in range(len(CLASS_LABELS))
            },
        }


if __name__ == "__main__":
    print("Training OSPF Hello Protocol ML models...")
    res = train_and_evaluate()
    print(f"Dataset size : {res['dataset_size']} samples")
    print(f"Test Accuracy: {res['accuracy']}%")
    print(f"Weighted F1  : {res['weighted_f1']}%")
    print("Feature Importances:", res["feature_importances"])
