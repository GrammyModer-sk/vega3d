# Vega 3D v15.0 (Offline CLP v17 / Fleet Planner v16) — Detailed Benchmarks & Methodology

The container, fleet and online tests use different datasets and constraints. The tables report each separately.

<a id="offline-v17"></a>
## 1. Offline CLP v17

Offline CLP v17 packs one container with full bottom support and per-axis orientation masks. A 12 KB AVX2 model ranks candidate placements. The solver explores more layouts in the first two steps and repacks boxes near gaps and at the top of the load.

| Dataset | Cases | Mean fill | Mean ms | p95 ms | Max ms | Within 200 ms | Valid |
|---|---:|---:|---:|---:|---:|---:|---:|
| BR1–15 | 1,500 | 93.8392% | 197.43 | 198.22 | 204.54 | 1,495 | 1,500 |
| Synthetic | 300 | 93.8415% | 197.66 | 198.76 | 213.98 | 297 | 300 |

The 200 ms target applies to the native search. HTTP and Python validation take additional time. The full run compared two v17 candidates (93.8187% and 93.8392%). The two earlier v15 runs averaged 93.509% and 93.525% on the same suite. Those are historical comparisons.

Modal benchmark build SHA-256 prefix `6b6cb61b0a36`. The packaged Linux library (`c3610aa00b39`) was built separately and passed a 15-case check, one case per BR class. The full benchmark measures the benchmark build. BR cases were used during solver development.

Mean fill was 95.2939% on BR1–7 and 92.5663% on BR8–15.

| Class | Types | Mean fill | Mean ms | Max ms | Within 200 ms |
|---|---:|---:|---:|---:|---:|
| BR01 | 3 | 94.8047% | 197.39 | 199.45 | 100/100 |
| BR02 | 5 | 95.3637% | 197.34 | 204.54 | 99/100 |
| BR03 | 8 | 95.6965% | 197.38 | 200.11 | 99/100 |
| BR04 | 10 | 95.5471% | 197.33 | 199.14 | 100/100 |
| BR05 | 12 | 95.4450% | 197.39 | 202.38 | 99/100 |
| BR06 | 15 | 95.2832% | 197.41 | 200.14 | 99/100 |
| BR07 | 20 | 94.9172% | 197.42 | 200.37 | 99/100 |
| BR08 | 30 | 94.4755% | 197.39 | 199.02 | 100/100 |
| BR09 | 40 | 93.9378% | 197.36 | 198.23 | 100/100 |
| BR10 | 50 | 93.4048% | 197.48 | 198.73 | 100/100 |
| BR11 | 60 | 92.8312% | 197.45 | 198.94 | 100/100 |
| BR12 | 70 | 92.3195% | 197.44 | 198.58 | 100/100 |
| BR13 | 80 | 91.7209% | 197.49 | 198.43 | 100/100 |
| BR14 | 90 | 91.1958% | 197.55 | 198.88 | 100/100 |
| BR15 | 100 | 90.6446% | 197.58 | 199.14 | 100/100 |

A separate paired run on 150 development cases gave 93.6459% for v17 and 93.3259% for v15 (105 wins, 3 ties, 42 losses). On 300 synthetic cases the paired means were 93.7738% and 93.4846% (198 wins, 22 ties, 80 losses). These cases overlap the evaluation sets above.

Our local BRKGA (one population of 48, 0.50 s budget) averaged 80.306% fill. Gonçalves and Resende (2012) report 92.24% for their parallel multi-population BRKGA-CLP-S on BR1–15 with full support. Hardware, implementation and budgets differ. Table 3 of the technical paper lists the published value separately.

### Historical results for Offline CLP v15

Paired alternating runs on Debian 12 Bookworm (`4 vCPU`, 4 default `std::thread`, no OpenMP; optional `VEGA_CLP_THREADS` override). Constraints: full 100% bottom support and per-axis vertical rotation flags `(r1, r2, r3)`. Note on audit flags: the 4-vCPU Debian 12 runs invoked [`auditors/br_loader_and_auditor.py`](../auditors/br_loader_and_auditor.py) under `python -O` (checking pairwise non-overlap and 100% bottom-face support via explicit exceptions), while local Windows x64 verification ran `br_loader_and_auditor.py` under standard `python` without `-O` (all 5 invariant groups including `assert`-based bounds, orientation, and inventory checks active across 600+ instances, 0.05 s short budget, 3.0 s batch subset, and concurrent thread stress).

| Class | Box Types | Vega v13.2 (0.30 s) | Vega v14 (0.20 s) | Vega CLP v15 R1 (0.20 s) | Vega CLP v15 R2 (0.20 s) | Δ vs v14 (R1) | Δ vs v13.2 (R1) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BR01 | 3 | 93.855% | 94.209% | 94.465% | 94.452% | +0.256 pp | +0.610 pp |
| BR02 | 5 | 94.482% | 94.798% | 94.967% | 95.019% | +0.169 pp | +0.486 pp |
| BR03 | 8 | 94.734% | 95.122% | 95.420% | 95.430% | +0.298 pp | +0.686 pp |
| BR04 | 10 | 94.545% | 95.139% | 95.380% | 95.372% | +0.241 pp | +0.834 pp |
| BR05 | 12 | 94.410% | 95.014% | 95.235% | 95.239% | +0.221 pp | +0.825 pp |
| BR06 | 15 | 94.149% | 94.806% | 95.013% | 95.043% | +0.207 pp | +0.864 pp |
| BR07 | 20 | 93.715% | 94.465% | 94.673% | 94.709% | +0.208 pp | +0.958 pp |
| BR08 | 30 | 92.754% | 93.839% | 94.205% | 94.124% | +0.366 pp | +1.451 pp |
| BR09 | 40 | 91.950% | 93.255% | 93.477% | 93.535% | +0.222 pp | +1.527 pp |
| BR10 | 50 | 91.235% | 92.633% | 93.024% | 93.066% | +0.391 pp | +1.789 pp |
| BR11 | 60 | 90.603% | 92.055% | 92.444% | 92.484% | +0.389 pp | +1.842 pp |
| BR12 | 70 | 89.901% | 91.373% | 91.927% | 91.985% | +0.554 pp | +2.027 pp |
| BR13 | 80 | 89.267% | 90.833% | 91.415% | 91.374% | +0.582 pp | +2.148 pp |
| BR14 | 90 | 88.294% | 90.212% | 90.770% | 90.831% | +0.558 pp | +2.476 pp |
| BR15 | 100 | 87.817% | 89.636% | 90.224% | 90.213% | +0.588 pp | +2.407 pp |
| **Mean (BR1–7)** | **3–20** | **94.270%** | **94.793%** | **95.022%** | **95.038%** | **+0.229 pp** | **+0.752 pp** |
| **Mean (BR8–15)** | **30–100** | **90.228%** | **91.730%** | **92.186%** | **92.202%** | **+0.456 pp** | **+1.958 pp** |
| **Mean (BR1–15)** | **3–100** | **92.114%** | **93.159%** | **93.509%** | **93.525%** | **+0.350 pp** | **+1.395 pp** |

Repeat run summary (full 1,500 instances, 0.20 s budget):
- Vega CLP v15 Run 1: `95.022%` (BR1–7), `92.186%` (BR8–15), `93.509%` (BR1–15), mean `198.36 ms`, p95 `199.91 ms`, max `210.15 ms`, `1,500 / 1,500` pass (paired v13.2 @ 0.30 s: `92.114%`, mean `285.16 ms`).
- Vega CLP v15 Run 2: `95.038%` (BR1–7), `92.202%` (BR8–15), `93.525%` (BR1–15), mean `198.41 ms`, p95 `200.15 ms`, max `213.60 ms`, `1,500 / 1,500` pass (paired v13.2 @ 0.30 s: `92.122%`, mean `284.97 ms`).

### 3.0 s Batch Subset (15 instances, 1 per class)

Evaluated on 15 instances across `BR01..BR15` (one per class: indices `0, 101, 200, 301, ..., 1400`) at a 3.00 s budget:
- BR1–7 (7 instances): `95.208%` (v14: `95.088%`)
- BR8–15 (8 instances): `93.128%` (v14: `92.742%`)
- BR1–15 (15 instances): `94.099%` (v14: `93.837%`, `+0.262 pp`), mean latency `2.995 s`, max `3.009 s`, `15 / 15` pass.

This is a 15-instance subset, not the full 1,500-instance benchmark.

### Local Windows x64 Paired Verification (`v14 → v15`, Standard Python)

Sequential alternating runs on a local Windows x64 CPU (2 full repeats, standard `python` without `-O` so all `assert` checks in `br_loader_and_auditor.py` execute):
- **6-class slice (`BR01, BR04, BR08, BR12, BR14, BR15`, 600 instances @ 0.20 s):** Run 1 `92.040% → 92.489%` (`+0.449 pp`, 454W/51T/95L, `600/600` pass); Run 2 `92.048% → 92.494%` (`+0.446 pp`, 438W/56T/106L, `600/600` pass). Gains peak on BR14 (`+0.678..+0.691 pp`) and BR15 (`+0.672..+0.700 pp`).
- **3.0 s batch subset (exact same 15 instances):** Run 1 `93.595% → 94.016%` (`+0.421 pp`, `15/15` pass); Run 2 `93.601% → 94.068%` (`+0.467 pp`, `15/15` pass).

### Implementation Summary (`vega_offline_clp` v15)

- Parallel beam search over empty maximal spaces (EMS) and guillotine/simple blocks with precomputed `HotContact` contact arrays, `BlockFitIndex` bitmasks separating near-wall and interior candidates, exact dead-EMS pruning per LNS prefix, and incremental `RollReach` for `BR1–7`.
- Quadratic near-contact volume-completion score (`VCS_SQ`) and floor-first EMS selection.
- Embedded 40,128-byte quantized `int16` AVX2 MLP (`80 → 128 → 64 → 1` with skip connections) for candidate ranking, trained on 4.47M synthetic states (97.6k sibling groups) and validated on 553k disjoint synthetic states with no OR-Library BR instances in training or validation.
- 3-mode local 3D ruin LNS (EMS cavity ruin, anisotropic X/Y slab ruin, vertical top-gap ruin with support-dependency closure), screened multi-basin repair, and exposed-corner reinsertion.
- Default execution uses 4 stack-scoped `std::thread`s with zero persistent background threads; setting `VEGA_CLP_THREADS` (`[1, 96]`) enables optional scale-out via a synchronous serialized worker pool.

---

<a id="fleet-v16"></a>
<a id="fleet-v15"></a>
## 2. Fleet Planner v16

Paired alternating Linux runs against frozen v15 across 11 enterprise suites (**526 orders, 526/526 validated** under `python -O`, with an independent homogeneous oracle on every mixed order) saved **€34,750**, **10,660 kg CO₂**, **938 pallets**, and **18 vehicles**, with **0/188 worse-than-oracle** outcomes (strictly beating the oracle on 141/188 mixed orders) and faster mean solve times on all four mixed suites:

| Suite | Orders | Audit | v15 → v16 | Δ Pallets | Δ EUR (%) | Δ CO₂ (kg) | Mean ms (v15 → v16) | Worse Than Oracle |
|---|---:|:---:|---:|---:|---:|---:|---:|:---:|
| `C_UNSEEN_MIX` | 60 | 60/60 | €304,590 → **€293,480** | −278 | **−€11,110 (−3.65%)** | **−3,110** | 591.7 → **584.2** | **0 / 60** |
| `C_UNSEEN_SINGLE` | 60 | 60/60 | 259 → **253** veh | −143 | **−€8,700 (−2.32%)** | **−2,880** | 142.0 → 165.8 | — |
| `B_TEST_MIX` | 80 | 80/80 | €303,430 → **€298,240** | −310 | **−€5,190 (−1.71%)** | **−1,585** | 561.2 → **549.2** | **0 / 80** |
| `B_TEST_SINGLE` | 80 | 80/80 | 261 → **260** veh | −67 | **−€1,450 (−0.38%)** | **−480** | 137.6 → 147.2 | — |
| `B_DEV_MIX` | 40 | 40/40 | €136,470 → **€132,540** | −44 | **−€3,930 (−2.88%)** | **−1,355** | 551.0 → **538.3** | **0 / 40** |
| `B_DEV_SINGLE` | 40 | 40/40 | 119 → **118** veh | −88 | **−€1,450 (−0.84%)** | **−480** | 119.8 → 132.5 | — |
| `FUN_MIX` | 8 | 8/8 | 24 → **22** veh (€18,500 → €17,780) | +29 | **−€720 (−3.89%)** | **−290** | 526.7 → **506.1** | **0 / 8** |
| `FUN_SINGLE` | 8 | 8/8 | 17 → 17 veh | −6 | €0 (0.00%) | 0 | 81.7 → **81.0** | — |
| `T30` | 30 | 30/30 | 74 → **73** veh | −31 | **−€2,200 (−1.35%)** | **−480** | 126.5 → 141.9 | — |
| `A_EUR` | 60 | 60/60 | 121 → 121 veh | +8 | €0 (0.00%) | 0 | 97.2 → 108.3 | — |
| `A_AUTO` | 60 | 60/60 | 121 → 121 veh | −8 | €0 (0.00%) | 0 | 220.3 → 235.6 | — |

- **Independent local Windows x64 paired verification (`v15 → v16`, 160 orders = 320 audited solves):** `Suite A (EUR)` `51→51 (+0)`, `Suite B (EUR)` `77→76 (−€2,200)`, `trucks_30` `74→73 (−€2,200, −32 pallets)`, `Track2 MIX (30)` `−€3,990 (−168 pallets)`, brand-new `Unseen950k DE40 (20)` `130→126 (−4 veh, −€5,800, −3.08%)`, brand-new `Unseen950k MIX (20)` `229→219 (−10 veh, −€6,150, −2.53%, −212 pallets)` — total **−€20,340**, **−479 pallets**, **160/160 PASS**.
- **CO₂ override ABI & DP starvation guard:** The release v16 binaries (`vega_fleet_planner.so` `764fa2ca...`, `vega_fleet_planner.dll` `e341b6c5...`) preserve `vega_fleet_solve_mix_v2(..., vehicle_co2_kg)` and the audited 3-plan Pareto frontier (`min_eur`, `min_co2`, `min_vehicles`), and include a zero-drift Step-2 DP starvation guard verified on 218 Linux Xeon MIX orders (216/218 exact ties vs initial v16, 0 regressions on `FUN_MIX`/`B_DEV_MIX`/`B_TEST_MIX`/`UNSEEN_3000_3029`) and 30 unseen Windows orders (`12W / 18T / 0L`, −€2,670 vs initial v16, −€4,120 vs v15; `C_unseen_3010_a4` €6,160 → **€5,590**, 8 vehicles, 5/5 PASS).

### Earlier Fleet Planner v15 release check

The earlier v15 Linux build ran on four vCPUs. Suite B uses 40 development orders and 80 test orders. Each mixed solve considers eight vehicle types. The three totals below sum separate choices per order using scenario tariffs and estimated emissions per trip.

| Current v15 | Orders | Min cost | Min CO₂ | Min vehicles | Mean time |
|---|---:|---:|---:|---:|---:|
| Development | 40 | €135,950 | 48,410 kg | 115 | 520.3 ms |
| Test | 80 | €302,320 | 108,660 kg | 255 | 535.6 ms |

In the same release check, the initial v15 build returned 108,740 kg on the test set. Updating the vehicle emission factors used in search brought that estimate down by 80 kg. The minimum cost and vehicle count stayed the same. With only DE 40t trucks and EUR pallets, both builds used 261 vehicles on the test set. The current build averaged 109.0 ms.

### Paired runs before the CO₂ update

| Suite B test, 80 orders | v14 | Initial v15 | Change | Mean solver time, v14 → v15 |
|---|---:|---:|---:|---:|
| DE 40t, EUR pallets, run 2 | 267 trucks | 261 trucks | −2.25% | 51.0 → 109.6 ms |
| Mixed cost, run 1 | €319,830 | €302,210 | −5.51% | 283.6 → 538.3 ms |
| Mixed cost, run 2 | €320,250 | €302,290 | −5.61% | 289.5 → 538.6 ms |

Three orders cost more in run 1 and two in run 2. Time limits allow different plans across runs. Each run covered 180 orders in two modes each, including 60 Suite A orders. All 720 results across both builds passed the audit in each run. See [section 5.2](VEGA_TECHNICAL_PAPER.pdf#page=5).

### Historical comparison of v13.2 and v14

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

In a separate Windows x64 rerun, Eurotruck passed all 60 orders. Suite A used 52 trucks and 1,158 pallets (63.26 ms mean). Suite B used 87 trucks and 2,316 pallets (119.19 ms). The combined mean was 91.22 ms. The earlier run averaged 132.95 ms with 139 trucks and 3,492 pallets. The runs do not establish a speedup. [Per-order results](../examples/eurotruck_audit.csv)

### Why check every stop?

Unloading a 7 t crate took the drive axle **742 kg over its limit** in a control layout that passed at departure. Fleet Planner v16 kept the same two crates on the same trailer and changed their positions.

| Layout | Front / rear crate x (mm) | Departure | After stop 1 | Empty |
| --- | ---: | ---: | ---: | ---: |
| Manual control | 0 / 10,500 | 10,832 kg | **12,242 kg** | 4,964 kg |
| Fleet Planner v16 | 5,034 / 8,034 | 8,261 kg | **7,932 kg** | 4,964 kg |

Drive axle loads are rounded to the nearest kg. In this constructed test, each crate measures 3,000 × 2,400 × 1,600 mm. The rear crate comes off first, leaving 8.5 t at the front. Positions are measured from the front bulkhead to each leading edge. The EU_TRAILER_DE_40T preset uses an 11,500 kg drive axle limit. See technical paper `5.2.

Run `python examples/axle_case.py` from the repository root to check [both saved layouts](../examples/axle_case.json). [Directive 96/53/EC, Annex I](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:01996L0053-20190814), points 3.4.2 and 4.1, gives the drive axle limit and the minimum 25% drive share for international traffic.
- **Windows x64 paired verification:** `Suite B` 76–77 vehicles (vs. 86 in v13.2), `DE 40t` 614 vehicles (vs. 682–684), `ISO 40ft HC` 730–734 vehicles (vs. 803–804), `Suite A` / `trucks_30` / `csv_20` 1.3–2.1× faster than v13.2 with identical vehicle counts.

---

<a id="online"></a>

## 3. Online packing (v11 / v13)

Setting 1 (S1) measures fill under each method’s own support rules. Vega and Packing Configuration Tree (PCT) see only the current item (K=1). Adjustable Robust Reinforcement Learning (AR2L) sees up to five (K=5). All must place the first item. The extra audit checks ≥70% base support and center of mass. PCT and AR2L each pass 46/400 under that additional criterion. This does not imply failure under their original rules. Full support requires 100% of each base and is a separate experiment.

The optional online K=1 module (decoupled from the offline CLP and Fleet solvers) uses a 1.07 MB CPU-only C++20 AVX2 stack (`Photon` + `Pulsar`) with 4-fold $C_4$ rotational averaging and residual-air value bounding $\hat{V}(S) = F_{\mathrm{cur}}(S) + \mathrm{TopAir}(S)\cdot\sigma(z_\theta(S))$.

Evaluation sets: **Zhao-300** uses indices `[1500:1600]` from `rs.pt`, `cut_1.pt`, and `cut_2.pt`; **All-400** adds `[0:100]` from `ar2l_eval_discrete.pt`.

| Method ($10\times 10\times 10$) | S1 Zhao-300 | S1 All-400 | Full support All-400 | Avg ms* | Extra audit (S1) |
| :--- | ---: | ---: | ---: | ---: | :---: |
| Vega v13 (Photon + Pulsar, CPU) | 77.66% | 77.23% | 69.74% | 133.9 ms | 400 / 400 |
| Vega v11 Fast (CPU) | 77.13% | 76.12% | 68.47% | 67.7 ms | 400 / 400 |
| AR2L (NeurIPS 2023, K=5, PyTorch CPU) | 75.82% | 75.98% | — | 189.1 ms | 46 / 400 (9/21/12/4) |
| PCT (ICLR 2022, K=1, PyTorch CPU) | 75.56% | 75.76% | 54.12% | 188.1 ms | 46 / 400 (4/23/18/1) |

- Two-sided paired Wilcoxon tests (unadjusted): Vega v13 vs. PCT: Zhao-300 `+2.10 pp` ($p = 1.22\times 10^{-5}$), All-400 `+1.47 pp` ($p = 2.40\times 10^{-4}$); vs. AR2L: Zhao-300 `+1.84 pp` ($p = 1.51\times 10^{-4}$), All-400 `+1.25 pp` ($p = 1.46\times 10^{-3}$).
- \*Vega runtimes were averaged over 300 Zhao episodes on 8 CPU threads; PCT and AR2L were timed separately over 30 Zhao episodes on single-thread PyTorch CPU, so runtime numbers are indicative only.
- In 6-orientation mode over 300 Zhao episodes, Vega v13 reaches `83.50%` in `87.2 ms`.
