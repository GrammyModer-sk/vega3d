# Vega 3D

C++20 optimization engine for 3D container loading, multi-palletization, and 5-axle truck fleet planning.

Vega determines how to arrange cargo, how many vehicles to use, and where to place each pallet or carton — enforcing orientation masks, bottom support, stacking limits, cargo segregation, rear-door LIFO, and European 5-axle static loads after every delivery stop. It runs on x86-64 CPUs (Linux and Windows) with no GPU or cloud dependency.

I developed Vega independently, from the C++20 packing solvers and quantized ranking model to the REST API, standalone validators, and interactive 3D workbench. The C++ core is commercially licensed; this repository contains the OpenAPI specification, Python client example, standalone solution validators, and technical documentation.

[Live demo](https://vegaload.eu) · [API docs](https://vegaload.eu/docs) · [Technical paper (PDF)](./docs/VEGA_TECHNICAL_PAPER.pdf) · [Executive brief](https://vegaload.eu/PITCH_ONEPAGER.html) · [Full benchmarks](./docs/BENCHMARKS.md)

![Vega 3D shows 161 of 240 boxes packed into a 20 ft ISO container at 98.7% volume utilization, with the center of gravity marked](./docs/vegaload-workbench.png)

## Try it

```bash
python examples/client_quickstart.py
```

The script sends a 19.8-ton trailer load and a 20ft ISO container load to the [live API](https://vegaload.eu/docs), then checks both layouts locally with the [standalone validators](./auditors). It uses only the Python 3.10+ standard library.

The last request shows how to compare cost and emissions. Both vehicles fit the same two crates. With the example tariffs and per-trip emissions, `min_eur` selects the van (€450, 200 kg CO₂) and `min_co2` selects the rigid truck (€780, 90 kg CO₂). The main loading plan still follows the cost objective.

## Capabilities

- **Container loading (`vega_offline_clp`):** single-container 3D packing under 100% bottom support and per-axis vertical rotation masks `(r1, r2, r3)`.
- **Fleet load planning (`vega_fleet_planner` v15):** two-stage palletization (`EUR`, `EUR_HEAVY`, `IND`, `HALF_EUR`, `GMA`, `CP3`, custom, or loose cargo) with parallel `plan_auto_pallet` into 14 vehicle and ISO container presets (including 2-lane maritime pinwheel: 11 EUR in 20ft, 25 in 40ft), second-tier stacking, 6-group segregation (`FOOD`, `HAZMAT`, `CHEMICAL`, `ODOR`, `PHARMA`, `CHILLED`), rear-door LIFO, GLEC/EEA `co2_kg_per_trip` accounting, and 2-beam 5-axle static balance checked at departure and after every unloading stop.
- **Mixed fleet optimization (`AUTO_FLEET_MIX` v15)** compares valid plans found within the search budget. Read `solution.pareto_frontier` for the lowest cost, lowest emissions and fewest vehicles. These choices can coincide. Set `vehicle_co2_kg` by vehicle code to override the default factors. Each trip contributes to the total.
- **Online conveyor packing (optional, `K=1`):** separate 1.07 MB CPU neural module for single-item streams without lookahead — 77.66% mean fill on Zhao-300 with 400/400 physics checks passed (vs. 46/400 for PCT and AR2L; full table in [`docs/BENCHMARKS.md`](./docs/BENCHMARKS.md)).
- **Integration:** thread-safe C ABI (`thread_local` solver state) for C++, Python, C#, Java, Go, or Rust; OpenAPI 3.0.3 REST server ([`api/openapi.json`](./api/openapi.json)), ERP/WMS CSV import, and printable HTML/SVG loading manifests.

## Benchmarks

### 1. Offline 3D Container Loading (`vega_offline_clp` v15, OR-Library BR1–BR15)

100% bottom support, per-axis `(r1, r2, r3)` orientation masks, paired alternating runs on Debian 12 Bookworm (4 vCPU, 4 default `std::thread`; optional `VEGA_CLP_THREADS` override). Checked by [`auditors/br_loader_and_auditor.py`](./auditors/br_loader_and_auditor.py).

| Solver | Time budget | BR1–7 (700) | BR8–15 (800) | BR1–15 (1,500) | Mean latency | Validated |
| :--- | :--- | ---: | ---: | ---: | ---: | :---: |
| **Vega CLP v15 (Run 1)** | 0.20 s | 95.022% | 92.186% | **93.509%** | 198.4 ms | 1,500 / 1,500 |
| **Vega CLP v15 (Run 2)** | 0.20 s | 95.038% | 92.202% | **93.525%** | 198.4 ms | 1,500 / 1,500 |
| Vega CLP v14 (ref.) | 0.20 s | 94.793% | 91.730% | 93.159% | 197.5 ms | 1,500 / 1,500 |
| Vega v13.2 (paired) | 0.30 s | 94.271% | 90.234% | 92.118% | 285.1 ms | 1,500 / 1,500 |
| BRKGA (C++20) | 0.50 s | — | — | 80.31% | 504.0 ms | 1,500 / 1,500 |
| Greedy DFTRC-2 | greedy | — | — | 74.87% | 1.0 ms | 1,500 / 1,500 |

Offline CLP v15 improves mean volume utilization by +0.35 to +0.38 pp over v14 (+1.40 pp over v13.2 at 30% lower latency), +18.6 pp over Greedy DFTRC-2, and +13.2 pp over C++20 BRKGA. Time budgets are soft search cutoffs; post-pass cleanup adds minor tail latency (max 210.2–213.6 ms on the 200 ms budget; 504.0 ms mean on the 500 ms BRKGA budget). Candidate placements are ranked by an embedded 40 KB quantized `int16` MLP trained on 4.47M synthetic states with no BR benchmark instances. In a 3.0 s batch pass on a 15-instance subset (one per class BR1–BR15), Offline CLP v15 reaches 94.099% (95.208% BR1–7, 93.128% BR8–15) in 3.00 s mean time.

Per-class BR01–BR15 numbers, local Windows paired `v14 → v15` checks (run under standard `python` with all assertions active), and the optional online K=1 reference benchmarks are in [`docs/BENCHMARKS.md`](./docs/BENCHMARKS.md).

### 2. Fleet Planner v15

On 80 synthetic multi-stop orders, v15 used **261 trucks** with DE 40t vehicles and EUR pallets (109.0 ms per order). With eight vehicle types available, the lowest-cost plans totaled **€302,320** at scenario rates. The lowest-emissions plans totaled **108,660 kg CO₂** and the fewest-vehicle plans used **255 vehicles**. These are separate choices for the same orders. Mixed solves averaged 535.6 ms.

[Paired v14 and v15 results and release checks](docs/BENCHMARKS.md#fleet-v15) · [Technical paper, section 5.2](docs/VEGA_TECHNICAL_PAPER.pdf#page=6)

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
- **40 KB `int16` ranking model over external neural nets:** Under a 0.20 s budget, external inference overhead and cache misses cost more search depth than the scoring gain returned. Compiling a quantized `int16` Skip-MLP directly into the AVX2 binary keeps weights inside L1/L2 cache and lifts BR8–BR15 with no external model files.
- **Rejecting tail-latency regressions over marginal mean gains:** Several experimental search extensions added ~0.02 pp on average while pushing worst-case latency past 300 ms, and separate high-core-count lab configurations required dedicated 64-vCPU servers rather than commodity hardware. Both were kept out of the production binary in favor of predictable ~200 ms behavior on standard 4-vCPU machines.
- **Unaligned 128-bit vector width on Windows x64:** Windows x64 guarantees 16-byte stack alignment (not 32-byte), so unguarded `vmovdqa %ymm` spills can fault. Windows `.dll` builds enforce `-mprefer-vector-width=128 -Wa,-muse-unaligned-vector-move` and are verified to 0 aligned-YMM memory instructions via `objdump`.
- **Per-stop statics instead of departure-only checks:** Unloading from the rear shifts the remaining center of mass forward toward the kingpin, which can overload the tractor drive axle on stop 2 even when departure loads are legal. Fleet Planner therefore evaluates the 2-beam 5-axle model after every unloading stop.
- **Explicit verifier exceptions and honest benchmark scope:** `vega_fleet_audit.py` raises explicit exceptions rather than `assert` so checks stay active under `python -O`, while `br_loader_and_auditor.py` is run under standard `python`. Although the embedded 40 KB ranking model was trained strictly on synthetic states with zero BR overlap, search strategies were evaluated on BR1–BR15 during development — performance on unseen customer orders should always be validated on real CSV exports. Reported latencies measure native C++ solve time and exclude HTTP overhead and post-solve Python validation.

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
