# Section B — Final Group Cisco Packet Tracer Lab & Build Guide (5/5 Marks)
**Topic:** AI-Assisted Analysis of OSPF Hello Protocol and Neighbor Stability  
**Rubric Alignment:** Complete labels, IP addressing, default gateways, enabled interfaces, OSPF process, `router-id`, `network` + wildcard masks, `area 0`, `passive-interface`, verified neighbors, learned routes, `ping`, and `tracert`.

---

## 1. Unified Enterprise Triangle Topology

Use **3x Cisco 2911 Routers** (each has 3 built-in GigabitEthernet ports: `Gig0/0`, `Gig0/1`, `Gig0/2` — no extra modules required!), **3x Cisco 2960 Switches**, and **3x End-User PCs**.

```
                          [ PC1 ]
                     192.168.10.10/24
                     GW: 192.168.10.1
                            |
                         [ S1 ]
                            | Gig0/0 (Passive)
                        +-------+
                        |  R1   |  Router-ID: 1.1.1.1 (HQ Core)
                        +---+---+
              Gig0/1   /         \   Gig0/2
        10.0.12.0/30  /           \  10.0.13.0/30
              Gig0/1 /             \ Gig0/1
               +-------+         +-------+
               |  R2   |=========|  R3   |
               +---+---+  Gig0/2 +---+---+
    Router-ID: 2.2.2.2  10.0.23.0/30  Router-ID: 3.3.3.3
           Gig0/0 | (Passive)             | Gig0/0 (Passive)
               [ S2 ]                  [ S3 ]
                  |                       |
               [ PC2 ]                 [ PC3 ]
          192.168.20.10/24        192.168.30.10/24
          GW: 192.168.20.1        GW: 192.168.30.1
```

### Cabling Checklist (Use Auto-Choose or Exact Cables)
- **Router-to-Router** (Copper Cross-Over):
  - `R1 Gig0/1` $\longleftrightarrow$ `R2 Gig0/1` (`10.0.12.0/30`)
  - `R1 Gig0/2` $\longleftrightarrow$ `R3 Gig0/1` (`10.0.13.0/30`)
  - `R2 Gig0/2` $\longleftrightarrow$ `R3 Gig0/2` (`10.0.23.0/30`)
- **Router-to-Switch & Switch-to-PC** (Copper Straight-Through):
  - `R1 Gig0/0` $\longleftrightarrow$ `S1 Fa0/1`, `S1 Fa0/2` $\longleftrightarrow$ `PC1`
  - `R2 Gig0/0` $\longleftrightarrow$ `S2 Fa0/1`, `S2 Fa0/2` $\longleftrightarrow$ `PC2`
  - `R3 Gig0/0` $\longleftrightarrow$ `S3 Fa0/1`, `S3 Fa0/2` $\longleftrightarrow$ `PC3`

---

## 2. Complete IP Addressing & Default Gateway Table

| Device | Interface | IP Address | Subnet Mask | Default Gateway | OSPF Area / Role |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **R1 (HQ)** | `Gig0/0` | `192.168.10.1` | `255.255.255.0` | N/A | Area 0 (`passive-interface`) |
| **R1 (HQ)** | `Gig0/1` | `10.0.12.1` | `255.255.255.252` | N/A | Area 0 (Transit → R2) |
| **R1 (HQ)** | `Gig0/2` | `10.0.13.1` | `255.255.255.252` | N/A | Area 0 (Transit → R3) |
| **R2 (Branch A)** | `Gig0/0` | `192.168.20.1` | `255.255.255.0` | N/A | Area 0 (`passive-interface`) |
| **R2 (Branch A)** | `Gig0/1` | `10.0.12.2` | `255.255.255.252` | N/A | Area 0 (Transit → R1) |
| **R2 (Branch A)** | `Gig0/2` | `10.0.23.1` | `255.255.255.252` | N/A | Area 0 (Transit → R3) |
| **R3 (Branch B)** | `Gig0/0` | `192.168.30.1` | `255.255.255.0` | N/A | Area 0 (`passive-interface`) |
| **R3 (Branch B)** | `Gig0/1` | `10.0.13.2` | `255.255.255.252` | N/A | Area 0 (Transit → R1) |
| **R3 (Branch B)** | `Gig0/2` | `10.0.23.2` | `255.255.255.252` | N/A | Area 0 (Transit → R2) |
| **PC1** | `FastEthernet0` | `192.168.10.10` | `255.255.255.0` | `192.168.10.1` | HQ End Host |
| **PC2** | `FastEthernet0` | `192.168.20.10` | `255.255.255.0` | `192.168.20.1` | Branch A End Host |
| **PC3** | `FastEthernet0` | `192.168.30.10` | `255.255.255.0` | `192.168.30.1` | Branch B End Host |

> **Rubric Tip (Section B — 1 mark):** Place text labels in Packet Tracer next to every subnet (`192.168.10.0/24`, `10.0.12.0/30`, etc.) and router ID (`RID: 1.1.1.1`) before saving your `.pkt` file!

---

## 3. Copy-Paste Cisco IOS Router Configurations

### Router 1 (`R1`)
```cisco
enable
configure terminal
hostname R1

interface GigabitEthernet0/0
 description HQ-LAN-to-S1
 ip address 192.168.10.1 255.255.255.0
 no shutdown

interface GigabitEthernet0/1
 description Transit-to-R2
 ip address 10.0.12.1 255.255.255.252
 no shutdown

interface GigabitEthernet0/2
 description Transit-to-R3
 ip address 10.0.13.1 255.255.255.252
 no shutdown

router ospf 1
 router-id 1.1.1.1
 passive-interface GigabitEthernet0/0
 network 192.168.10.0 0.0.0.255 area 0
 network 10.0.12.0 0.0.0.3 area 0
 network 10.0.13.0 0.0.0.3 area 0
end
write memory
```

### Router 2 (`R2`)
```cisco
enable
configure terminal
hostname R2

interface GigabitEthernet0/0
 description BranchA-LAN-to-S2
 ip address 192.168.20.1 255.255.255.0
 no shutdown

interface GigabitEthernet0/1
 description Transit-to-R1
 ip address 10.0.12.2 255.255.255.252
 no shutdown

interface GigabitEthernet0/2
 description Transit-to-R3
 ip address 10.0.23.1 255.255.255.252
 no shutdown

router ospf 1
 router-id 2.2.2.2
 passive-interface GigabitEthernet0/0
 network 192.168.20.0 0.0.0.255 area 0
 network 10.0.12.0 0.0.0.3 area 0
 network 10.0.23.0 0.0.0.3 area 0
end
write memory
```

### Router 3 (`R3`)
```cisco
enable
configure terminal
hostname R3

interface GigabitEthernet0/0
 description BranchB-LAN-to-S3
 ip address 192.168.30.1 255.255.255.0
 no shutdown

interface GigabitEthernet0/1
 description Transit-to-R1
 ip address 10.0.13.2 255.255.255.252
 no shutdown

interface GigabitEthernet0/2
 description Transit-to-R2
 ip address 10.0.23.2 255.255.255.252
 no shutdown

router ospf 1
 router-id 3.3.3.3
 passive-interface GigabitEthernet0/0
 network 192.168.30.0 0.0.0.255 area 0
 network 10.0.13.0 0.0.0.3 area 0
 network 10.0.23.0 0.0.0.3 area 0
end
write memory
```

---

## 4. Section B Verification Commands (Take Screenshots for Report!)

1. **On R1 — Verify OSPF Neighbors:**
   ```cisco
   R1# show ip ospf neighbor
   ```
   Expected: `2.2.2.2` (`FULL/DR` on `Gig0/1`) and `3.3.3.3` (`FULL/DR` on `Gig0/2`).
2. **On R1 — Verify Learned OSPF Routes:**
   ```cisco
   R1# show ip route ospf
   ```
   Expected: `O 192.168.20.0/24 [110/2] via 10.0.12.2`, `O 192.168.30.0/24 [110/2] via 10.0.13.2`, `O 10.0.23.0/30`.
3. **On PC1 Command Prompt — End-to-End `ping` and `tracert`:**
   ```cmd
   ping 192.168.20.10
   ping 192.168.30.10
   tracert 192.168.20.10
   ```
   Expected baseline `tracert 192.168.20.10`: `192.168.10.1` → `10.0.12.2` → `192.168.20.10` (direct R1→R2 path).

---

## 5. Controlled OSPF Fault Injection Tests (Feed Into AI Dashboard)

Enable live debug on `R1` before testing:
```cisco
R1# debug ip ospf hello
R1# debug ip ospf adj
```

| Test | Command on `R2` (`Gig0/1`) | Expected OSPF & `tracert` Behavior | Restoration Command |
| :--- | :--- | :--- | :--- |
| **Fault 1: Timer Mismatch** | `ip ospf hello-interval 5` & `ip ospf dead-interval 20` | `R1` logs `Mismatched hello parameters from 10.0.12.2`; `R1`–`R2` drops; `PC1` `tracert 192.168.20.10` reroutes via `R3` (`10.0.13.2`)! | `no ip ospf hello-interval` & `no ip ospf dead-interval` |
| **Fault 2: Packet Loss / Link Cut** | `shutdown` | `R1` Dead Timer drains 40s → `0s` (`%OSPF-5-ADJCHG FULL to DOWN`); AI warns at `t=20s`! | `no shutdown` |
| **Fault 3: MTU Mismatch** | `ip mtu 1400` | Hellos pass, but DBD fails → neighbor stuck in `EXSTART`; AI classifies `MTU_MISMATCH_EXSTART` (99.3%). | `no ip mtu` |
| **Fault 4: Link Flapping / Jitter** | Toggle `shutdown` / `no shutdown` 3x | Repeated SPF recalculations; `show ip ospf` shows SPF execution counter spiking. | Leave `no shutdown` |

> **Before submitting your `.pkt` file:** Always run the restoration commands and re-verify `show ip ospf neighbor` (`FULL`) and `ping` from `PC1` to `PC2` & `PC3`, then `write memory` on all 3 routers and save!
