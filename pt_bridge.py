"""
Cisco Packet Tracer 8.x Live Bridge
====================================
Provides two real-world integration paths with Cisco Packet Tracer 8.x:
  1. Packet Tracer 8.x Network Controller REST API (http://localhost:58000/api/v1)
     - Authenticates via POST /api/v1/ticket
     - Polls real managed devices & interfaces from the running PT 8.x topology
  2. Cisco IOS CLI / Syslog & Live Debug Stream Parser
     - Parses `show ip ospf neighbor`, `show ip ospf interface`,
       `debug ip ospf hello`, `debug ip ospf adj`, and `%OSPF-5-ADJCHG`
     - Extracts Router IDs, IP addresses, interfaces, states (FULL, EXSTART, DOWN),
       Dead Timers, and Hello/Dead interval mismatches.
"""

import re
import time
from typing import Any, Dict, List, Optional
import requests


class PacketTracerControllerClient:
    """Connects directly to Cisco Packet Tracer 8.x Network Controller REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:58000",
        username: str = "admin",
        password: str = "admin",
    ):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password
        self.token: Optional[str] = None
        self.connected: bool = False
        self.last_error: str = ""
        self.devices: List[Dict[str, Any]] = []
        self.last_poll: Optional[float] = None

    def connect(
        self,
        base_url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
    ) -> dict:
        if base_url:
            self.base_url = base_url.rstrip("/")
        if username:
            self.username = username
        if password:
            self.password = password

        try:
            resp = requests.post(
                f"{self.base_url}/api/v1/ticket",
                json={"username": self.username, "password": self.password},
                timeout=3.0,
            )
            resp.raise_for_status()
            data = resp.json()
            self.token = (
                data.get("response", {}).get("serviceTicket")
                or data.get("serviceTicket")
                or data.get("token")
            )
            if not self.token:
                raise ValueError("Authenticated, but no serviceTicket returned by Packet Tracer Controller.")
            self.connected = True
            self.last_error = ""
            self.poll_devices()
            return self.get_status()
        except Exception as exc:
            self.connected = False
            self.token = None
            self.last_error = str(exc)
            return self.get_status()

    def poll_devices(self) -> List[Dict[str, Any]]:
        if not (self.connected and self.token):
            return []
        try:
            headers = {"X-Auth-Token": self.token}
            resp = requests.get(
                f"{self.base_url}/api/v1/network-device",
                headers=headers,
                timeout=3.0,
            )
            resp.raise_for_status()
            payload = resp.json()
            raw_devices = payload.get("response", payload if isinstance(payload, list) else [])
            parsed = []
            for d in raw_devices:
                parsed.append(
                    {
                        "hostname": d.get("hostname", d.get("name", "Unknown")),
                        "managementIp": d.get("managementIpAddress", d.get("ip", "N/A")),
                        "type": d.get("type", d.get("family", "Router")),
                        "reachability": d.get("reachabilityStatus", "Reachable"),
                        "upTime": d.get("upTime", "N/A"),
                    }
                )
            self.devices = parsed
            self.last_poll = time.time()
            self.last_error = ""
            return parsed
        except Exception as exc:
            self.last_error = str(exc)
            return self.devices

    def get_status(self) -> dict:
        return {
            "connected": self.connected,
            "base_url": self.base_url,
            "device_count": len(self.devices),
            "devices": self.devices,
            "last_error": self.last_error,
        }


def parse_cisco_ospf_output(raw_text: str) -> List[Dict[str, Any]]:
    """
    Parses real Cisco IOS outputs from Packet Tracer:
      - `show ip ospf neighbor`
      - `debug ip ospf hello`
      - `debug ip ospf adj` / `%OSPF-5-ADJCHG`
      - `show ip ospf interface` (Hello/Dead timers)

    Returns a list of structured telemetry events to apply to the live engine.
    """
    events: List[Dict[str, Any]] = []
    lines = raw_text.splitlines()

    # 1. Parse `show ip ospf neighbor` table rows
    # Example: 2.2.2.2   1   FULL/BDR   00:00:36   192.168.10.2   GigabitEthernet0/0/0
    nbr_row_re = re.compile(
        r"^\s*(\d{1,3}(?:\.\d{1,3}){3})\s+(\d+)\s+([A-Z0-9\-]+(?:\s*/\s*[A-Z\-]+)?)\s+"
        r"(\d{2}:\d{2}:\d{2})\s+(\d{1,3}(?:\.\d{1,3}){3})\s+(\S+)",
        re.IGNORECASE,
    )

    # 2. Parse `debug ip ospf hello`
    # Example: OSPF: Rcv hello from 2.2.2.2 area 0 from GigabitEthernet0/0/0 192.168.10.2
    rcv_hello_re = re.compile(
        r"OSPF:\s*Rcv hello from\s+(\d{1,3}(?:\.\d{1,3}){3})\s+area\s+\S+\s+from\s+(\S+)(?:\s+(\d{1,3}(?:\.\d{1,3}){3}))?",
        re.IGNORECASE,
    )

    # 3. Parse mismatched hello/dead debug messages (with or without comma, as in Packet Tracer)
    # Example PT: Dead R 20 C 40 Hello R 5 C 10 Mask R 255.255.255.252 C 255.255.255.252
    # Example IOS: Dead R 20 C 40, Hello R 5 C 10
    mismatch_ip_re = re.compile(
        r"Mismatched hello parameters from\s+(\d{1,3}(?:\.\d{1,3}){3})", re.IGNORECASE
    )
    mismatch_vals_re = re.compile(
        r"Dead\s+R\s+(\d+)\s+C\s+(\d+),?\s*Hello\s+R\s+(\d+)\s+C\s+(\d+)", re.IGNORECASE
    )

    # Optional Cisco IOS uptime/clock timestamp prefix (e.g. 00:15:35 or 08:12:04.112)
    ts_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?")

    # 4. Parse `%OSPF-5-ADJCHG` syslog transitions
    # Example: %OSPF-5-ADJCHG: Process 1, Nbr 2.2.2.2 on GigabitEthernet0/0/0 from FULL to DOWN, Neighbor Down: Dead timer expired
    adjchg_re = re.compile(
        r"%OSPF-5-ADJCHG:.*Nbr\s+(\d{1,3}(?:\.\d{1,3}){3})\s+on\s+(\S+)\s+from\s+(\S+)\s+to\s+(\S+),?\s*(.*)",
        re.IGNORECASE,
    )

    last_mismatch_ip: Optional[str] = None

    for line in lines:
        m_nbr = nbr_row_re.search(line)
        if m_nbr:
            rid, pri, state, dead_hms, ip_addr, iface = m_nbr.groups()
            h, m, s = [int(x) for x in dead_hms.split(":")]
            dead_sec = h * 3600 + m * 60 + s
            events.append(
                {
                    "type": "neighbor_table",
                    "router_id": rid,
                    "priority": int(pri),
                    "state": state.upper(),
                    "dead_remaining": float(dead_sec),
                    "ip": ip_addr,
                    "interface": iface,
                }
            )
            continue

        m_hello = rcv_hello_re.search(line)
        if m_hello:
            rid, iface, ip_addr = m_hello.groups()
            log_ts = None
            m_ts = ts_re.search(line)
            if m_ts:
                hh, mm, ss, frac = m_ts.groups()
                log_ts = int(hh) * 3600 + int(mm) * 60 + int(ss) + (float("0." + frac) if frac else 0.0)
            events.append(
                {
                    "type": "hello_received",
                    "router_id": rid,
                    "interface": iface,
                    "ip": ip_addr or "Unknown",
                    "log_ts": log_ts,
                }
            )
            continue

        m_mis_ip = mismatch_ip_re.search(line)
        if m_mis_ip:
            last_mismatch_ip = m_mis_ip.group(1)
            continue

        m_mis_vals = mismatch_vals_re.search(line)
        if m_mis_vals:
            dead_r, dead_c, hello_r, hello_c = [int(x) for x in m_mis_vals.groups()]
            events.append(
                {
                    "type": "timer_mismatch",
                    "ip": last_mismatch_ip or "192.168.10.2",
                    "received_hello": hello_r,
                    "configured_hello": hello_c,
                    "received_dead": dead_r,
                    "configured_dead": dead_c,
                }
            )
            continue

        m_adj = adjchg_re.search(line)
        if m_adj:
            rid, iface, from_st, to_st, reason = m_adj.groups()
            events.append(
                {
                    "type": "adj_change",
                    "router_id": rid,
                    "interface": iface,
                    "from_state": from_st.upper(),
                    "to_state": to_st.upper(),
                    "reason": reason.strip(),
                }
            )
            continue

    return events
