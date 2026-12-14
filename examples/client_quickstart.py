"""Zero-dependency Python quickstart calling the live Vega 3D C++20 API (https://vegaload.eu).

Demonstrates:
  1. GET /health
  2. POST /api/fleet (33 heavy crates in loose NONE mode on EU_TRAILER_DE_40T with 5-axle EU audit)
  3. POST /api/offline-clp (20ft ISO container under strict 100% bottom support)

Requires only Python 3.10+ standard library (no pip install).
"""

from __future__ import annotations

import json
import urllib.request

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


def main() -> None:
    with urllib.request.urlopen(f"{BASE_URL}/health", timeout=15) as resp:
        health = json.loads(resp.read().decode("utf-8"))
    print(f"[1] /health -> ok={health['ok']} version={health['version']} solvers={health['solvers']}")

    # 33 crates (1200x800x1800 mm, 600 kg each = 19,800 kg) in loose NONE mode on 40t EU semi-trailer
    fleet_req = {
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
                "rot_mask": [0, 0, 1],
            }
        ],
    }
    fleet_res = _post_json("/api/fleet", fleet_req)
    print(
        f"[2] /api/fleet (33x600kg NONE) -> vehicles={fleet_res.get('bins_used')} "
        f"fill={fleet_res.get('fill_pct')}% solve_ms={fleet_res.get('solve_ms')} "
        f"audit_passed={fleet_res.get('audit_passed')}"
    )

    # 20ft ISO container Offline 3D-CLP (100% bottom support)
    clp_req = {
        "container": {"L": 587, "W": 233, "H": 220},
        "time_limit_sec": 0.30,
        "items": [
            {"name": "SKU-A", "l": 108, "w": 76, "h": 30, "qty": 40, "rot_mask": [1, 1, 1]},
            {"name": "SKU-B", "l": 110, "w": 43, "h": 25, "qty": 50, "rot_mask": [1, 1, 1]},
            {"name": "SKU-C", "l": 92, "w": 81, "h": 55, "qty": 30, "rot_mask": [1, 1, 1]},
            {"name": "SKU-D", "l": 81, "w": 33, "h": 28, "qty": 80, "rot_mask": [1, 1, 1]},
        ],
    }
    clp_res = _post_json("/api/offline-clp", clp_req)
    print(
        f"[3] /api/offline-clp (20ft ISO) -> packed={clp_res.get('boxes_count')} "
        f"fill={clp_res.get('fill_pct')}% solve_ms={clp_res.get('solve_ms')} "
        f"audit_passed={clp_res.get('audit_passed')}"
    )


if __name__ == "__main__":
    main()
