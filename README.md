# Vega 3D

C++20 optimization engine for 3D container loading, multi-palletization, and 5-axle truck fleet planning.

Vega determines how to arrange cargo, how many vehicles to use, and where to place each pallet or carton — enforcing orientation masks, bottom support, stacking limits, cargo segregation, rear-door LIFO, and European 5-axle static loads after every delivery stop. It runs on x86-64 CPUs (Linux and Windows) with no GPU or cloud dependency.

I developed Vega independently, from the C++20 packing solvers and quantized ranking model to the REST API, standalone validators, and interactive 3D workbench. The C++ core is commercially licensed; this repository contains the OpenAPI specification, Python client example, standalone solution validators, and technical documentation.

[Live demo](https://vegaload.eu) · [API docs](https://vegaload.eu/docs) · [Technical paper (PDF)](./docs/VEGA_TECHNICAL_PAPER.pdf) · [Executive brief](https://vegaload.eu/PITCH_ONEPAGER.html) · [Full benchmarks](./docs/BENCHMARKS.md)

**A truck can pass at departure and overload its drive axle at the first delivery.** In a two-crate test, unloading 7 t pushed the control layout from 10,832 to 12,242 kg (limit 11,500 kg). Fleet Planner v16 kept the same trailer and delivery order. Drive axle load went from 8,261 to 7,932 kg.

[Replay both layouts](./examples/axle_case.py) with `python examples/axle_case.py` from the repository root. The public validator runs without the solver.

![Vega 3D shows 161 of 240 boxes packed into a 20 ft ISO container at 98.7% volume utilization, with the center of gravity marked](./docs/vegaload-workbench.png)

## Try it

```bash
python examples/client_quickstart.py
```

The script sends a 19.8-ton trailer load and a 20ft ISO container load to the [live API](https://vegaload.eu/docs), then checks both layouts locally with the [standalone validators](./auditors). It uses only the Python 3.10+ standard library.

The last request shows how to compare cost and emissions. Both vehicles fit the same two crates. With the example tariffs and per-trip emissions, `min_eur` selects the van (€450, 200 kg CO₂) and `min_co2` selects the rigid truck (€780, 90 kg CO₂). The main loading plan still follows the cost objective.

## Capabilities

- **Container loading (`vega_offline_clp` v17):** single-container 3D packing under 100% bottom support and per-axis vertical rotation masks `(r1, r2, r3)`.
- **Fleet load planning (`vega_fleet_planner` v16):** two-stage palletization (`EUR`, `EUR_HEAVY`, `IND`, `HALF_EUR`, `GMA`, `CP3`, custom, or loose cargo) with parallel `plan_auto_pallet`, full-height fragile underbedding and roof-fitted 2D capping, half-height `<= 1,190 mm` Tier-2 manifests with atomic-column DP, cross-stop heavy/light axle balancing, 14 vehicle and ISO container presets (including 2-lane maritime pinwheel: 11 EUR in 20ft, 25 in 40ft), 6-group segregation (`FOOD`, `HAZMAT`, `CHEMICAL`, `ODOR`, `PHARMA`, `CHILLED`), rear-door LIFO, GLEC/EEA `co2_kg_per_trip` accounting (`vega_fleet_solve_mix_v2`), and 2-beam 5-axle static balance checked at departure and after every unloading stop.
- **Mixed fleet optimization (`AUTO_FLEET_MIX` v16)** compares valid plans found within the search budget. Read `solution.pareto_frontier` for the lowest cost, lowest emissions and fewest vehicles. These choices can coincide. Set `vehicle_co2_kg` by vehicle code to override the default factors. Each trip contributes to the total.
- **Online conveyor packing (optional, `K=1`):** separate 1.07 MB CPU neural module for single-item streams without lookahead — 77.66% mean fill on Zhao-300 with 400/400 physics checks passed. [Preview and support rules](./docs/BENCHMARKS.md#online).
- **Integration:** thread-safe C ABI (`thread_local` solver state) for C++, Python, C#, Java, Go, or Rust; OpenAPI 3.0.3 REST server ([`api/openapi.json`](./api/openapi.json)), ERP/WMS CSV import, and printable HTML/SVG loading manifests.

## Benchmarks

### 1. Offline CLP v17

The v17 benchmark build averaged **93.8392%** fill on 1,500 BR1–BR15 cases with four vCPUs. Mean solver time was **197.43 ms**, p95 was **198.22 ms** and the maximum was **204.54 ms**. **1,495 of 1,500** solves finished within 200 ms. All 1,500 layouts passed validation.

The 200 ms target applies to the native search. HTTP and Python validation take additional time. The full run compared two v17 candidates (93.8187% and 93.8392%). The two earlier v15 runs averaged 93.509% and 93.525% on the same suite. Those are historical comparisons.

[Per-class results, synthetic tests and build details](docs/BENCHMARKS.md#offline-v17) · [Technical paper, section 5.1](docs/VEGA_TECHNICAL_PAPER.pdf#page=5)

### 2. Fleet Planner v16

Across 11 paired suites against frozen v15 (**526 orders, 526/526 validated** under `python -O`, with an independent homogeneous oracle on every mixed order), Fleet Planner v16 saved **€34,750**, **10,660 kg CO₂**, **938 pallets**, and **18 vehicles**, with **0/188 worse-than-oracle** outcomes (strictly beating the oracle on 141/188 orders) and faster mean solve time on all four mixed suites:

| Suite | Orders | v15 → v16 | Δ EUR (%) | Δ Pallets | Δ CO₂ (kg) | Mean ms (v15 → v16) | Worse Than Oracle |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: | :---: |
| **`C_UNSEEN_MIX`** *(brand-new unseen)* | 60 | €304,590 → **€293,480** | **−€11,110 (−3.65%)** | −278 | **−3,110** | 591.7 → **584.2** | **0 / 60** |
| **`C_UNSEEN_SINGLE`** *(DE 40t EUR)* | 60 | 259 → **253** veh | **−€8,700 (−2.32%)** | −143 | **−2,880** | 142.0 → 165.8 | — |
| **`B_TEST_MIX`** *(held-out test)* | 80 | €303,430 → **€298,240** | **−€5,190 (−1.71%)** | −310 | **−1,585** | 561.2 → **549.2** | **0 / 80** |
| **`B_TEST_SINGLE`** *(DE 40t EUR)* | 80 | 261 → **260** veh | **−€1,450 (−0.38%)** | −67 | **−480** | 137.6 → 147.2 | — |
| **`B_DEV_MIX`** *(dev)* | 40 | €136,470 → **€132,540** | **−€3,930 (−2.88%)** | −44 | **−1,355** | 551.0 → **538.3** | **0 / 40** |
| **`FUN_MIX`** *(enterprise showcase)* | 8 | 24 → **22** veh (€18,500 → **€17,780**) | **−€720 (−3.89%)** | +29 | **−290** | 526.7 → **506.1** | **0 / 8** |
| **`T30`** *(30 truck orders)* | 30 | 74 → **73** veh | **−€2,200 (−1.35%)** | −31 | **−480** | 126.5 → 141.9 | — |
| **`Suite A`** *(EUR / AUTO, 0 regressions)* | 120 | 121 → 121 veh (each) | €0 (0.00%) | −8 (AUTO) | 0 | 97–220 → 108–236 | — |

- Local Windows x64 paired verification on 160 orders (including 40 brand-new unseen orders) confirmed **−€20,340**, **−479 pallets**, and **160/160 PASS**; the release build also includes a zero-drift Step-2 DP starvation guard verified across 218 Linux Xeon orders and 30 unseen Windows orders (`12W / 18T / 0L`, −€2,670 vs. initial v16, −€4,120 vs. v15).

[Full 11-suite v16 tables, paired v14/v15 history and release checks](docs/BENCHMARKS.md#fleet-v16) · [Technical paper, section 5.2](docs/VEGA_TECHNICAL_PAPER.pdf#page=5)

#### Earlier comparison of v13.2 and v14

Evaluated on Debian 12 Bookworm (4 vCPU) and verified with [`auditors/vega_fleet_audit.py`](./auditors/vega_fleet_audit.py) under `python -O`.

| Workload | Orders | Vega v14 result | Comparison / reference | Mean latency | Validated |
| :--- | ---: | :--- | :--- | ---: | :---: |
| Multi-stop 40t EU trailers (EUR) | 30 | **74 vehicles** | Greedy Shelf: 97 vehicles (17 axle fails); OR-Tools CP-SAT: 20/30 solved in 26.7 s* | 71 ms | 30 / 30 |
| Mixed fleet + ADR (`AUTO_FLEET_MIX`) | 100 | **−7.2%** vs. best homogeneous (**−22.6%** vs. fixed 40t) | **−23.6%** vs. best homogeneous (**−55.5%** vs. fixed 40t) on FOOD + HAZMAT | 110–222 ms | 100 / 100 |
| Mixed fleet hybrid (8 vehicle types) | 120 | **−2.3%** vs. best homogeneous | **−11.6%** vs. Vega v13.2 mix | 342 ms | 120 / 120 |
| Heavy multi-stop & ISO 40ft HC | 270 | **−9.5% to −12.8%** fewer vehicles vs. v13.2 | 75 (heavy EUR), 609–610 (DE 40t), 724–725 (ISO 40ft HC) | 56–185 ms | 270 / 270 |
| Stress, loose cargo & Eurotruck suites | 341 | 5-axle LIFO & loose balance checks | 250 fixed-seed stress + 30 EUR + 1 loose 19.8t + 60 Eurotruck | 0.4–133 ms | 341 / 341 |

Notes on evaluation scope and limitations:
- \*External `trucks_30` references use a floor-only single-ordering palletizer (`max_h=1800 mm`): OR-Tools CP-SAT ran with a 15 s/vehicle cap (10/30 timed out); Greedy Shelf had no axle-balance model (17/30 trips violated drive-axle or lateral limits).
- Unique orders validated under `python -O`: **581 / 581** homogeneous Fleet orders (a 20-order overlapping CSV subset passes 20 / 20 separately without double-counting), **220 / 220** `AUTO_FLEET_MIX` orders, and **60 / 60** Eurotruck orders.
- Fleet workloads use synthetic industrial order sets and scenario tariffs; `stress250` uses reproducible fixed seeds (`814000..814249`). All solvers are time-budgeted heuristics without a global optimality proof, so exact vehicle counts can vary slightly across CPU speeds. Full paired `v13.2 → v14` tables (Linux and Windows) are in [`docs/BENCHMARKS.md`](./docs/BENCHMARKS.md).

## Solution Validators

This repository publishes the standalone Python validators used in testing. Both use only the Python standard library and do not import the solver:

- [`auditors/vega_fleet_audit.py`](./auditors/vega_fleet_audit.py) — checks inventory counts, orientations, pallet and vehicle bounds, 2D sweep-line support area, center-of-mass support, vertical load transfer, rigid 90° pallet rotation, second-tier stacking, cargo compatibility, rear-door LIFO, and per-stop 2-beam 5-axle static equilibrium. Uses explicit checks that remain active under `python -O`.
- [`auditors/br_loader_and_auditor.py`](./auditors/br_loader_and_auditor.py) — checks bounds, `(r1, r2, r3)` orientations, inventory limits, pairwise 3D non-overlap, and 100% bottom-face support on OR-Library `thpack1..15`. Run with standard `python` (without `-O` or `-OO`) because bounds, orientation, and inventory checks use `assert` statements.

## Engineering Decisions

- **No OpenMP or ML runtime dependencies:** Early multi-threaded builds using external thread pools caused contention under a concurrent HTTP server and added runtime dependencies (`libgomp`, PyTorch/ONNX). Production solvers use stack-scoped `std::thread` workers (4 default threads) and `thread_local` scratch buffers instead.
- **Embedded ranking model.** The 12 KB `int16` model scores placements in the C++ search loop. This keeps inference on the CPU and removes the need to ship a separate runtime or model file.
- **Search budget.** Wider search at the first two levels improved mean fill from 93.8187% to 93.8392% in the full v17 comparison. Five of 1,500 solves exceeded 200 ms. We track the maximum alongside the mean.
- **Unaligned 128-bit vector width on Windows x64:** Windows x64 guarantees 16-byte stack alignment (not 32-byte), so unguarded `vmovdqa %ymm` spills can fault. Windows `.dll` builds enforce `-mprefer-vector-width=128 -Wa,-muse-unaligned-vector-move` and are verified to 0 aligned-YMM memory instructions via `objdump`.
- **Per-stop statics instead of departure-only checks:** Unloading from the rear shifts the remaining center of mass forward toward the kingpin, which can overload the tractor drive axle on stop 2 even when departure loads are legal. Fleet Planner therefore evaluates the 2-beam 5-axle model after every unloading stop.
- **Validation.** The fleet validator raises explicit exceptions. Run the container validator under standard Python because `-O` disables its assertions. Both validators run after the native solver returns.

## Packaging & Runtime

- **Binaries:** self-contained C++20 shared libraries (`.so` for Linux x86-64, GLIBC ≤ 2.36, static `libstdc++`/`libgcc`; `.dll` for Windows x64), no OpenMP, no GPL/copyleft runtime dependencies.
- **Deployment:** `< 150 MB` Docker image with REST API, `X-Vega-Key` auth, concurrency limiter (`VEGA_MAX_CONCURRENT`), CSV import, and HTML/SVG loading manifests.

## Licensing & Contact

Vega 3D is an independently engineered C++20 optimization stack available for commercial technology licensing into WMS, TMS, ERP, and 3PL platforms:

- **Annual Enterprise / OEM License (Binary SDK + optional Source Escrow):** non-exclusive on-premise Linux `.so` / Windows `.dll` libraries and REST API container for WMS, TMS, ERP, and 3PL platforms.
- **Full IP Source-Code License / Technology Acquisition:** commercial transfer of full C++20 source-code access, build scripts, and internal audit suites (non-exclusive source license or full IP asset purchase — technology only, not a personal buyout).
- **24-Hour Shadow Benchmark:** send 20–50 anonymized CSV orders to compare vehicle count, fill rate, and 5-axle compliance against your current planning baseline, or request binary evaluation packages.

Contact **Oleksii Pometun**:

- Email: [oleksii.pometun@vegaload.eu](mailto:oleksii.pometun@vegaload.eu)
- LinkedIn: [linkedin.com/in/oleksii-pometun](https://www.linkedin.com/in/oleksii-pometun)
- Live demo: [https://vegaload.eu](https://vegaload.eu)
