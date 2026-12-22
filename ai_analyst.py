"""
Real Gemini AI Integration for OSPF Hello Protocol & Neighbor Stability
=======================================================================
Uses the official `google-genai` Python SDK (Interactions API, `gemini-4-hydrogen`)
for:
  1. Live Root-Cause Diagnosis & Cisco IOS Remediation Generation
  2. Raw Packet Tracer CLI / Debug Log Analysis
  3. Stateful Multi-Turn Network Engineering Copilot Chat (`previous_interaction_id`)
"""

import json
import os
from typing import Optional
from google import genai

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(BASE_DIR, ".env")
DEFAULT_MODEL = "gemini-4-hydrogen"

SYSTEM_PROMPT = """You are an expert Cisco CCNP/CCIE Network Engineer and OSPF Protocol Specialist (RFC 2328) integrated directly into a real-time AI-Assisted OSPF Hello Protocol & Neighbor Stability Monitoring System connected to Cisco Packet Tracer 8.x.

Your responsibilities:
1. Analyze live OSPF Hello telemetry (inter-arrival delta_t, jitter, dead timer countdown, missed Hellos, ML predicted class & probabilities) and raw Cisco IOS debug/show outputs.
2. Provide concise, accurate, technical root-cause diagnosis grounded in RFC 2328 (Hello/Dead interval matching, Area ID, MTU/DBD negotiation in EXSTART, link flapping, control-plane congestion).
3. Always provide exact, copy-pasteable Cisco IOS remediation commands when a fault is present.
4. Explain how the ML model's classification relates to the underlying OSPF state machine (`DOWN -> INIT -> 2-WAY -> EXSTART -> EXCHANGE -> LOADING -> FULL`).

Format your responses cleanly with short headings and markdown code blocks for Cisco IOS commands. Be direct and technical."""


def _load_env_key() -> str:
    """Loads GEMINI_API_KEY from environment or local .env file."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("GEMINI_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        os.environ["GEMINI_API_KEY"] = val
                        return val
    return ""


def save_api_key(api_key: str) -> None:
    """Persists GEMINI_API_KEY to local .env file and current process env."""
    api_key = api_key.strip()
    os.environ["GEMINI_API_KEY"] = api_key
    lines = []
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r", encoding="utf-8") as f:
            lines = [l for l in f.readlines() if not l.strip().startswith("GEMINI_API_KEY=")]
    lines.append(f"GEMINI_API_KEY={api_key}\n")
    with open(ENV_FILE, "w", encoding="utf-8") as f:
        f.writelines(lines)


class GeminiOSPFAnalyst:
    """Manages live Gemini Interactions API calls and stateful copilot sessions."""

    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model
        self.api_key: str = _load_env_key()
        self.client: Optional[genai.Client] = None
        self.last_chat_interaction_id: Optional[str] = None
        if self.api_key:
            self._init_client()

    def _init_client(self) -> None:
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None

    def set_api_key(self, api_key: str) -> dict:
        self.api_key = api_key.strip()
        save_api_key(self.api_key)
        self.last_chat_interaction_id = None
        self._init_client()
        return self.get_status()

    def get_status(self) -> dict:
        masked = ""
        if self.api_key and len(self.api_key) > 8:
            masked = self.api_key[:4] + "..." + self.api_key[-4:]
        elif self.api_key:
            masked = "****"
        return {
            "configured": bool(self.client and self.api_key),
            "model": self.model,
            "masked_key": masked,
            "has_active_chat_session": self.last_chat_interaction_id is not None,
        }

    def reset_chat(self) -> None:
        self.last_chat_interaction_id = None

    def _ensure_client(self) -> None:
        if not self.client:
            self.api_key = _load_env_key()
            if self.api_key:
                self._init_client()
        if not self.client:
            raise RuntimeError(
                "Gemini API key is not configured. Open the 'Gemini AI Copilot' tab and paste your free Gemini API key (from aistudio.google.com/apikey)."
            )

    def diagnose_neighbor(self, neighbor_snapshot: dict, recent_logs: list) -> dict:
        """Runs a deep Gemini diagnosis on a specific neighbor's live telemetry & ML output."""
        self._ensure_client()
        prompt = (
            "Perform a real-time OSPF Hello Protocol & Neighbor Stability diagnosis for this neighbor.\n\n"
            f"LIVE NEIGHBOR TELEMETRY & ML PREDICTION:\n```json\n{json.dumps(neighbor_snapshot, indent=2)}\n```\n\n"
            f"RECENT TELEMETRY / PACKET TRACER LOGS:\n```\n" + "\n".join(recent_logs[-12:]) + "\n```\n\n"
            "Provide:\n"
            "1. **Root Cause Assessment** (referencing the ML class, delta_t/jitter, and Dead Timer state)\n"
            "2. **OSPF State Machine Impact** (SPF recalculation, LSA flooding, convergence impact)\n"
            "3. **Exact Cisco IOS Remediation Commands** (ready to paste in Packet Tracer CLI)\n"
            "4. **Verification Command** to confirm recovery."
        )
        interaction = self.client.interactions.create(
            model=self.model,
            system_instruction=SYSTEM_PROMPT,
            input=prompt,
            generation_config={"max_output_tokens": 4096},
        )
        return {
            "model": self.model,
            "interaction_id": interaction.id,
            "analysis": interaction.output_text or "No response generated.",
        }

    def analyze_raw_cli(self, raw_cli_text: str, parsed_summary: dict) -> dict:
        """Analyzes raw Cisco Packet Tracer CLI output (show/debug commands) with Gemini."""
        self._ensure_client()
        prompt = (
            "A student captured the following raw Cisco IOS output directly from Cisco Packet Tracer 8.x.\n\n"
            f"RAW PACKET TRACER CLI OUTPUT:\n```\n{raw_cli_text.strip()}\n```\n\n"
            f"EXTRACTED TELEMETRY & ML CLASSIFICATION:\n```json\n{json.dumps(parsed_summary, indent=2)}\n```\n\n"
            "Analyze this Packet Tracer capture:\n"
            "1. Summarize every OSPF neighbor's health and state.\n"
            "2. Identify any mismatches, anomalies, or instability risks.\n"
            "3. Provide exact Cisco IOS commands to fix any detected issue."
        )
        interaction = self.client.interactions.create(
            model=self.model,
            system_instruction=SYSTEM_PROMPT,
            input=prompt,
            generation_config={"max_output_tokens": 4096},
        )
        return {
            "model": self.model,
            "interaction_id": interaction.id,
            "analysis": interaction.output_text or "No response generated.",
        }

    def chat(self, user_message: str, live_network_state: dict) -> dict:
        """Stateful multi-turn Copilot chat grounded in the live OSPF network state."""
        self._ensure_client()
        context_block = (
            f"[LIVE NETWORK SNAPSHOT @ {live_network_state.get('timestamp', 'now')} | "
            f"Mode: {live_network_state.get('ingestion_mode', 'unknown')} | "
            f"Scenario: {live_network_state.get('scenario', 'N/A')}]\n"
            f"Neighbors: {json.dumps(live_network_state.get('neighbors', []), indent=2)}\n\n"
            f"USER QUESTION: {user_message}"
        )

        kwargs = {
            "model": self.model,
            "system_instruction": SYSTEM_PROMPT,
            "input": context_block,
            "generation_config": {"max_output_tokens": 4096},
        }
        if self.last_chat_interaction_id:
            kwargs["previous_interaction_id"] = self.last_chat_interaction_id

        interaction = self.client.interactions.create(**kwargs)
        if getattr(interaction, "status", None) == "completed":
            self.last_chat_interaction_id = interaction.id
        return {
            "model": self.model,
            "interaction_id": interaction.id,
            "reply": interaction.output_text or "No response generated.",
        }
