# Vega 3D (v14.0) — Sub-Second Native C++20 Spatial Optimization & 5-Axle EU Load Compliance

[![Live 3D Demo](https://img.shields.io/badge/Live%20Demo-vegaload.eu-4F2CC2?style=flat-square)](https://vegaload.eu)
[![Technical Paper](https://img.shields.io/badge/Technical%20Paper-8--Page%20PDF-166534?style=flat-square)](https://vegaload.eu/VEGA_TECHNICAL_PAPER.pdf)
[![1-Page Brief](https://img.shields.io/badge/Executive%20Brief-1--Page%20PDF-0F172A?style=flat-square)](https://vegaload.eu/PITCH_ONEPAGER.html)
[![OpenAPI 3.0.3](https://img.shields.io/badge/REST%20API-OpenAPI%203.0.3-475569?style=flat-square)](https://vegaload.eu/docs)
[![Zero GPU](https://img.shields.io/badge/Runtime-C%2B%2B20%20AVX2%20%7C%200%20GPU%20%7C%200%20PyTorch-0F172A?style=flat-square)](#production-architecture)

> **Official Technical Showcase, OpenAPI Contract & Independent Zero-Trust Physical Auditors for Vega 3D.**
> Built by **Oleksii Pometun** ([VegaLoad / Independent Research](https://vegaload.eu), Košice, Slovakia).
>
> *Note: This public repository publishes the compiled Technical Paper, OpenAPI 3.0.3 specification, client quickstart examples, and standalone zero-import physical auditors so CTOs and OR leads can independently verify every physical law and live API response. Proprietary C++20 solver source code and binaries are licensed commercially or transferred under IP acquisition.*

---

## Live Interactive Environment & Documentation

| Resource | URL | Description |
| :--- | :--- | :--- |
| **Live 3D Sandbox & CSV Upload** | **https://vegaload.eu** | Interactive Three.js 3D load inspector backed live by Linux C++20 `.so` solvers (zero GPU) |
| **8-Page Technical Paper (PDF)** | **[VEGA_TECHNICAL_PAPER.pdf](./docs/VEGA_TECHNICAL_PAPER.pdf)** ([live](https://vegaload.eu/VEGA_TECHNICAL_PAPER.pdf)) | Full 5-axle EU static equations, $\hat{V}$ residual-air bound, audit protocol & verified ablations |
| **1-Page Executive & ROI Brief** | **[PITCH_ONEPAGER.html](./docs/PITCH_ONEPAGER.html)** ([live](https://vegaload.eu/PITCH_ONEPAGER.html)) | Build-vs.-Buy economics for WMS/TMS vendors & commercial transaction structures |
| **Interactive REST API Console** | **https://vegaload.eu/docs** ([schema](./api/openapi.json)) | OpenAPI 3.0.3 endpoints for Fleet Planner, Offline 3D-CLP, Eurotruck 2-Stage & CSV import |

---

## Verified Benchmark Results (100% Independently Audited)

### 1. Offline 3D Container Loading (`vega_offline_clp` v14 · Bischoff–Ratcliff BR1–BR15)
Strict **100% bottom support**, per-axis `(r1, r2, r3)` orientation masks, paired alternating-order runs on Debian 12 Bookworm (`cpu=4`, `4 std::thread`, `0 OpenMP`, `0 PyTorch`), independently audited under `python -O` by [`auditors/br_loader_and_auditor.py`](./auditors/br_loader_and_auditor.py).

| Solver / Run | Scope & Time Cap | BR1–7 (700) | BR8–15 (800) | **BR1–15 (1,500)** | Avg Latency | Audit (`python -O`) |
| :--- | :--- | ---: | ---: | ---: | ---: | :---: |
| **VEGA v14 (Run 1)** | **Full 1,500 · 0.20 s** | **94.793%** | **91.730%** | **93.159%** | **197.45 ms** | **1,500 / 1,500** |
| **VEGA v14 (Run 2)** | **Full 1,500 · 0.20 s (repeat)** | **94.785%** | **91.710%** | **93.145%** | **197.54 ms** | **1,500 / 1,500** |
| **VEGA v14 Batch Mode** | **BR1–15 (15 inst.) · 3.00 s** | **95.088%** | **92.742%** | **93.837%** | **2.988 s** | **15 / 15** |
| Frozen Vega v13.2 (paired R1/R2) | Full 1,500 · 0.30 s | 94.277% / 94.279% | 90.242% / 90.259% | 92.125% / 92.135% | 284.81 ms | 1,500 / 1,500 |
| BRKGA (C++20 baseline) | Full 1,500 · ≤ 0.50 s | — | — | 80.31% | 504.0 ms | 1,500 / 1,500 |
| Greedy DFTRC-2 (C++20) | Full 1,500 · greedy | — | — | 74.87% | 1.0 ms | 1,500 / 1,500 |

- **`+1.034 pp` / `+1.010 pp` over frozen Vega v13.2** while running **~31% faster** (`197.5 ms` vs `284.8 ms`, max `218.61 / 205.33 ms <= 230 ms`); **`+1.488 pp` on strongly heterogeneous BR8–15** (up to `+1.893 pp` on BR14 `90.212%` and `+1.796 pp` on BR15 `89.636%`), **`+12.85 pp`** over C++20 BRKGA, and **`+18.29 pp`** over Greedy DFTRC-2.
- **VEGA v14 Core Breakthroughs:** Smooth quadratic near-contact O(1) `VCS_SQ` + exact `near_bits`/`far_bits` split in `BlockFitIndex`; sublinear volume exponent (`v_pow = 0.30..0.42`) + hybrid block pool split (`<70` solid / `>=70` tight composites) + floor-first max-wall-count EMS (`ems_mode=6`); embedded `40,128 B (< 48 KB)` Zero-Leakage AVX2 `int16` Distilled Skip-MLP ranking oracle (`80→128→64→1 + skips`, trained strictly on 4.47M synthetic rows / 97.6k sibling groups, validated on 553k disjoint synthetic rows, **zero overlap with BR1–BR15**); and strictly-monotonic endgame polish (Cooperative Spatial LNS + 4-corner `improve_exposed`).

<details>
<summary><strong>Per-Class BR01–BR15 Breakdown (Run 1, 1,500/1,500 PASS — v13.2 @ 300 ms vs VEGA v14 @ 200 ms)</strong></summary>

| Class | Types | v13.2 (300 ms) | **VEGA v14 (200 ms)** | Gain |
| :--- | ---: | ---: | ---: | ---: |
| BR01 | 3 | 93.857% | **94.209%** | +0.352 pp |
| BR02 | 5 | 94.500% | **94.798%** | +0.297 pp |
| BR03 | 8 | 94.731% | **95.122%** | +0.391 pp |
| BR04 | 10 | 94.560% | **95.139%** | +0.580 pp |
| BR05 | 12 | 94.412% | **95.014%** | +0.601 pp |
| BR06 | 15 | 94.148% | **94.806%** | +0.658 pp |
| BR07 | 20 | 93.729% | **94.465%** | +0.736 pp |
| BR08 | 30 | 92.772% | **93.839%** | +1.067 pp |
| BR09 | 40 | 91.972% | **93.255%** | +1.283 pp |
| BR10 | 50 | 91.232% | **92.633%** | +1.401 pp |
| BR11 | 60 | 90.638% | **92.055%** | +1.417 pp |
| BR12 | 70 | 89.871% | **91.373%** | +1.502 pp |
| BR13 | 80 | 89.290% | **90.833%** | +1.543 pp |
| BR14 | 90 | 88.319% | **90.212%** | **+1.893 pp** |
| BR15 | 100 | 87.840% | **89.636%** | **+1.796 pp** |

</details>

---

### 2. Multi-Stop 5-Axle Fleet Planner v14 & `AUTO_FLEET_MIX` (`vega_fleet_planner`)
5-thread C++20 two-stage palletization, 14 vehicle/ISO presets (including 11-EUR maritime pinwheel in 20ft), 6 pallet standards (`EUR`, `EUR_HEAVY`, `IND`, `HALF_EUR`, `GMA`, `CP3`, `AUTO`, `NONE` multi-lane loose cargo with longitudinal axle-corridor shifting), 2nd-tier stacking, 6-group segregation (`FOOD`/`HAZMAT`/`CHEMICAL`/`ODOR`/`PHARMA`/`CHILLED`), rear-door LIFO, and exact 2-beam 5-axle EU statics checked after **every** unloading stop. Audited strictly under `python -O` via unmodified [`auditors/vega_fleet_audit.py`](./auditors/vega_fleet_audit.py).

**Paired v14 vs. frozen v13.2** (Debian 12 Bookworm 4-vCPU alternating runs; verified locally on Windows x64 in 2 sequential alternating runs; Track 1 uses strict 100% bottom support + `EUR`, Track 2 uses 120 synthetic multi-stop hybrid orders):

| Suite / Comparison | Orders | Verified Output (v13.2 → v14) | v14 Avg Latency | Audit (`python -O`) |
| :--- | ---: | :--- | ---: | :---: |
| **`Suite B` (heavy multi-stop, 100% EUR)** | **30** | **86 → 75 trucks (`−12.8%`) · 2,242 → 1,983 pallets (`−11.6%`)** *(Win: 76–77t)* | **55.1–56.3 ms** | **30 / 30** |
| **`DE 40t` (Track 2 AUTO EUR/IND)** | **120** | **676 → 609–610 trucks (`−9.8%..−9.9%`) · −2.6% pallets** *(Win: 614t)* | **179.8–182.8 ms** | **120 / 120** |
| **`ISO 40ft HC` (Track 2 AUTO EUR/IND)** | **120** | **801 → 724–725 trucks (`−9.5%..−9.6%`) · −1.9% pallets** *(Win: 730–734t)* | **183.1–186.3 ms** | **120 / 120** |
| `Suite A` / `trucks_30` / `csv_20`* (100% EUR) | 30 / 30 / 20 | `52t` (`−2.3%` pal.) / `74t` / `49t` (`−20%..−36% ms` Linux; `1.3–2.1×` faster Win) | 39–72 ms | **80 / 80** |
| *External ref on `trucks_30` (floor-only)* | 30 | OR-Tools CP-SAT: 20/30 solved (`26.7 s`) · Greedy Shelf: 97t (`17` axle fails) | 26.7 s / 215 ms | 20/30 · 13/30 |
| `stress250` (new fixed seeds) + Loose `NONE` 33-crate | 251 | `442→438t` + **1t (`63.39%` fill, 11×3 + 400 mm shift, Drive 10,948 kg ≤ 11.5t)** | **3.1 / 0.4 ms** | **251 / 251** |
| **`AUTO_FLEET_MIX` v14 (100 real+ADR orders)** | **100** | **`€376,300` · −7.17% vs. best homog. (`−23.6%` ADR) · −22.60% vs. fixed 40t (`−55.5%` ADR)** | **110–222 ms** | **100 / 100** |
| **`AUTO_FLEET_MIX` v14 (120 Track 2 orders)** | **120** | **`€1,241,470` · −2.30% vs. best homog. (`€29,280` saved) · −11.6% vs. v13.2 mix** | **338–346 ms** | **120 / 120** |
| `vega_eurotruck_2stage` | 60 | EUR pallets → 13.6 m 5-axle LIFO (`~2 ms` small 24-box / `133 ms` mean Suite A+B) | **~2 / 133 ms** | **60 / 60** |

*\*`csv_20` overlaps trips 1–20 of `trucks_30` and is reported separately without double-counting. `stress250` is a new reproducible fixed-seed suite (`814000..814249`); the historical v13.1/v13.2 `fuzz250` generator is absent. Track 2 uses synthetic orders and scenario tariffs; solvers are time-budgeted heuristics without a global optimality proof.*
**Combined Physical Audit:** `601 / 601` homogeneous + `220 / 220` heterogeneous `AUTO_FLEET_MIX` (with independently audited homogeneous baselines) + `60 / 60` Eurotruck + `20 / 20` Fleet unit tests PASS under `python -O`.

---

### 3. Optional Decoupled Online K=1 Neural Reference (Fixed Evaluation Sets: Zhao-300 & All-400)
Pure CPU C++20 AVX2 stack (1.07 MB total, zero GPU, zero PyTorch), using 4-fold $C_4$ rotational averaging ($0^\circ, 90^\circ, 180^\circ, 270^\circ$) and bounded analytically by residual-air capacity $\hat{V}(S) = F_{\mathrm{cur}}(S) + \mathrm{TopAir}(S)\cdot\sigma(z_\theta(S))$. **Zhao-300** uses indices `[1500:1600]` from each of the three Zhao datasets (`rs.pt`, `cut_1.pt`, `cut_2.pt`); **All-400** additionally includes `[0:100]` from `ar2l_eval_discrete.pt`:

| Method (Zhao-300 / All-400, $10\times 10\times 10$) | S1 Zhao-300 | S1 All-400 | S3 All-400 (100% Sup.) | Avg ms* | Strict S1 Check |
| :--- | ---: | ---: | ---: | ---: | :---: |
| **Vega 3D v13 (Photon + Pulsar, 0 GPU)** | **77.66%** | **77.23%** | **69.74%** | 133.9 ms | **400 / 400** |
| **Vega 3D v11 Fast (0 GPU)** | 77.13% | 76.12% | 68.47% | **67.7 ms** | **400 / 400** |
| AR2L (NeurIPS 2023, K=5, PyTorch CPU) | 75.82% | 75.98% | — | 189.1 ms | 46 / 400 (9/21/12/4) |
| PCT (ICLR 2022, K=1, PyTorch CPU) | 75.56% | 75.76% | 54.12% | 188.1 ms | 46 / 400 (4/23/18/1) |

*(Two-sided paired Wilcoxon tests, unadjusted for multiple comparisons — Vega v13 vs. PCT: Zhao-300 +2.10 pp $p = 1.22\times 10^{-5}$, All-400 +1.47 pp $p = 2.40\times 10^{-4}$; vs. AR2L: Zhao-300 +1.84 pp $p = 1.51\times 10^{-4}$, All-400 +1.25 pp $p = 1.46\times 10^{-3}$. \*Vega runtimes averaged over 300 Zhao episodes on 8 CPU threads; PCT/AR2L measured separately on 30 Zhao episodes on 1T PyTorch — runtime comparisons are indicative due to configuration/sample-size differences. In 6-orientation mode over 300 Zhao episodes, Vega v13 achieves **83.50%** in 87.2 ms.)*

---

## Independent Zero-Trust Physical Auditors

We publish the exact standalone auditors used in our CI and benchmark harnesses — pure Python stdlib, zero solver imports, and enforced even under `python -O`:

- [`auditors/vega_fleet_audit.py`](./auditors/vega_fleet_audit.py) — verifies 1-to-1 inventory coverage, exact 2D rectangle-union sweep-line support, 2D convex-hull CoM, top-down vertical force-DAG crushing cascade, rigid $90^\circ$ rotation, 2nd-tier pallet stacking, cargo segregation bitmasks, multi-stop LIFO extraction, and exact per-stop 2-beam 5-axle EU static equilibrium (`< 1e-4` solver-vs-auditor parity).
- [`auditors/br_loader_and_auditor.py`](./auditors/br_loader_and_auditor.py) — verifies bounds, `(r1, r2, r3)` orientation legality, inventory limits, pairwise 3D AABB non-overlap, and exact 100% bottom-face support on OR-Library `thpack1..15`.

---

## Production Architecture

- **Zero-Torch C++20 Core:** `vega_fleet_planner`, `vega_offline_clp`, `vega_eurotruck_2stage` compiled as self-contained shared libraries (`.dll` Win x64 / `.so` Debian 12 Bookworm, `max GLIBC_2.36`, static `libstdc++`/`libgcc`, 0 OpenMP, 0 copyleft/GPL dependencies).
- **Thread-Safe C ABI:** `thread_local` solver arenas callable from Python, C#, Java, Go, Rust, or C++.
- **Air-Gapped Packaging:** `< 150 MB` multi-stage Docker image, `< 10 ms` cold start, `X-Vega-Key` auth, `VEGA_MAX_CONCURRENT` semaphore, ERP/WMS CSV importer, and printable HTML/SVG warehouse loading blueprints.

---

## Quickstart: Call the Live Production API

Run the zero-dependency Python client against the live Linux C++20 deployment at `https://vegaload.eu`:

```bash
python examples/client_quickstart.py
```

Or test directly with `curl`:

```bash
curl -s https://vegaload.eu/health
```

---

## Commercial Evaluation, OEM Licensing & IP Acquisition

Vega 3D is built for **WMS, TMS, and ERP software vendors** and **enterprise 3PL / retail logistics operators**:

1. **Free 24h CSV Shadow Audit & Binary Evaluation (`VEGA_EVAL_DEMO.zip`):** Send 20–50 anonymized WMS/TMS orders or request the stripped Windows/Linux evaluation package + Docker image.
2. **Perpetual On-Premise OEM C++20 SDK License:** Full source code & unlimited air-gapped deployments with €0 per-call fees.
3. **Exclusive Full IP Acquisition:** Complete source ownership transfer, reproducible build scripts, SHA-256 manifest, optional online K=1 neural stack, and engineering handover.

- **Founder & Principal Author:** Oleksii Pometun (VegaLoad / Independent Research, Košice, Slovakia)
- **Email:** [oleksii.pometun@vegaload.eu](mailto:oleksii.pometun@vegaload.eu)
- **LinkedIn:** [linkedin.com/in/oleksii-pometun](https://www.linkedin.com/in/oleksii-pometun)
- **Live Demo:** [https://vegaload.eu](https://vegaload.eu)
