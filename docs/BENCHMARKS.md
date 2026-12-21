# Vega 3D v14 — Detailed Benchmarks & Methodology

This document collects per-class container benchmarks, fleet evaluation details, and the optional online K=1 reference tables referenced from the main [README](../README.md).

## 1. Offline 3D-CLP: Per-Class BR01–BR15 Breakdown

Paired alternating runs on Debian 12 Bookworm (`4 vCPU`, 4 `std::thread`, no OpenMP). Constraints: full 100% bottom support and per-axis vertical rotation flags `(r1, r2, r3)`. All 1,500 placements validated with [`auditors/br_loader_and_auditor.py`](../auditors/br_loader_and_auditor.py) under standard Python (without `-O`).

| Class | Box Types | Vega v13.2 (0.30 s) | Vega v14 Run 1 (0.20 s) | Delta |
| :--- | ---: | ---: | ---: | ---: |
| BR01 | 3 | 93.857% | 94.209% | +0.352 pp |
| BR02 | 5 | 94.500% | 94.798% | +0.297 pp |
| BR03 | 8 | 94.731% | 95.122% | +0.391 pp |
| BR04 | 10 | 94.560% | 95.139% | +0.580 pp |
| BR05 | 12 | 94.412% | 95.014% | +0.601 pp |
| BR06 | 15 | 94.148% | 94.806% | +0.658 pp |
| BR07 | 20 | 93.729% | 94.465% | +0.736 pp |
| BR08 | 30 | 92.772% | 93.839% | +1.067 pp |
| BR09 | 40 | 91.972% | 93.255% | +1.283 pp |
| BR10 | 50 | 91.232% | 92.633% | +1.401 pp |
| BR11 | 60 | 90.638% | 92.055% | +1.417 pp |
| BR12 | 70 | 89.871% | 91.373% | +1.502 pp |
| BR13 | 80 | 89.290% | 90.833% | +1.543 pp |
| BR14 | 90 | 88.319% | 90.212% | +1.893 pp |
| BR15 | 100 | 87.840% | 89.636% | +1.796 pp |
| **Mean (BR1–7)** | **3–20** | **94.277%** | **94.793%** | **+0.516 pp** |
| **Mean (BR8–15)** | **30–100** | **90.242%** | **91.730%** | **+1.488 pp** |
| **Mean (BR1–15)** | **3–100** | **92.125%** | **93.159%** | **+1.034 pp** |

Repeat run summary (Run 2, full 1,500 instances, 0.20 s budget):
- Vega v14 Run 2: `94.785%` (BR1–7), `91.710%` (BR8–15), `93.145%` (BR1–15), mean `197.54 ms`, max `205.33 ms`, `1,500 / 1,500` pass.
- Vega v13.2 Run 2: `94.279%` (BR1–7), `90.259%` (BR8–15), `92.135%` (BR1–15), mean `284.81 ms`, `1,500 / 1,500` pass.

### 3.0 s Batch Subset (15 instances, 1 per class)

Evaluated on instance 0 of each class `BR01..BR15` at a 3.00 s budget:
- BR1–7 (7 instances): `95.088%`
- BR8–15 (8 instances): `92.742%`
- BR1–15 (15 instances): `93.837%`, mean latency `2.988 s`, `15 / 15` pass.

This is a 15-instance subset, not the full 1,500-instance benchmark.

### Implementation Summary (`vega_offline_clp` v14)

- Parallel beam search over empty maximal spaces (EMS) and guillotine/simple blocks with a bitmask `BlockFitIndex` separating near-wall and interior candidates.
- Quadratic near-contact volume-completion score (`VCS_SQ`) and floor-first EMS selection.
- Embedded 40,128-byte quantized `int16` AVX2 MLP (`80 → 128 → 64 → 1` with skip connections) for candidate ranking, trained on 4.47M synthetic states (97.6k sibling groups) and validated on 553k disjoint synthetic states with no OR-Library BR instances in training or validation.
- Post-search spatial large-neighborhood search (LNS) and exposed-corner reinsertion.

---

## 2. Fleet Planner v14: Paired `v13.2 → v14` Tables & Cross-Platform Notes

All fleet suites were run sequentially in alternating order (v13.2 vs. v14) on Debian 12 Bookworm (`4 vCPU`) and validated under `python -O` with [`auditors/vega_fleet_audit.py`](../auditors/vega_fleet_audit.py).

### Homogeneous Fleet Suites (`v13.2 → v14`)

| Suite (Protocol) | Orders | Vehicles (`v13.2 → v14`) | Pallets (`v13.2 → v14`) | v14 latency | Validated |
| :--- | ---: | :--- | :--- | ---: | :---: |
| `Suite B` (heavy, 100% EUR) | 30 | 86 → 75 (−12.8%) | 2,242 → 1,983 (−11.6%) | 55.1–56.3 ms | 30 / 30 |
| `DE 40t` (Track 2, AUTO EUR/IND) | 120 | 676 → 609–610 (−9.8%) | 14,670 → 14,289–14,295 (−2.6%) | 179.8–182.8 ms | 120 / 120 |
| `ISO 40ft HC` (Track 2, AUTO EUR/IND) | 120 | 801 → 724–725 (−9.5%) | 14,362 → 14,090–14,094 (−1.9%) | 183.1–186.3 ms | 120 / 120 |
| `Suite A` (100% EUR) | 30 | 52 → 52 (0.0%) | 1,139 → 1,113 (−2.3%) | 39.0–42.3 ms | 30 / 30 |
| `trucks_30` (100% EUR) | 30 | 74 → 74 (0.0%) | 1,888–1,889 → 1,878 (−0.6%) | 71.3 ms | 30 / 30 |
| `csv_20` (trips 1–20 of `trucks_30`) | 20 | 49 → 49 (0.0%) | 1,200–1,201 → 1,192 (−0.7%) | 69.2–72.4 ms | 20 / 20 |
| `stress250` (fixed seeds `814000..814249`) | 250 | 442 → 438 (−0.9%) | 1,952 → 1,935 (−0.9%) | 3.0–3.2 ms | 250 / 250 |
| Loose `NONE` (`33 × 600 kg`) | 1 | 1 trailer (63.39% vol) | 0 (loose) | 0.3–0.6 ms | 1 / 1 |

### Heterogeneous `AUTO_FLEET_MIX` v14 (Scenario Tariffs)

| Suite | Orders | `AUTO_FLEET_MIX` | Best homogeneous | vs. best homog. | vs. fixed 40t | Validated |
| :--- | ---: | ---: | ---: | ---: | ---: | :---: |
| `Suite A` (5 vehicle types, EUR) | 30 | €88,420 | €96,850 | −8.70% | −22.71% | 30 / 30 |
| `Suite B` (5 vehicle types, EUR) | 30 | €135,670 | €143,100 | −5.19% | −17.78% | 30 / 30 |
| `trucks_30` (5 vehicle types, EUR) | 30 | €132,610 | €139,750 | −5.11% | −18.54% | 30 / 30 |
| `adr_food` (FOOD + HAZMAT) | 10 | €19,600 | €25,650 | −23.59% | −55.45% | 10 / 10 |
| **100-Order Suite Total** | **100** | **€376,300** | **€405,350** | **−7.17%** | **−22.60%** | **100 / 100** |
| `Track 2 mix` (8 types, EUR/IND) | 120 | €1,241,470 | €1,270,750 | −2.30% | −11.6% vs. v13.2 mix | 120 / 120 |

Additional notes:
- **Track 1 (EUR, 100% bottom support):** `Suite A` (30 orders), `Suite B` (30 heavy multi-stop orders), `trucks_30` (30 orders), and `csv_20` (20 orders overlapping trips 1–20 of `trucks_30`, reported separately so unique homogeneous orders total 581, not 601).
- **Track 2 (120 synthetic multi-stop hybrid orders, AUTO EUR/IND):** evaluated on `EU_TRAILER_DE_40T` (`DE 40t`), `CONTAINER_40FT_HC` (`ISO 40ft HC`), and `AUTO_FLEET_MIX` with scenario tariffs.
- **Stress & loose-cargo checks:** `stress250` is a fixed-seed reproducible suite (`814000..814249`, 250 orders; the older v13.1/v13.2 `fuzz250` generator is no longer present). The 33-crate loose case (`1200×800×1800 mm`, `600 kg` each, `pallets=NONE`, `EU_TRAILER_DE_40T`) fits in 1 trailer (`63.39%` volume, `11×3` layout shifted `+400 mm`, Steer `5,223 kg` / Drive `10,948 kg` ≤ `11,500 kg` / Tridem `17,630 kg`).
- **Eurotruck 2-stage (`vega_eurotruck_2stage`):** 60 / 60 multi-stop EUR orders pass (~2 ms on small 24-box smoke orders; 133.0 ms mean on `Suite A + B`).
- **Windows x64 paired verification:** `Suite B` 76–77 vehicles (vs. 86 in v13.2), `DE 40t` 614 vehicles (vs. 682–684), `ISO 40ft HC` 730–734 vehicles (vs. 803–804), `Suite A` / `trucks_30` / `csv_20` 1.3–2.1× faster than v13.2 with identical vehicle counts.

---

## 3. Optional Online K=1 Neural Reference (v11 / v13)

The optional online K=1 module (decoupled from the offline CLP and Fleet solvers) uses a 1.07 MB CPU-only C++20 AVX2 stack (`Photon` + `Pulsar`) with 4-fold $C_4$ rotational averaging and residual-air value bounding $\hat{V}(S) = F_{\mathrm{cur}}(S) + \mathrm{TopAir}(S)\cdot\sigma(z_\theta(S))$.

Evaluation sets: **Zhao-300** uses indices `[1500:1600]` from `rs.pt`, `cut_1.pt`, and `cut_2.pt`; **All-400** adds `[0:100]` from `ar2l_eval_discrete.pt`.

| Method ($10\times 10\times 10$) | S1 Zhao-300 | S1 All-400 | S3 All-400 (100% Sup.) | Avg ms* | S1 Physics Check |
| :--- | ---: | ---: | ---: | ---: | :---: |
| Vega v13 (Photon + Pulsar, CPU) | 77.66% | 77.23% | 69.74% | 133.9 ms | 400 / 400 |
| Vega v11 Fast (CPU) | 77.13% | 76.12% | 68.47% | 67.7 ms | 400 / 400 |
| AR2L (NeurIPS 2023, K=5, PyTorch CPU) | 75.82% | 75.98% | — | 189.1 ms | 46 / 400 (9/21/12/4) |
| PCT (ICLR 2022, K=1, PyTorch CPU) | 75.56% | 75.76% | 54.12% | 188.1 ms | 46 / 400 (4/23/18/1) |

- Two-sided paired Wilcoxon tests (unadjusted): Vega v13 vs. PCT: Zhao-300 `+2.10 pp` ($p = 1.22\times 10^{-5}$), All-400 `+1.47 pp` ($p = 2.40\times 10^{-4}$); vs. AR2L: Zhao-300 `+1.84 pp` ($p = 1.51\times 10^{-4}$), All-400 `+1.25 pp` ($p = 1.46\times 10^{-3}$).
- \*Vega runtimes were averaged over 300 Zhao episodes on 8 CPU threads; PCT and AR2L were timed separately over 30 Zhao episodes on single-thread PyTorch CPU, so runtime numbers are indicative only.
- In 6-orientation mode over 300 Zhao episodes, Vega v13 reaches `83.50%` in `87.2 ms`.
