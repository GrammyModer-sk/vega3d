"""Minimal Python client example for the Vega 3D HTTP API (https://vegaload.eu).

Calls:
  1. GET /health
  2. POST /api/fleet/manifest (format=json: 33 crates, 19.8t, EU_TRAILER_DE_40T)
     and validates the raw solution locally with auditors/vega_fleet_audit.py
  3. POST /api/offline-clp (20ft ISO container, 100% bottom support)
     and validates every box placement locally with auditors/br_loader_and_auditor.py
  4. POST /api/fleet/manifest with different cost and emissions priorities

Uses only the Python 3.10+ standard library.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import urllib.request

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "auditors"))

from br_loader_and_auditor import BRBoxType, BRInstance, independent_audit_br  # noqa: E402
from vega_fleet_audit import audit_fleet_solution  # noqa: E402

BASE_URL = "https://vegaload.eu"
API_KEY = "vega-demo-2026"


def _post_json(path: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Vega-Key": API_KEY,
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _verify_clp_locally(clp_req: dict, clp_res: dict) -> dict:
    """Validate integer placements from /api/offline-clp with br_loader_and_auditor.py."""
    c = clp_req["container"]
    btypes = tuple(
        BRBoxType(
            type_id=idx,
            d1=int(it["l"]),
            r1=int(it["r1"]),
            d2=int(it["w"]),
            r2=int(it["r2"]),
            d3=int(it["h"]),
            r3=int(it["r3"]),
            qty=int(it["qty"]),
        )
        for idx, it in enumerate(clp_req["items"], start=1)
    )
    inst = BRInstance(
        br_class="API",
        instance_idx=1,
        seed_id=0,
        L=int(c["L"]),
        W=int(c["W"]),
        H=int(c["H"]),
        box_types=btypes,
    )
    # API returns Three.js Y-up coordinates (x=X, y=Z, z=Y, w=DX, h=DZ, d=DY).
    placements = [
        (
            int(b["x"]),
            int(b["z"]),
            int(b["y"]),
            int(b["w"]),
            int(b["d"]),
            int(b["h"]),
            int(b["type_id"]),
        )
        for b in clp_res["boxes"]
    ]
    return independent_audit_br(inst, placements, full_support=True)


def main() -> None:
    with urllib.request.urlopen(f"{BASE_URL}/health", timeout=15) as resp:
        health = json.loads(resp.read().decode("utf-8"))
    print(f"[1] /health -> ok={health['ok']} version={health['version']} solvers={health['solvers']}")

    # 33 crates (1200x800x1800 mm, 600 kg each = 19,800 kg) in loose NONE mode on 40t EU semi-trailer
    fleet_req = {
        "format": "json",
        "vehicle": "EU_TRAILER_DE_40T",
        "pallets": "NONE",
        "enforce_lifo": True,
        "items": [
            {
                "name": "Heavy-Crate-600kg",
                "l": 1200,
                "w": 800,
                "h": 1800,
                "weight": 600.0,
                "qty": 33,
                "stop_id": 1,
                "upright_only": True,
                "r1": 0,
                "r2": 0,
                "r3": 1,
            }
        ],
    }
    manifest = _post_json("/api/fleet/manifest", fleet_req)
    fleet_check = audit_fleet_solution(
        manifest["items"],
        manifest["pallet_specs"],
        manifest["vehicle_spec"],
        manifest["solution"],
        require_balance=True,
    )
    summary = manifest["summary"]
    axes = manifest["solution"]["vehicles"][0]["axes"]
    print(
        f"[2] /api/fleet/manifest (33x600kg NONE) -> vehicles={summary['vehicles_used']} "
        f"fill={summary['fill_pct']:.2f}% solve_ms={summary['solve_ms']:.1f} "
        f"steer={axes['front']:.0f}kg drive={axes['drive']:.0f}kg tridem={axes['rear']:.0f}kg "
        f"local_audit={'PASS' if fleet_check['audit_pass'] else 'FAIL'}"
    )

    # 20ft ISO container Offline 3D-CLP (100% bottom support)
    clp_req = {
        "container": {"L": 587, "W": 233, "H": 220},
        "time_limit_sec": 0.30,
        "items": [
            {"name": "SKU-A", "l": 108, "w": 76, "h": 30, "qty": 40, "r1": 1, "r2": 1, "r3": 1},
            {"name": "SKU-B", "l": 110, "w": 43, "h": 25, "qty": 50, "r1": 1, "r2": 1, "r3": 1},
            {"name": "SKU-C", "l": 92, "w": 81, "h": 55, "qty": 30, "r1": 1, "r2": 1, "r3": 1},
            {"name": "SKU-D", "l": 81, "w": 33, "h": 28, "qty": 80, "r1": 1, "r2": 1, "r3": 1},
        ],
    }
    clp_res = _post_json("/api/offline-clp", clp_req)
    clp_check = _verify_clp_locally(clp_req, clp_res)
    print(
        f"[3] /api/offline-clp (20ft ISO) -> fill={clp_res.get('fill_pct')}% "
        f"placed={clp_res.get('total_placed')}/{clp_res.get('total_requested')} "
        f"solve_ms={clp_res.get('solve_ms')} "
        f"local_audit=PASS ({100.0 * clp_check['fill_ratio']:.2f}%)"
    )

    # Both vehicles fit this order. The per-trip factors are illustrative.
    van, rigid = "VAN_3_5T", "RIGID_7_5T"
    mix = _post_json("/api/fleet/manifest", {
        "format": "json", "vehicle": "AUTO_FLEET_MIX", "pallets": "NONE",
        "candidate_vehicles": [van, rigid],
        "vehicle_costs": {van: 450, rigid: 780},
        "vehicle_co2_kg": {van: 200, rigid: 90},
        "items": [{"name": "Crate", "l": 1200, "w": 800, "h": 1500,
                   "qty": 2, "weight": 420, "stop_id": 1, "upright_only": True}],
    })
    plans = mix["solution"]["pareto_frontier"]
    for key, code, eur, kg in (("min_eur", van, 450, 200), ("min_co2", rigid, 780, 90)):
        plan = plans[key]
        if not (plan["audit_passed"] and plan["vehicle_codes"] == [code]
                and plan["total_cost_eur"] == eur and plan["co2_kg"] == kg):
            raise RuntimeError(f"Unexpected {key} plan: {plan}")
        print(f"[4] {key} -> {code}, EUR {eur}, {kg} kg CO2")


if __name__ == "__main__":
    main()
