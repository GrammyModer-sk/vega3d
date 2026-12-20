# Vega 3D

C++20 library for 3D container loading, multi-palletization, and 5-axle truck load planning.

Vega computes 3D load plans under box orientation, bottom-support, stacking, cargo segregation, rear-door LIFO, and EU axle-load constraints. It runs on x86-64 CPUs (Linux and Windows) with no GPU or external ML runtime.

[Live demo](https://vegaload.eu) · [API docs](https://vegaload.eu/docs) · [Technical paper (PDF)](./docs/VEGA_TECHNICAL_PAPER.pdf) · [Executive brief](./docs/PITCH_ONEPAGER.html) · [Full benchmarks](./docs/BENCHMARKS.md)

![Vega 3D web workbench showing a 20ft ISO container packed to 98.1% utilization with CoG overlay](./docs/vegaload-workbench.jpg)

## Try it

```bash
python examples/client_quickstart.py
```

The script sends a 19.8-ton trailer load and a 20ft ISO container load to the live API at `https://vegaload.eu`, then checks both returned layouts locally with the standalone Python validators in [`auditors/`](./auditors). Requires Python 3.10+ standard library only.

## Capabilities

- **Container loading (`vega_offline_clp`):** single-container 3D packing under full bottom support and per-axis vertical rotation masks `(r1, r2, r3)`.
- **Fleet load planning (`vega_fleet_planner`):** two-stage palletization (`EUR`, `EUR_HEAVY`, `IND`, `HALF_EUR`, `GMA`, `CP3`, custom, or loose cargo) into 14 vehicle and ISO container presets (including 2-lane maritime pinwheel: 11 EUR in 20ft, 25 in 40ft), second-tier stacking, 6-group segregation (`FOOD`, `HAZMAT`, `CHEMICAL`, `ODOR`, `PHARMA`, `CHILLED`), rear-door LIFO, and 2-beam 5-axle static balance checked at departure and after every unloading stop.
- **Mixed fleet optimization (`AUTO_FLEET_MIX`):** selects minimum-cost heterogeneous vehicle combinations across trailers, rigid trucks, and vans under each vehicle's geometry, payload, and segregation rules.
- **Integration:** thread-safe C ABI (`thread_local` solver state) for C++, Python, C#, Java, Go, or Rust; OpenAPI 3.0.3 REST server ([`api/openapi.json`](./api/openapi.json)), ERP/WMS CSV import, and printable HTML/SVG loading manifests.

## Benchmarks

### 1. Offline 3D Container Loading (OR-Library BR1–BR15)

100% bottom support, per-axis `(r1, r2, r3)` orientation masks, paired alternating runs on Debian 12 Bookworm (4 vCPU, 4 `std::thread`). Every output is checked by [`auditors/br_loader_and_auditor.py`](./auditors/br_loader_and_auditor.py).

| Solver | Time budget | BR1–7 (700) | BR8–15 (800) | BR1–15 (1,500) | Mean latency | Validated |
| :--- | :--- | ---: | ---: | ---: | ---: | :---: |
| **Vega v14 (Run 1)** | 0.20 s | 94.793% | 91.730% | **93.159%** | 197.5 ms | 1,500 / 1,500 |
| **Vega v14 (Run 2)** | 0.20 s | 94.785% | 91.710% | **93.145%** | 197.5 ms | 1,500 / 1,500 |
| Vega v13.2 (paired) | 0.30 s | 94.278% | 90.251% | 92.130% | 284.8 ms | 1,500 / 1,500 |
| BRKGA (C++20) | 0.50 s | — | — | 80.31% | 504.0 ms | 1,500 / 1,500 |
| Greedy DFTRC-2 | greedy | — | — | 74.87% | 1.0 ms | 1,500 / 1,500 |

Time budgets are soft search cutoffs; post-pass cleanup adds minor tail latency (max 218.6 ms on the 200 ms budget; 504.0 ms mean on the 500 ms BRKGA budget). Candidate placements are ranked by an embedded 40 KB quantized `int16` MLP trained on 4.47M synthetic states with no BR benchmark instances. In a 3.0 s batch pass on a 15-instance subset (one per class BR1–BR15), Vega v14 reaches 93.837% mean volume utilization in 2.99 s.

See [`docs/BENCHMARKS.md`](./docs/BENCHMARKS.md) for the per-class BR01–BR15 breakdown and the optional online K=1 reference benchmarks.

### 2. Multi-Stop 5-Axle Fleet Planning (`vega_fleet_planner` v14)

Paired alternating runs against frozen Vega v13.2 on Debian 12 Bookworm (4 vCPU), verified with [`auditors/vega_fleet_audit.py`](./auditors/vega_fleet_audit.py) under `python -O`.

| Suite | Orders | Result (v13.2 → v14) | v14 latency | Validated |
| :--- | ---: | :--- | ---: | :---: |
| Suite B (heavy multi-stop, EUR) | 30 | 86 → **75 vehicles** (−12.8%), 2,242 → 1,983 pallets (−11.6%) | 56 ms | 30 / 30 |
| DE 40t (Track 2, AUTO EUR/IND) | 120 | 676 → **609–610 vehicles** (−9.8%), −2.6% pallets | 181 ms | 120 / 120 |
| ISO 40ft HC (Track 2, AUTO EUR/IND) | 120 | 801 → **724–725 vehicles** (−9.5%), −1.9% pallets | 185 ms | 120 / 120 |
| Suite A / `trucks_30` (EUR) | 60 | 52 / 74 vehicles (same count, 20–36% faster) | 42–69 ms | 60 / 60 |
| `stress250` + loose 33-crate case | 251 | 442 → **438 vehicles** + 1 trailer (63.4% vol, Drive 10,948 kg) | 3.1 / 0.4 ms | 251 / 251 |
| `AUTO_FLEET_MIX` (real + ADR) | 100 | **€376,300** (−7.2% vs. best homog., −22.6% vs. fixed 40t) | 110–222 ms | 100 / 100 |
| `AUTO_FLEET_MIX` (Track 2) | 120 | **€1,241,470** (−2.3% vs. best homog., −11.6% vs. v13.2 mix) | 342 ms | 120 / 120 |
| `vega_eurotruck_2stage` (EUR → 13.6 m) | 60 | 5-axle LIFO trailer plans | 2 / 133 ms | 60 / 60 |

Notes on evaluation scope and limitations:
- Unique homogeneous orders checked: **581 / 581** (`csv_20` overlaps trips 1–20 of `trucks_30` and passes 20 / 20 separately without double-counting), plus **220 / 220** `AUTO_FLEET_MIX` orders and **60 / 60** Eurotruck orders.
- External reference on `trucks_30` (floor-only): Google OR-Tools CP-SAT solved 20 / 30 orders within its cap (26.7 s mean); Greedy Shelf required 97 vehicles with 17 axle-load violations.
- Because the fleet solver uses a time-budgeted multi-threaded search, counts can vary slightly across hardware (Windows x64 paired runs: 76–77 vehicles on Suite B, 614 on DE 40t, 730–734 on ISO 40ft HC).
- Track 2 uses synthetic multi-stop orders and scenario tariffs; `stress250` uses reproducible fixed seeds (`814000..814249`). All solvers are time-budgeted heuristics without a global optimality proof.

## Solution Validators

This repository publishes the standalone Python validators used in testing. Both use only the Python standard library and do not import the solver:

- [`auditors/vega_fleet_audit.py`](./auditors/vega_fleet_audit.py) — checks inventory counts, orientations, pallet and vehicle bounds, 2D sweep-line support area, center-of-mass support, vertical load transfer, rigid 90° pallet rotation, second-tier stacking, cargo compatibility, rear-door LIFO, and per-stop 2-beam 5-axle static equilibrium. Uses explicit checks that remain active under `python -O`.
- [`auditors/br_loader_and_auditor.py`](./auditors/br_loader_and_auditor.py) — checks bounds, `(r1, r2, r3)` orientations, inventory limits, pairwise 3D non-overlap, and 100% bottom-face support on OR-Library `thpack1..15`. Run with standard `python` (without `-O` or `-OO`) because bounds, orientation, and inventory checks use `assert` statements.

## Packaging & Runtime

- **Binaries:** self-contained C++20 shared libraries (`.so` for Linux x86-64, GLIBC ≤ 2.36, static `libstdc++`/`libgcc`; `.dll` for Windows x64), no OpenMP, no GPL/copyleft runtime dependencies.
- **Deployment:** `< 150 MB` Docker image with REST API, `X-Vega-Key` auth, concurrency limiter (`VEGA_MAX_CONCURRENT`), CSV import, and HTML/SVG loading manifests.

## Licensing & Evaluation

Vega 3D is commercially licensed for on-premise deployment and OEM integration in WMS, TMS, and 3PL software. This repository provides the public OpenAPI specification, client examples, standalone validators, and technical documentation.

To run a 24-hour benchmark on 20–50 anonymized CSV orders, request evaluation binaries, or discuss licensing, contact **Oleksii Pometun**:

- Email: [oleksii.pometun@vegaload.eu](mailto:oleksii.pometun@vegaload.eu)
- LinkedIn: [linkedin.com/in/oleksii-pometun](https://www.linkedin.com/in/oleksii-pometun)
- Live demo: [https://vegaload.eu](https://vegaload.eu)
