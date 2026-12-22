"""
AI-Assisted Analysis of OSPF Hello Protocol & Neighbor Stability
================================================================
Full-Stack Real-Time Active Monitoring Backend (FastAPI + WebSockets)

Integrates:
  1. Trained Machine Learning Models (Random Forest 6-Class + Isolation Forest)
  2. Real Google Gemini AI (`google-genai` SDK, `gemini-4-hydrogen` Interactions API)
  3. Cisco Packet Tracer 8.x Bridge (Network Controller REST API + Live IOS CLI/Debug Parser)
"""

import asyncio
import json
import os
import random
import time
from collections import deque
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ai_analyst import GeminiOSPFAnalyst
from ml_pipeline import OSPFMLPredictor
from pt_bridge import PacketTracerControllerClient, parse_cisco_ospf_output

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(BASE_DIR, "templates", "index.html")
PT_LOG_FILE = os.path.join(BASE_DIR, "pt_live_logs.txt")

app = FastAPI(title="AI-Assisted OSPF Hello Protocol & Neighbor Stability System")


class ActiveOSPFSystem:
    def __init__(self):
        self.ml = OSPFMLPredictor()
        self.gemini = GeminiOSPFAnalyst()
        self.pt_controller = PacketTracerControllerClient()

        self.ingestion_mode = "SIMULATION"  # "SIMULATION" or "PACKET_TRACER"
        self.scenario = "NORMAL"  # NORMAL, JITTER, PACKET_LOSS, TIMER_MISMATCH, MTU_MISMATCH
        self.last_sim_send: Dict[str, float] = {
            "2.2.2.2": time.time(),
            "3.3.3.3": time.time(),
        }
        self.logs: deque = deque(maxlen=40)
        self.pt_file_offset: int = 0
        self._init_pt_log_file()

        self.neighbors: Dict[str, Dict[str, Any]] = {
            "2.2.2.2": self._make_neighbor("2.2.2.2", "10.0.12.2", "GigabitEthernet0/1"),
            "3.3.3.3": self._make_neighbor("3.3.3.3", "10.0.13.2", "GigabitEthernet0/2"),
        }
        self.add_log("System started. Loaded trained Random Forest (98.7% acc) & Isolation Forest models.")

    def _init_pt_log_file(self):
        if not os.path.exists(PT_LOG_FILE):
            with open(PT_LOG_FILE, "w", encoding="utf-8") as f:
                f.write("# Append Cisco Packet Tracer `debug ip ospf hello` or `show ip ospf neighbor` lines here\n")
        self.pt_file_offset = os.path.getsize(PT_LOG_FILE)

    def _make_neighbor(self, rid: str, ip: str, iface: str) -> Dict[str, Any]:
        return {
            "id": rid,
            "ip": ip,
            "interface": iface,
            "hello_interval": 10.0,
            "dead_interval": 40.0,
            "last_hello_time": time.time(),
            "history_deltas": deque([10.0, 10.02, 9.98, 10.01, 9.99], maxlen=30),
            "stability_history": deque([100.0] * 25, maxlen=40),
            "ospf_state": "FULL/BDR" if rid == "2.2.2.2" else "FULL/DR",
            "timer_mismatch": 0,
            "exstart_stuck": 0,
            "flaps": 0,
            "ml_prediction": {
                "predicted_class": "HEALTHY",
                "confidence": 99.0,
                "anomaly_score": 0.05,
                "stability_index": 100.0,
                "class_probabilities": {"HEALTHY": 99.0},
            },
            "last_gemini_diagnosis": None,
        }

    def add_log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{ts}] {msg}")

    def record_hello(
        self,
        rid: str,
        ip: Optional[str] = None,
        iface: Optional[str] = None,
        reported_hello: Optional[float] = None,
        exstart_stuck: bool = False,
        explicit_delta: Optional[float] = None,
    ):
        now = time.time()
        if rid not in self.neighbors:
            self.neighbors[rid] = self._make_neighbor(rid, ip or "192.168.10.x", iface or "Gig0/0/0")
        nbr = self.neighbors[rid]
        if ip and ip != "Unknown":
            nbr["ip"] = ip
        if iface:
            nbr["interface"] = iface

        if explicit_delta is not None:
            delta = max(0.5, explicit_delta)
        else:
            delta = max(0.5, now - nbr["last_hello_time"])
        nbr["history_deltas"].append(delta)
        nbr["last_hello_time"] = now

        if reported_hello is not None and abs(reported_hello - nbr["hello_interval"]) > 0.5:
            nbr["timer_mismatch"] = 1
            nbr["ospf_state"] = "INIT/MISMATCH"
            self.add_log(
                f"ALERT [{rid}]: Hello timer mismatch (Received {reported_hello}s vs Configured {nbr['hello_interval']}s)"
            )
        elif exstart_stuck:
            nbr["timer_mismatch"] = 0
            nbr["exstart_stuck"] = 1
            nbr["ospf_state"] = "EXSTART/BDR"
            self.add_log(f"ALERT [{rid}]: Neighbor stuck in EXSTART (DBD/MTU mismatch suspected)")
        else:
            was_down = "DOWN" in nbr["ospf_state"]
            nbr["timer_mismatch"] = 0
            nbr["exstart_stuck"] = 0
            nbr["ospf_state"] = "FULL/BDR" if rid == "2.2.2.2" else "FULL/DR"
            if was_down:
                nbr["flaps"] += 1
                self.add_log(f"RECOVERY [{rid}]: Adjacency restored to FULL (Flaps: {nbr['flaps']})")
            else:
                self.add_log(f"Hello RX from {rid} ({nbr['interface']}) | delta_t={delta:.2f}s")

    def apply_pt_events(self, events: List[Dict[str, Any]]) -> dict:
        applied = 0
        last_log_ts: Dict[str, float] = {}
        # Check if any neighbor in this batch has a timer_mismatch so we don't overwrite it with earlier hello lines
        for ev in events:
            etype = ev["type"]
            if etype == "hello_received":
                rid = ev["router_id"]
                ts = ev.get("log_ts")
                if ts is not None and rid in last_log_ts and ts > last_log_ts[rid]:
                    exp_delta = ts - last_log_ts[rid]
                else:
                    exp_delta = 10.0
                if ts is not None:
                    last_log_ts[rid] = ts
                self.record_hello(rid, ip=ev.get("ip"), iface=ev.get("interface"), explicit_delta=exp_delta)
                applied += 1
            elif etype == "neighbor_table":
                rid = ev["router_id"]
                if rid not in self.neighbors:
                    self.neighbors[rid] = self._make_neighbor(rid, ev["ip"], ev["interface"])
                nbr = self.neighbors[rid]
                nbr["ip"] = ev["ip"]
                nbr["interface"] = ev["interface"]
                nbr["ospf_state"] = ev["state"]
                dead_rem = ev["dead_remaining"]
                elapsed = max(0.0, nbr["dead_interval"] - dead_rem)
                nbr["last_hello_time"] = time.time() - elapsed
                nbr["exstart_stuck"] = 1 if ("EXSTART" in ev["state"] or "EXCHANGE" in ev["state"]) else 0
                nbr["timer_mismatch"] = 0
                self.add_log(
                    f"PT TABLE [{rid}]: State={ev['state']}, Dead={dead_rem:.0f}s, IF={ev['interface']}"
                )
                applied += 1
            elif etype == "timer_mismatch":
                target_rid = None
                for rid, n in self.neighbors.items():
                    if n["ip"] == ev["ip"]:
                        target_rid = rid
                        break
                target_rid = target_rid or "2.2.2.2"
                self.record_hello(
                    target_rid,
                    ip=ev["ip"],
                    reported_hello=float(ev["received_hello"]),
                    explicit_delta=float(ev["received_hello"]),
                )
                applied += 1
            elif etype == "adj_change":
                rid = ev["router_id"]
                if rid not in self.neighbors:
                    self.neighbors[rid] = self._make_neighbor(rid, "192.168.10.x", ev["interface"])
                nbr = self.neighbors[rid]
                nbr["ospf_state"] = ev["to_state"]
                if "DOWN" in ev["to_state"]:
                    nbr["last_hello_time"] = time.time() - nbr["dead_interval"] - 1.0
                    nbr["flaps"] += 1
                elif "EXSTART" in ev["to_state"]:
                    nbr["exstart_stuck"] = 1
                elif "FULL" in ev["to_state"]:
                    nbr["exstart_stuck"] = 0
                    nbr["timer_mismatch"] = 0
                    nbr["last_hello_time"] = time.time()
                self.add_log(
                    f"PT SYSLOG [{rid}]: {ev['from_state']} -> {ev['to_state']} ({ev['reason']})"
                )
                applied += 1
        return {"events_parsed": len(events), "events_applied": applied, "events": events}

    def poll_pt_log_file(self):
        if not os.path.exists(PT_LOG_FILE):
            return
        size = os.path.getsize(PT_LOG_FILE)
        if size > self.pt_file_offset:
            with open(PT_LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
                f.seek(self.pt_file_offset)
                new_text = f.read()
                self.pt_file_offset = f.tell()
            if new_text.strip():
                events = parse_cisco_ospf_output(new_text)
                if events:
                    self.apply_pt_events(events)

    def tick(self):
        now = time.time()
        self.poll_pt_log_file()

        # Simulation mode drives live Hello traffic for testing/demos
        if self.ingestion_mode == "SIMULATION":
            # Neighbor 2.2.2.2 follows active test scenario
            if self.scenario == "NORMAL":
                if now - self.last_sim_send["2.2.2.2"] >= 10.0 + random.uniform(-0.15, 0.15):
                    self.record_hello("2.2.2.2")
                    self.last_sim_send["2.2.2.2"] = now
            elif self.scenario == "JITTER":
                if now - self.last_sim_send["2.2.2.2"] >= 10.0 + random.uniform(-3.0, 6.0):
                    self.record_hello("2.2.2.2")
                    self.last_sim_send["2.2.2.2"] = now
            elif self.scenario == "PACKET_LOSS":
                # Withhold Hellos so Dead Timer drains in real time!
                pass
            elif self.scenario == "TIMER_MISMATCH":
                if now - self.last_sim_send["2.2.2.2"] >= 5.0:
                    self.record_hello("2.2.2.2", reported_hello=5.0)
                    self.last_sim_send["2.2.2.2"] = now
            elif self.scenario == "MTU_MISMATCH":
                if now - self.last_sim_send["2.2.2.2"] >= 10.0:
                    self.record_hello("2.2.2.2", exstart_stuck=True)
                    self.last_sim_send["2.2.2.2"] = now

            # Reference Neighbor 3.3.3.3 stays healthy
            if now - self.last_sim_send["3.3.3.3"] >= 10.0 + random.uniform(-0.1, 0.1):
                self.record_hello("3.3.3.3")
                self.last_sim_send["3.3.3.3"] = now

        # Run real trained ML inference on every neighbor every tick
        for rid, nbr in self.neighbors.items():
            elapsed = max(0.0, now - nbr["last_hello_time"])
            dead_rem = max(0.0, nbr["dead_interval"] - elapsed)
            dead_ratio = dead_rem / nbr["dead_interval"]
            deltas = list(nbr["history_deltas"])
            jitter = float(np.std(deltas)) if len(deltas) >= 3 else 0.08
            mean_delta = float(np.mean(deltas)) if deltas else 10.0
            eval_delta = elapsed if elapsed > nbr["hello_interval"] + 1.5 else (deltas[-1] if deltas else mean_delta)
            missed = int(elapsed // nbr["hello_interval"])

            if dead_rem <= 0.0 and "DOWN" not in nbr["ospf_state"]:
                nbr["ospf_state"] = "DOWN"
                nbr["flaps"] += 1
                self.add_log(f"CRITICAL [{rid}]: Dead Timer expired (0.0s)! Neighbor transitioned to DOWN.")

            pred = self.ml.predict(
                delta_t=eval_delta,
                jitter=jitter,
                dead_remaining_ratio=dead_ratio,
                missed_hellos=missed,
                timer_mismatch=nbr["timer_mismatch"],
                exstart_stuck=nbr["exstart_stuck"],
                flap_rate_5m=nbr["flaps"],
            )
            nbr["ml_prediction"] = pred
            nbr["stability_history"].append(pred["stability_index"])

    def get_snapshot(self) -> dict:
        now = time.time()
        nbr_list = []
        for rid, nbr in self.neighbors.items():
            elapsed = max(0.0, now - nbr["last_hello_time"])
            dead_rem = max(0.0, nbr["dead_interval"] - elapsed)
            deltas = list(nbr["history_deltas"])
            jitter = float(np.std(deltas)) if len(deltas) >= 3 else 0.08
            nbr_list.append(
                {
                    "id": nbr["id"],
                    "ip": nbr["ip"],
                    "interface": nbr["interface"],
                    "ospf_state": nbr["ospf_state"],
                    "dead_remaining": round(dead_rem, 1),
                    "dead_interval": nbr["dead_interval"],
                    "elapsed": round(elapsed, 1),
                    "last_delta": round(deltas[-1], 2) if deltas else 10.0,
                    "jitter": round(jitter, 3),
                    "missed_hellos": int(elapsed // nbr["hello_interval"]),
                    "flaps": nbr["flaps"],
                    "ml": nbr["ml_prediction"],
                    "stability_history": list(nbr["stability_history"]),
                }
            )
        return {
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "ingestion_mode": self.ingestion_mode,
            "scenario": self.scenario,
            "gemini_status": self.gemini.get_status(),
            "pt_controller": self.pt_controller.get_status(),
            "neighbors": nbr_list,
            "logs": list(self.logs),
        }


system = ActiveOSPFSystem()


# --- Pydantic Request Schemas ---
class ApiKeyRequest(BaseModel):
    api_key: str


class ChatRequest(BaseModel):
    message: str


class PTConnectRequest(BaseModel):
    base_url: str = "http://localhost:58000"
    username: str = "admin"
    password: str = "admin"


class PTLogIngestRequest(BaseModel):
    raw_text: str
    run_gemini: bool = False


class ModeScenarioRequest(BaseModel):
    ingestion_mode: Optional[str] = None
    scenario: Optional[str] = None


# --- HTTP Endpoints ---
@app.get("/")
async def serve_dashboard():
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())


@app.get("/api/status")
async def get_status():
    system.tick()
    return system.get_snapshot()


@app.post("/api/control")
async def set_control(req: ModeScenarioRequest):
    if req.ingestion_mode in ("SIMULATION", "PACKET_TRACER"):
        system.ingestion_mode = req.ingestion_mode
        system.add_log(f"Ingestion mode switched to: {req.ingestion_mode}")
    if req.scenario in ("NORMAL", "JITTER", "PACKET_LOSS", "TIMER_MISMATCH", "MTU_MISMATCH"):
        system.scenario = req.scenario
        system.ingestion_mode = "SIMULATION"
        if req.scenario == "NORMAL":
            # Reset 2.2.2.2 immediately for clean recovery demo
            system.record_hello("2.2.2.2")
            system.last_sim_send["2.2.2.2"] = time.time()
        system.add_log(f"Scenario switched to: {req.scenario}")
    return {"ok": True, "ingestion_mode": system.ingestion_mode, "scenario": system.scenario}


@app.get("/api/ml/metrics")
async def get_ml_metrics():
    return system.ml.metrics


@app.post("/api/ml/retrain")
async def retrain_ml():
    metrics = await asyncio.to_thread(system.ml.reload)
    system.add_log(f"ML models retrained live! Test Accuracy={metrics['accuracy']}%, F1={metrics['weighted_f1']}%")
    return metrics


@app.post("/api/gemini/config")
async def configure_gemini(req: ApiKeyRequest):
    status = system.gemini.set_api_key(req.api_key)
    system.add_log(f"Gemini API key updated (Model: {status['model']}).")
    return status


@app.post("/api/gemini/diagnose/{router_id}")
async def gemini_diagnose(router_id: str):
    snap = system.get_snapshot()
    target = next((n for n in snap["neighbors"] if n["id"] == router_id), None)
    if not target:
        raise HTTPException(status_code=404, detail=f"Neighbor {router_id} not found")
    try:
        res = await asyncio.to_thread(system.gemini.diagnose_neighbor, target, snap["logs"])
        system.neighbors[router_id]["last_gemini_diagnosis"] = res["analysis"]
        system.add_log(f"Gemini AI completed root-cause diagnosis for neighbor {router_id}.")
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/gemini/chat")
async def gemini_chat(req: ChatRequest):
    snap = system.get_snapshot()
    try:
        res = await asyncio.to_thread(system.gemini.chat, req.message, snap)
        return res
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/gemini/chat/reset")
async def gemini_chat_reset():
    system.gemini.reset_chat()
    return {"ok": True}


@app.post("/api/pt/connect")
async def pt_connect(req: PTConnectRequest):
    res = await asyncio.to_thread(
        system.pt_controller.connect, req.base_url, req.username, req.password
    )
    if res["connected"]:
        system.ingestion_mode = "PACKET_TRACER"
        system.add_log(
            f"Connected to Packet Tracer 8.x Network Controller ({res['device_count']} devices found)."
        )
    else:
        system.add_log(f"Packet Tracer Controller connection failed: {res['last_error']}")
    return res


@app.post("/api/pt/ingest-cli")
async def pt_ingest_cli(req: PTLogIngestRequest):
    events = parse_cisco_ospf_output(req.raw_text)
    applied = system.apply_pt_events(events)
    system.tick()
    snap = system.get_snapshot()

    gemini_result = None
    if req.run_gemini:
        try:
            gemini_result = await asyncio.to_thread(
                system.gemini.analyze_raw_cli,
                req.raw_text,
                {"parsed_events": applied, "live_neighbors": snap["neighbors"]},
            )
        except Exception as exc:
            gemini_result = {"error": str(exc)}

    return {
        "parsed": applied,
        "neighbors": snap["neighbors"],
        "gemini": gemini_result,
    }


@app.websocket("/ws")
async def websocket_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            system.tick()
            await websocket.send_text(json.dumps(system.get_snapshot()))
            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        pass


if __name__ == "__main__":
    print("=" * 74)
    print("  AI-Assisted OSPF Hello Protocol & Neighbor Stability System (v2.0)")
    print("  Trained ML (Random Forest + Isolation Forest) + Real Gemini AI + PT 8.x")
    print("  Dashboard URL: http://localhost:8000")
    print("=" * 74)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
