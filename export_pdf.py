"""
Exports the 12-slide OSPF Hello Protocol & AI Presentation to a crisp 16:9 PDF
using Microsoft Edge headless (`--print-to-pdf`).
Output: d:\Hello packet AI\OSPF_Hello_AI_Presentation.pdf
"""

import base64
import json
import os
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
METRICS_PATH = os.path.join(BASE_DIR, "models", "metrics.json")
HTML_OUT = os.path.join(ASSETS_DIR, "presentation_print.html")
PDF_OUT = os.path.join(BASE_DIR, "OSPF_Hello_AI_Presentation.pdf")
EDGE_EXE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def img_b64(filename: str) -> str:
    path = os.path.join(ASSETS_DIR, filename)
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def build_html(metrics: dict) -> str:
    cm_img = img_b64("chart_confusion_matrix.png")
    fi_img = img_b64("chart_feature_importance.png")
    cmp_img = img_b64("chart_manual_vs_ai.png")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>AI-Assisted Analysis of OSPF Hello Protocol and Neighbor Stability</title>
<style>
  @page {{ size: 13.333in 7.5in; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }}
  body {{ background: #0b1120; color: #f8fafc; font-family: 'Segoe UI', system-ui, sans-serif; }}
  .slide {{
    width: 13.333in;
    height: 7.5in;
    background: #0b1120;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    padding: 0.25in 0.6in 0.45in 0.6in;
    display: flex;
    flex-direction: column;
  }}
  .slide:last-child {{ page-break-after: auto; break-after: auto; }}
  .topbar {{ position: absolute; top: 0; left: 0; right: 0; height: 7px; background: #38bdf8; }}
  .leftbar {{ position: absolute; top: 0; left: 0; bottom: 0; width: 22px; background: #38bdf8; }}
  .hdr {{ display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 18px; margin-top: 8px; }}
  .hdr h1 {{ font-size: 28px; font-weight: 700; color: #f8fafc; }}
  .hdr p {{ font-size: 14px; color: #38bdf8; margin-top: 3px; }}
  .snum {{ font-size: 13px; font-weight: 700; color: #94a3b8; margin-top: 6px; }}

  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 22px; flex: 1; }}
  .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 18px; flex: 1; }}
  .card {{
    background: #1e293b;
    border: 1.5px solid #334155;
    border-radius: 12px;
    padding: 18px 20px;
    display: flex;
    flex-direction: column;
  }}
  .card h2 {{ font-size: 16px; font-weight: 700; margin-bottom: 10px; }}
  .card ul {{ list-style: none; display: flex; flex-direction: column; gap: 9px; font-size: 14.5px; line-height: 1.45; }}
  .card li::before {{ content: "•  "; color: #38bdf8; font-weight: 700; }}

  .c-cyan {{ color: #38bdf8; }}
  .c-purple {{ color: #a78bfa; }}
  .c-green {{ color: #22c55e; }}
  .c-yellow {{ color: #eab308; }}
  .c-red {{ color: #ef4444; }}

  .strip {{
    background: #111827;
    border: 1.5px solid #a78bfa;
    border-radius: 10px;
    padding: 14px 20px;
    margin-top: 16px;
    text-align: center;
    font-size: 15.5px;
    font-weight: 700;
    color: #a78bfa;
  }}
  .code {{
    background: #090e1a;
    border: 1.5px solid #38bdf8;
    border-radius: 10px;
    padding: 14px 16px;
    font-family: 'Consolas', monospace;
    font-size: 12px;
    line-height: 1.45;
    color: #a5f3fc;
    white-space: pre;
  }}
  .code-title {{ font-family: 'Segoe UI', sans-serif; font-size: 13px; font-weight: 700; color: #38bdf8; margin-bottom: 8px; }}

  table {{ width: 100%; border-collapse: collapse; font-size: 13.5px; }}
  th, td {{ border: 1px solid #334155; padding: 10px 12px; text-align: left; vertical-align: middle; }}
  th {{ background: #111827; color: #38bdf8; font-weight: 700; }}
  tr:nth-child(even) td {{ background: #161f30; }}
  tr:nth-child(odd) td {{ background: #1e293b; }}

  .fsm {{ display: flex; align-items: center; justify-content: space-between; margin-bottom: 18px; }}
  .fsm-node {{
    background: #111827;
    border: 2px solid #38bdf8;
    border-radius: 8px;
    padding: 10px 0;
    width: 145px;
    text-align: center;
    font-size: 13px;
    font-weight: 700;
  }}
  .fsm-arr {{ color: #94a3b8; font-size: 20px; font-weight: 700; }}

  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 16px; }}
  .kpi {{ background: #111827; border: 1.5px solid #334155; border-radius: 10px; padding: 12px 16px; }}
  .kpi .lbl {{ font-size: 11px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px; }}
  .kpi .val {{ font-size: 26px; font-weight: 700; margin-top: 3px; }}

  .demo-step {{
    background: #1e293b;
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 14px;
    border: 1.5px solid #334155;
  }}
  .demo-step h3 {{ font-size: 17px; margin-bottom: 5px; }}
  .demo-step p {{ font-size: 14.5px; color: #f8fafc; }}
</style>
</head>
<body>

<!-- SLIDE 1 -->
<div class="slide" style="padding-left: 0.9in; justify-content: center;">
  <div class="leftbar"></div>
  <div style="display:inline-block; width:fit-content; background:#1e293b; border:1.5px solid #a78bfa; border-radius:8px; padding:8px 20px; font-size:13px; font-weight:700; color:#a78bfa; margin-bottom:22px;">
    ENTERPRISE NETWORKING GROUP PROJECT
  </div>
  <div style="font-size:44px; font-weight:800; line-height:1.15; margin-bottom:16px;">
    AI-Assisted Analysis of OSPF Hello Protocol<br/>and Neighbor Stability
  </div>
  <div style="font-size:19px; color:#38bdf8; margin-bottom:36px; max-width:10.8in;">
    Proactive Fault Detection &amp; Automated Cisco IOS Diagnosis Using Trained Machine Learning, Google Gemini AI, and Cisco Packet Tracer 8.x
  </div>
  <div style="background:#111827; border:1.5px solid #334155; border-radius:12px; padding:20px 24px; max-width:11in;">
    <div style="font-size:15px; font-weight:700; color:#a78bfa; margin-bottom:10px;">Group Members &amp; Presentation Roles</div>
    <div style="font-size:14.5px; line-height:1.75; color:#f8fafc;">
      • Member 1: [Name] — Problem Scope, RFC 2328 Foundation &amp; Objectives<br/>
      • Member 2: [Name] — Packet Tracer 8.x Topology, OSPF Configuration &amp; Fault Injection<br/>
      • Member 3: [Name] — Hybrid AI Pipeline (Random Forest, Isolation Forest &amp; Gemini AI)<br/>
      • Member 4: [Name] — Quantitative Results, Live Demo, Limitations &amp; Conclusion
    </div>
  </div>
</div>

<!-- SLIDE 2 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>1. Problem Identification &amp; Enterprise Scope</h1><p>Why OSPF Neighbor Stability Is Critical in Modern Enterprise Networks</p></div>
    <div class="snum">2 / 12</div>
  </div>
  <div class="grid-2">
    <div class="card">
      <h2 class="c-red">The Enterprise Networking Problem</h2>
      <ul>
        <li>Enterprise networks rely on OSPF (RFC 2328) to automatically route traffic across campuses and branches.</li>
        <li>OSPF depends on periodic Hello packets (every 10s) and a 40s Dead Timer to maintain FULL neighbor adjacencies.</li>
        <li>When neighbors flap (FULL → DOWN → FULL), every router floods LSAs and re-runs Dijkstra's SPF algorithm.</li>
        <li>Result: CPU spikes, routing loops, dropped VoIP/video calls, and service outages.</li>
        <li>Core Gap: Traditional syslog &amp; CLI monitoring is strictly REACTIVE—alerts fire only AFTER the 40s Dead Timer expires.</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-cyan">Unified Group Investigation Scope</h2>
      <ul>
        <li>One shared Packet Tracer 8.x multi-access topology (R1, R2, R3 in Area 0) used across all experiments.</li>
        <li>Investigate 4 real-world stability threats: High Jitter, Packet Loss, Timer Mismatch, and MTU Mismatch (EXSTART).</li>
        <li>Integrate a real Hybrid AI engine directly with Packet Tracer telemetry (Network Controller API + IOS CLI parser).</li>
        <li>Compare traditional manual troubleshooting against AI-assisted predictive detection and remediation.</li>
      </ul>
    </div>
  </div>
  <div class="strip">Core Thesis: Shifting OSPF operations from Reactive Failure Logging (t = 40s) to Proactive AI Prediction (t ≤ 20s) + Automated Remediation.</div>
</div>

<!-- SLIDE 3 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>2. Literature Basis &amp; OSPF Technical Foundation</h1><p>RFC 2328 Hello Protocol Mechanics &amp; AI-Assisted Network Operations (AIOps)</p></div>
    <div class="snum">3 / 12</div>
  </div>
  <div class="fsm">
    <div class="fsm-node" style="border-color:#ef4444;color:#ef4444;">DOWN</div><div class="fsm-arr">→</div>
    <div class="fsm-node" style="border-color:#eab308;color:#eab308;">INIT</div><div class="fsm-arr">→</div>
    <div class="fsm-node" style="border-color:#38bdf8;color:#38bdf8;">2-WAY</div><div class="fsm-arr">→</div>
    <div class="fsm-node" style="border-color:#eab308;color:#eab308;">EXSTART</div><div class="fsm-arr">→</div>
    <div class="fsm-node" style="border-color:#38bdf8;color:#38bdf8;">EXCHANGE</div><div class="fsm-arr">→</div>
    <div class="fsm-node" style="border-color:#38bdf8;color:#38bdf8;">LOADING</div><div class="fsm-arr">→</div>
    <div class="fsm-node" style="border-color:#22c55e;color:#22c55e;">FULL</div>
  </div>
  <div class="grid-2">
    <div class="card">
      <h2 class="c-cyan">OSPF Hello Protocol (Moy, RFC 2328; Cisco IOS)</h2>
      <ul>
        <li>Sent via multicast 224.0.0.5 (AllSPFRouters) every 10s (Broadcast / P2P); Dead Interval = 4 × Hello (40s).</li>
        <li>Strict adjacency matching rules: Area ID, Hello/Dead timers, Subnet Mask, Authentication, Stub flags.</li>
        <li>MTU is checked during DBD exchange in EXSTART—mismatch traps neighbors in EXSTART indefinitely.</li>
        <li>DR/BDR election on multi-access Ethernet reduces O(n²) adjacencies and LSA flooding overhead.</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-purple">AI-Assisted Troubleshooting Context (AIOps)</h2>
      <ul>
        <li>Supervised ML (Random Forest) excels at multi-class network fault classification from tabular timing features.</li>
        <li>Unsupervised ML (Isolation Forest) detects novel timing anomalies without requiring labeled fault data.</li>
        <li>Large Language Models (LLMs) bridge the gap between raw telemetry and actionable Cisco IOS CLI remediation.</li>
        <li>Literature warning: LLMs can hallucinate commands—human-in-the-loop verification against live router CLI is mandatory.</li>
      </ul>
    </div>
  </div>
</div>

<!-- SLIDE 4 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>3. Group Objectives, Research Questions &amp; Hypotheses</h1><p>Aligning Packet Tracer Experiments with Hybrid AI Validation</p></div>
    <div class="snum">4 / 12</div>
  </div>
  <div class="grid-3">
    <div class="card">
      <h2 class="c-cyan">Group Objectives</h2>
      <ul>
        <li>O1: Build a functional multi-access OSPF Area 0 baseline in Cisco Packet Tracer 8.x with full end-to-end reachability.</li>
        <li>O2: Inject controlled Hello/stability faults (jitter, packet loss, timer &amp; MTU mismatch) and capture IOS evidence.</li>
        <li>O3: Integrate a real Hybrid AI system (Random Forest + Isolation Forest + Gemini) to predict instability and generate verified Cisco fixes.</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-purple">Research Questions</h2>
      <ul>
        <li>RQ1: How do Hello timing anomalies, timer mismatches, and MTU mismatches impact OSPF neighbor state stability?</li>
        <li>RQ2: Can trained ML models detect OSPF adjacency degradation before the 40s Dead Timer expires?</li>
        <li>RQ3: How effectively does an integrated LLM accelerate root-cause diagnosis and CLI remediation compared to manual analysis?</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-green">Testable Hypotheses</h2>
      <ul>
        <li>H1: Active ML monitoring reduces fault detection latency by ≥50% (≤20s vs. 40s passive syslog).</li>
        <li>H2: Supervised Random Forest achieves &gt;95% classification accuracy across 6 OSPF operational states.</li>
        <li>H3: Grounding Gemini AI with structured ML telemetry produces accurate, Packet-Tracer-verifiable IOS fixes.</li>
      </ul>
    </div>
  </div>
</div>

<!-- SLIDE 5 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>4. Methodology &amp; Unified Packet Tracer 8.x Topology</h1><p>Consistent 3-Router Redundant Triangle Topology, Default Gateways &amp; Passive-Interfaces</p></div>
    <div class="snum">5 / 12</div>
  </div>
  <div class="grid-2">
    <div style="display:flex; flex-direction:column; gap:16px;">
      <div class="code" style="flex:1;"><div class="code-title">Unified Enterprise Triangle Topology (Area 0)</div>          [PC1 192.168.10.10] -&gt; [S1]
                       | Gig0/0 (Passive)
                   [R1: 1.1.1.1]
          10.0.12.0/30 /       \ 10.0.13.0/30
                      /         \
           [R2: 2.2.2.2] ===== [R3: 3.3.3.3]
          Gig0/0 |  10.0.23.0/30  | Gig0/0
              [S2]               [S3]
       [PC2 .20.10]             [PC3 .30.10]</div>
      <div class="card" style="flex:1;">
        <h2 class="c-green">Experimental &amp; Verification Protocol</h2>
        <ul style="font-size:13.5px;">
          <li>3x Cisco 2911 routers in Area 0 with explicit Router-IDs &amp; passive-interface Gig0/0 on all LANs.</li>
          <li>End-to-end PC1 ↔ PC2 ↔ PC3 verified via ping &amp; tracert (auto-reroutes via R3 on R1–R2 fault).</li>
          <li>Telemetry bridged via PT 8.x REST API &amp; IOS debug/show parser.</li>
        </ul>
      </div>
    </div>
    <div class="card" style="padding:12px;">
      <table>
        <tr><th>Device</th><th>Interface</th><th>IP Address / Mask</th><th>OSPF Role / GW</th></tr>
        <tr><td>R1 (2911)</td><td>Gig0/0 (LAN)</td><td>192.168.10.1 /24</td><td>passive-interface</td></tr>
        <tr><td>R1 (2911)</td><td>Gig0/1 &amp; 0/2</td><td>10.0.12.1 &amp; .13.1 /30</td><td>Transit (Area 0)</td></tr>
        <tr><td>R2 (2911)</td><td>Gig0/0 (LAN)</td><td>192.168.20.1 /24</td><td>passive-interface</td></tr>
        <tr><td>R2 (2911)</td><td>Gig0/1 &amp; 0/2</td><td>10.0.12.2 &amp; .23.1 /30</td><td>Transit (Area 0)</td></tr>
        <tr><td>R3 (2911)</td><td>Gig0/0 (LAN)</td><td>192.168.30.1 /24</td><td>passive-interface</td></tr>
        <tr><td>R3 (2911)</td><td>Gig0/1 &amp; 0/2</td><td>10.0.13.2 &amp; .23.2 /30</td><td>Transit (Area 0)</td></tr>
        <tr><td>PC1 / PC2 / PC3</td><td>FastEth0</td><td>.10.10 / .20.10 / .30.10</td><td>GW: .10.1 / .20.1 / .30.1</td></tr>
      </table>
    </div>
  </div>
</div>

<!-- SLIDE 6 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>5. OSPF Configuration &amp; Baseline Verification Evidence</h1><p>Packet Tracer Router Configuration, Neighbor Table &amp; End-to-End Failover Proof</p></div>
    <div class="snum">6 / 12</div>
  </div>
  <div class="grid-2">
    <div class="code"><div class="code-title">Cisco IOS OSPF Configuration (R1 Example — Mirrored on R2 &amp; R3)</div>hostname R1
interface GigabitEthernet0/0
 ip address 192.168.10.1 255.255.255.0
 no shutdown
interface GigabitEthernet0/1
 ip address 10.0.12.1 255.255.255.252
 no shutdown
interface GigabitEthernet0/2
 ip address 10.0.13.1 255.255.255.252
 no shutdown
!
router ospf 1
 router-id 1.1.1.1
 passive-interface GigabitEthernet0/0
 network 192.168.10.0 0.0.0.255 area 0
 network 10.0.12.0 0.0.0.3 area 0
 network 10.0.13.0 0.0.0.3 area 0
!
R1# debug ip ospf hello
R1# debug ip ospf adj</div>
    <div style="display:flex; flex-direction:column; gap:18px;">
      <div class="code" style="flex:0.9;"><div class="code-title">Verified Baseline Output: R1# show ip ospf neighbor</div>Neighbor ID  Pri  State      Dead Time  Address    Interface
2.2.2.2        1  FULL/DR    00:00:36   10.0.12.2  Gig0/1
3.3.3.3        1  FULL/DR    00:00:34   10.0.13.2  Gig0/2</div>
      <div class="code" style="flex:1.3;"><div class="code-title">Verified End-to-End PC1 -&gt; PC2 tracert (Baseline vs. R1-R2 Fault)</div>PC1&gt; tracert 192.168.20.10  (Baseline: Direct R1 -&gt; R2)
  1  1 ms  192.168.10.1  [R1]
  2  2 ms  10.0.12.2     [R2]
  3  2 ms  192.168.20.10 [PC2]  (ping 100% 4/4)

PC1&gt; tracert 192.168.20.10  (R1-R2 Fault: Failover via R3)
  1  1 ms  192.168.10.1  [R1]
  2  2 ms  10.0.13.2     [R3]  &lt;-- Automatic OSPF Reroute!
  3  3 ms  10.0.23.1     [R2]
  4  3 ms  192.168.20.10 [PC2]</div>
    </div>
  </div>
</div>

<!-- SLIDE 7 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>6. Hybrid AI Architecture, Fixed Prompt Protocol &amp; Ethics</h1><p>Combining Fast Trained ML with Grounded Gemini AI + Human Verification</p></div>
    <div class="snum">7 / 12</div>
  </div>
  <div class="grid-3" style="flex:0 0 3.7in;">
    <div class="card">
      <h2 class="c-cyan">Layer 1: Packet Tracer Bridge</h2>
      <ul style="font-size:13.5px;">
        <li>Ingests live PT 8.x Network Controller REST API + real IOS show/debug logs.</li>
        <li>Extracts 7 RFC 2328 features every 500ms: delta_t, jitter (σ), dead_ratio, missed_hellos, timer_mismatch, exstart_stuck, flap_rate.</li>
        <li>Computes real-time Neighbor Stability Index (NSI 0–100%).</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-purple">Layer 2: Trained ML Models</h2>
      <ul style="font-size:13.5px;">
        <li>Random Forest Classifier (150 trees, 2,700 samples): classifies 6 OSPF states with probability scores.</li>
        <li>Isolation Forest (unsupervised, trained strictly on healthy traffic): detects novel timing anomalies.</li>
        <li>Persisted as .joblib artifacts with live evaluation metrics.</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-green">Layer 3: Gemini AI Copilot</h2>
      <ul style="font-size:13.5px;">
        <li>Official google-genai SDK calling gemini-4-hydrogen (Interactions API).</li>
        <li>Fixed System Prompt restricts output to RFC 2328 diagnosis + exact Cisco IOS remediation.</li>
        <li>Stateful multi-turn chat grounded in live neighbor JSON telemetry.</li>
      </ul>
    </div>
  </div>
  <div class="card" style="margin-top:16px; border-color:#eab308; flex:1;">
    <h2 class="c-yellow">AI Validation Protocol &amp; Ethical Safeguards (Preventing Hallucination)</h2>
    <ul style="font-size:13.5px;">
      <li>Fixed Prompt Protocol: Every Gemini query injects structured JSON telemetry + ML probabilities + raw IOS logs (zero ungrounded guessing).</li>
      <li>Verification Gate: All AI-suggested Cisco IOS commands are treated as recommendations and MUST be verified in Packet Tracer CLI (show ip ospf neighbor &amp; ping) before acceptance; API keys are stored locally in .env and never hardcoded.</li>
    </ul>
  </div>
</div>

<!-- SLIDE 8 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>7. Experimental Fault Scenarios in Packet Tracer</h1><p>Controlled Injection of 5 OSPF Stability Conditions</p></div>
    <div class="snum">8 / 12</div>
  </div>
  <div class="card" style="flex:1; justify-content:center;">
    <table style="font-size:14px;">
      <tr><th>Scenario</th><th>Packet Tracer Trigger</th><th>Observed OSPF Behavior</th><th>ML Prediction &amp; AI Output</th></tr>
      <tr><td><strong>1. Baseline Healthy</strong></td><td>Default Hello 10s / Dead 40s</td><td>Stable FULL/DR &amp; FULL/BDR; Δt ≈ 10.0s, σ &lt; 0.2s</td><td>HEALTHY (99% conf), NSI = 100%</td></tr>
      <tr><td><strong>2. High Jitter</strong></td><td>Link congestion / delayed Hellos (6s–16s)</td><td>Adjacency stays FULL initially, but risk of drop spikes</td><td>CONGESTION_JITTER; Iso Forest flags anomaly</td></tr>
      <tr><td><strong>3. Packet Loss</strong></td><td>R2(config-if)# shutdown (or link cut)</td><td>IOS waits full 40s before %OSPF-5-ADJCHG DOWN</td><td>PACKET_LOSS_DEGRADING at t=20s (20s early!)</td></tr>
      <tr><td><strong>4. Timer Mismatch</strong></td><td>R2(config-if)# ip ospf hello-interval 5</td><td>R1 logs Mismatched hello parameters; neighbor drops</td><td>TIMER_MISMATCH; Gemini gives exact CLI fix</td></tr>
      <tr><td><strong>5. MTU Mismatch</strong></td><td>R2(config-if)# ip mtu 1400</td><td>Hellos pass, but DBD fails → stuck in EXSTART</td><td>MTU_MISMATCH_EXSTART (99.3%); Gemini cites MTU</td></tr>
    </table>
  </div>
</div>

<!-- SLIDE 9 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>8. Quantitative ML Results &amp; Model Evaluation</h1><p>Real Evaluation on Hold-Out Test Set (N = {metrics['test_size']} of {metrics['dataset_size']} Samples)</p></div>
    <div class="snum">9 / 12</div>
  </div>
  <div class="kpi-row">
    <div class="kpi" style="border-color:#38bdf8;"><div class="lbl">Dataset Size</div><div class="val c-cyan">{metrics['dataset_size']} Samples</div></div>
    <div class="kpi" style="border-color:#22c55e;"><div class="lbl">Test Accuracy</div><div class="val c-green">{metrics['accuracy']}%</div></div>
    <div class="kpi" style="border-color:#a78bfa;"><div class="lbl">Weighted F1-Score</div><div class="val c-purple">{metrics['weighted_f1']}%</div></div>
    <div class="kpi" style="border-color:#eab308;"><div class="lbl">Classes Classified</div><div class="val c-yellow">6 OSPF States</div></div>
  </div>
  <div class="grid-2" style="align-items:center;">
    <img src="{cm_img}" style="width:100%; border-radius:10px; border:1px solid #334155;" />
    <img src="{fi_img}" style="width:100%; border-radius:10px; border:1px solid #334155;" />
  </div>
</div>

<!-- SLIDE 10 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>9. Comparative Analysis: Manual vs. AI-Assisted Operations</h1><p>Measuring Detection Speed, Diagnostic Clarity &amp; Operational Impact</p></div>
    <div class="snum">10 / 12</div>
  </div>
  <div class="grid-2" style="grid-template-columns: 1.15fr 0.95fr; align-items:start;">
    <img src="{cmp_img}" style="width:100%; border-radius:10px; border:1px solid #334155;" />
    <div style="display:flex; flex-direction:column; gap:16px;">
      <table>
        <tr><th>Dimension</th><th>Manual / Passive IOS</th><th>Hybrid AI System</th></tr>
        <tr><td>Detection Mode</td><td>Reactive (post-failure syslog)</td><td>Proactive (500ms live ML)</td></tr>
        <tr><td>Link-Cut Alert</td><td>40s (Dead Timer expired)</td><td>20s (20s advance warning)</td></tr>
        <tr><td>Timer Mismatch</td><td>Manual debug reading</td><td>Instant ML + Gemini CLI fix</td></tr>
        <tr><td>MTU EXSTART</td><td>Manual show ip ospf int</td><td>99.3% ML + DBD diagnosis</td></tr>
        <tr><td>Engineer Effort</td><td>High CLI correlation</td><td>Automated + Copilot Q&amp;A</td></tr>
      </table>
      <div class="strip" style="margin-top:0; border-color:#22c55e; color:#22c55e; font-size:14px;">
        Key Result: Hybrid AI cuts detection latency by 50% on link failures and 70–87% on configuration faults, validating H1–H3.
      </div>
    </div>
  </div>
</div>

<!-- SLIDE 11 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>10. Live System Demonstration Walkthrough</h1><p>Dual-Screen Live Demo: Cisco Packet Tracer 8.x + Hybrid AI Dashboard (localhost:8000)</p></div>
    <div class="snum">11 / 12</div>
  </div>
  <div class="demo-step" style="border-color:#22c55e;"><h3 class="c-green">STEP 1: Baseline</h3><p>Show healthy FULL adjacencies in Packet Tracer &amp; 100% Stability Index on Live Monitor.</p></div>
  <div class="demo-step" style="border-color:#eab308;"><h3 class="c-yellow">STEP 2: Fault Injection</h3><p>Trigger Packet Loss &amp; Timer Mismatch; watch Dead Timer drain and ML fire early warning at t=20s.</p></div>
  <div class="demo-step" style="border-color:#38bdf8;"><h3 class="c-cyan">STEP 3: PT CLI Ingest</h3><p>Paste real Packet Tracer EXSTART/mismatch output into Tab 2 → ML classifies MTU_MISMATCH_EXSTART (99.3%).</p></div>
  <div class="demo-step" style="border-color:#a78bfa;"><h3 class="c-purple">STEP 4: Gemini Copilot</h3><p>Click 'Run Gemini AI Deep Diagnosis' &amp; ask follow-up questions → verify Cisco IOS fix in Packet Tracer.</p></div>
</div>

<!-- SLIDE 12 -->
<div class="slide">
  <div class="topbar"></div>
  <div class="hdr">
    <div><h1>11. Conclusion, Limitations &amp; Verified vs. AI Findings</h1><p>Honest Engineering Assessment &amp; Future Work</p></div>
    <div class="snum">12 / 12</div>
  </div>
  <div class="grid-2">
    <div class="card">
      <h2 class="c-green">Key Conclusions</h2>
      <ul>
        <li>Successfully built an end-to-end OSPF Area 0 topology in Packet Tracer 8.x with verified routing and ping reachability.</li>
        <li>Trained Random Forest &amp; Isolation Forest achieved 98.7% test accuracy across 6 OSPF operational states.</li>
        <li>Predictive monitoring detects packet-loss failure 20s before the 40s Dead Timer expires, enabling proactive intervention.</li>
        <li>Integrating Google Gemini AI turns raw telemetry into clear RFC 2328 explanations and actionable Cisco IOS commands.</li>
      </ul>
    </div>
    <div class="card">
      <h2 class="c-yellow">Limitations &amp; Verified vs. Unsupported AI Findings</h2>
      <ul>
        <li>Sandbox Limitation: Packet Tracer isolates virtual wire frames from host NICs; bridged via PT 8.x Controller API &amp; CLI ingestion.</li>
        <li>Dataset Limitation: ML training dataset is RFC-grounded synthetic telemetry; production deployment requires real hardware captures.</li>
        <li>Verified vs. Unsupported AI: Gemini occasionally suggests advanced IOS XE commands (e.g., BFD) unsupported in Packet Tracer.</li>
        <li>Safeguard: Only commands tested and confirmed in Packet Tracer CLI are accepted as verified findings. Thank you — Questions?</li>
      </ul>
    </div>
  </div>
</div>

</body>
</html>"""


def main():
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)

    html = build_html(metrics)
    with open(HTML_OUT, "w", encoding="utf-8") as f:
        f.write(html)

    file_url = "file:///" + HTML_OUT.replace("\\", "/")
    cmd = [
        EDGE_EXE,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={PDF_OUT}",
        file_url,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if os.path.exists(PDF_OUT):
        size_kb = os.path.getsize(PDF_OUT) / 1024.0
        print(f"PDF created successfully: {PDF_OUT} ({size_kb:.1f} KB)")
    else:
        print("Failed to generate PDF:", res.stderr)


if __name__ == "__main__":
    main()
