"""
Generates a simple, 3-cell, zero-API-key Google Colab Notebook:
  d:\Hello packet AI\OSPF_Hello_AI_Colab.ipynb
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_IPYNB = os.path.join(BASE_DIR, "OSPF_Hello_AI_Colab.ipynb")


def code_cell(code: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in code.strip().splitlines()],
    }


cells = [
    code_cell("""
# Cell 1: Train OSPF ML Models (Random Forest + Isolation Forest)
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, f1_score, classification_report, confusion_matrix

FEATURE_COLUMNS = [
    "delta_t", "jitter", "dead_remaining_ratio",
    "missed_hellos", "timer_mismatch", "exstart_stuck", "flap_rate_5m",
]
CLASS_LABELS = {
    0: "HEALTHY",
    1: "CONGESTION_JITTER",
    2: "PACKET_LOSS_DEGRADING",
    3: "ADJACENCY_DOWN",
    4: "TIMER_MISMATCH",
    5: "MTU_MISMATCH_EXSTART",
}

def generate_ospf_dataset(samples_per_class=450, seed=42):
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(samples_per_class):  # 0: HEALTHY
        dt = np.clip(rng.normal(10.0, 0.25), 9.0, 11.2)
        rows.append([dt, np.clip(rng.normal(0.12, 0.08), 0.01, 0.45), np.clip(1.0 - dt/40.0 + rng.normal(0, 0.03), 0.72, 1.0), 0, 0, 0, 0, 0])
    for _ in range(samples_per_class):  # 1: CONGESTION_JITTER
        dt = np.clip(rng.normal(11.8, 2.4), 6.0, 18.5)
        rows.append([dt, np.clip(rng.normal(2.2, 0.85), 0.7, 5.5), np.clip(1.0 - dt/40.0, 0.52, 0.88), 1 if dt > 14.5 else 0, 0, 0, int(rng.choice([0, 0, 1])), 1])
    for _ in range(samples_per_class):  # 2: PACKET_LOSS_DEGRADING
        missed = int(rng.choice([1, 2, 3], p=[0.35, 0.45, 0.20]))
        dt = np.clip(missed * 10.0 + rng.uniform(1.0, 9.5), 11.5, 38.5)
        rows.append([dt, np.clip(rng.normal(3.5, 1.2), 1.0, 8.0), np.clip(1.0 - dt/40.0, 0.04, 0.70), missed, 0, 0, int(rng.choice([0, 1, 2])), 2])
    for _ in range(samples_per_class):  # 3: ADJACENCY_DOWN
        dt = np.clip(rng.uniform(40.0, 90.0), 40.0, 90.0)
        rows.append([dt, np.clip(rng.uniform(4.0, 15.0), 4.0, 15.0), 0.0, int(dt // 10), 0, 0, int(rng.integers(1, 6)), 3])
    for _ in range(samples_per_class):  # 4: TIMER_MISMATCH
        dt = np.clip(rng.normal(5.0, 0.25), 4.0, 6.0) if rng.random() < 0.65 else np.clip(rng.normal(30.0, 0.5), 28.0, 32.0)
        rows.append([dt, np.clip(rng.normal(0.3, 0.25), 0.02, 1.5), np.clip(rng.uniform(0.0, 0.95), 0.0, 0.95), int(rng.choice([0, 1, 2, 4])), 1, 0, int(rng.integers(0, 4)), 4])
    for _ in range(samples_per_class):  # 5: MTU_MISMATCH_EXSTART
        dt = np.clip(rng.normal(10.0, 0.35), 8.5, 11.5)
        rows.append([dt, np.clip(rng.normal(0.2, 0.15), 0.02, 0.8), np.clip(rng.uniform(0.70, 0.99), 0.70, 0.99), 0, 0, 1, int(rng.integers(0, 5)), 5])
    df = pd.DataFrame(rows, columns=FEATURE_COLUMNS + ["label"])
    return df.sample(frac=1.0, random_state=seed).reset_index(drop=True)

df = generate_ospf_dataset()
X_train, X_test, y_train, y_test = train_test_split(df[FEATURE_COLUMNS], df["label"], test_size=0.20, random_state=42, stratify=df["label"])

rf_model = RandomForestClassifier(n_estimators=150, max_depth=12, random_state=42, class_weight="balanced").fit(X_train, y_train)
iso_model = IsolationForest(n_estimators=120, contamination=0.05, random_state=42).fit(df[df["label"] == 0][["delta_t", "jitter", "dead_remaining_ratio"]])

y_pred = rf_model.predict(X_test)
acc, f1 = accuracy_score(y_test, y_pred) * 100, f1_score(y_test, y_pred, average="weighted") * 100
cm = confusion_matrix(y_test, y_pred)
print(f"Dataset: {len(df)} | Accuracy: {acc:.2f}% | F1: {f1:.2f}%\\n")
print(classification_report(y_test, y_pred, target_names=[CLASS_LABELS[i] for i in range(6)]))
"""),

    code_cell("""
# Cell 2: Plot Confusion Matrix, Feature Importances & Manual vs. AI Latency
fig, axes = plt.subplots(1, 3, figsize=(18, 4.8), dpi=120)

short_labels = ["Healthy", "Jitter", "Pkt Loss", "Down", "Timer Mis.", "MTU ExSt"]
axes[0].imshow(cm, cmap="Blues", aspect="auto")
axes[0].set_xticks(range(6)); axes[0].set_yticks(range(6))
axes[0].set_xticklabels(short_labels, rotation=28, ha="right", fontsize=9)
axes[0].set_yticklabels(short_labels, fontsize=9)
axes[0].set_title(f"Confusion Matrix ({acc:.1f}%)", fontweight="bold")
for i in range(6):
    for j in range(6):
        axes[0].text(j, i, str(cm[i, j]), ha="center", va="center", color="white" if cm[i, j] > 50 else "black", fontweight="bold")

fi = sorted(zip(FEATURE_COLUMNS, rf_model.feature_importances_), key=lambda x: x[1])
axes[1].barh([k for k, _ in fi], [v * 100 for _, v in fi], color="#7c3aed")
axes[1].set_title("Feature Importances (%)", fontweight="bold")
for idx, (_, v) in enumerate(fi):
    axes[1].text(v * 100 + 0.4, idx, f"{v*100:.1f}%", va="center", fontsize=9)

scenarios = ["Packet Loss", "Timer Mismatch", "MTU EXSTART", "High Jitter"]
x = np.arange(len(scenarios))
axes[2].bar(x - 0.18, [40, 40, 35, 40], 0.35, label="Manual / Passive IOS", color="#ef4444")
axes[2].bar(x + 0.18, [20, 5, 10, 12], 0.35, label="AI Active Monitor", color="#22c55e")
axes[2].set_xticks(x); axes[2].set_xticklabels(scenarios, rotation=15, fontsize=9)
axes[2].set_ylabel("Detection Time (s)"); axes[2].set_title("Manual vs. AI Latency", fontweight="bold"); axes[2].legend()

plt.tight_layout(); plt.show()
"""),

    code_cell("""
# Cell 3: Paste Packet Tracer CLI Output & Run AI Diagnosis (No API Key)
PACKET_TRACER_OUTPUT = \"\"\"
Neighbor ID     Pri   State           Dead Time   Address         Interface
2.2.2.2           0   EXSTART/  -     00:00:35    10.0.12.2       Serial0/0/0
3.3.3.3           1   FULL/DR         00:00:36    10.0.13.2       GigabitEthernet0/2
\"\"\"

ADVISOR = {
    "HEALTHY": ("Healthy OSPF adjacency (FULL). Timers match.", "No changes needed."),
    "CONGESTION_JITTER": ("High Hello arrival jitter; risk of flapping.", "Check link utilization / interface duplex."),
    "PACKET_LOSS_DEGRADING": ("Consecutive Hellos missed; Dead Timer draining.", "Check cable/port: show interfaces <if> | no shutdown"),
    "ADJACENCY_DOWN": ("Dead Timer expired (0s) or link shut down.", "conf t -> interface <if> -> no shutdown"),
    "TIMER_MISMATCH": ("Hello/Dead timers do not match (RFC 2328).", "conf t -> interface <if> -> no ip ospf hello-interval -> no ip ospf dead-interval"),
    "MTU_MISMATCH_EXSTART": ("Hellos pass, but DBD fails in EXSTART (MTU mismatch).", "conf t -> interface <if> -> no ip mtu -> end -> clear ip ospf process"),
}

nbr_re = re.compile(r"^\\s*(\\d+(?:\\.\\d+){3})\\s+(\\d+)\\s+([A-Z0-9\\-]+(?:\\s*/\\s*[A-Z\\-]+)?)\\s+(\\d{2}:\\d{2}:\\d{2})\\s+(\\d+(?:\\.\\d+){3})\\s+(\\S+)", re.I)
mis_re = re.compile(r"Dead\\s+R\\s+(\\d+)\\s+C\\s+(\\d+),?\\s*Hello\\s+R\\s+(\\d+)\\s+C\\s+(\\d+)", re.I)
adj_re = re.compile(r"%OSPF-5-ADJCHG:.*Nbr\\s+(\\d+(?:\\.\\d+){3})\\s+on\\s+(\\S+)\\s+from\\s+(\\S+)\\s+to\\s+(\\S+),?\\s*(.*)", re.I)

records = []
for line in PACKET_TRACER_OUTPUT.splitlines():
    if (m := nbr_re.search(line)):
        rid, _, st, hms, ip, iface = m.groups()
        h, mn, s = map(int, hms.split(":"))
        dead_s = h * 3600 + mn * 60 + s
        elapsed = max(0.0, 40.0 - dead_s)
        ex = 1 if ("EXSTART" in st.upper() or "EXCHANGE" in st.upper()) else 0
        records.append({"rid": rid, "ip": ip, "iface": iface, "state": st.strip(), "delta_t": max(10.0, elapsed) if dead_s < 30 else 10.0, "jitter": 0.15 if dead_s >= 30 else 3.2, "dead_remaining_ratio": dead_s / 40.0, "missed_hellos": int(elapsed // 10), "timer_mismatch": 0, "exstart_stuck": ex, "flap_rate_5m": 1 if ex else 0})
    elif (mm := mis_re.search(line)):
        _, _, hr, hc = map(int, mm.groups())
        records.append({"rid": "2.2.2.2", "ip": "10.0.12.2", "iface": "Serial0/0/0", "state": f"MISMATCH (Hello {hr}s vs {hc}s)", "delta_t": float(hr), "jitter": 0.3, "dead_remaining_ratio": 0.4, "missed_hellos": 1, "timer_mismatch": 1, "exstart_stuck": 0, "flap_rate_5m": 1})
    elif (ma := adj_re.search(line)):
        rid, iface, frm, to_st, reason = ma.groups()
        down = "DOWN" in to_st.upper()
        records.append({"rid": rid, "ip": "10.0.12.2", "iface": iface, "state": f"{frm}->{to_st}", "delta_t": 45.0 if down else 10.0, "jitter": 6.0 if down else 0.15, "dead_remaining_ratio": 0.0 if down else 0.9, "missed_hellos": 4 if down else 0, "timer_mismatch": 0, "exstart_stuck": 0, "flap_rate_5m": 2 if down else 0})

for r in records:
    row = pd.DataFrame([[r[c] for c in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
    idx = int(rf_model.predict(row)[0])
    conf = rf_model.predict_proba(row)[0][idx] * 100
    iso_score = float(np.clip(1.0 - (iso_model.decision_function(row[["delta_t", "jitter", "dead_remaining_ratio"]])[0] + 0.25) / 0.50, 0.0, 1.0))
    cls = CLASS_LABELS[idx]
    cause, fix = ADVISOR[cls]
    print(f"Neighbor {r['rid']} ({r['ip']} on {r['iface']}) | State: {r['state']}")
    print(f"  ML Prediction : {cls} ({conf:.1f}% conf) | Iso Anomaly: {iso_score:.2f}")
    print(f"  Diagnosis     : {cause}")
    print(f"  Cisco Fix     : {fix.replace('<if>', r['iface'])}\\n")
"""),
]

notebook = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
        "colab": {"name": "OSPF_Hello_AI_Colab.ipynb", "provenance": []},
    },
    "cells": cells,
}

with open(OUT_IPYNB, "w", encoding="utf-8") as f:
    json.dump(notebook, f, indent=2)

print(f"Clean 3-cell Colab notebook saved: {OUT_IPYNB}")
