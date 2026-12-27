"""Replay both saved layouts with the public validator. No solver required."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "auditors"))
from vega_fleet_audit import FleetAuditError, audit_fleet_solution  # noqa: E402


def main():
    case = json.loads((here / "axle_case.json").read_text(encoding="utf-8"))
    for name in ("control", "vega"):
        args = (case["items"], [], case["vehicle"], case[name])
        report = audit_fleet_solution(*args, require_balance=False)
        stages = report["trips"][0]["stages"]
        if len(stages) != 3 or not report["geometry_pass"]:
            raise RuntimeError("Unexpected geometry or stage count")
        for stage in stages:
            status = ", ".join(stage["failures"]) or "PASS"
            print(f"{name:8} stop {stage['removed_stop']}   drive {stage['drive']:,.1f} kg   {status}")
        bad = [s["removed_stop"] for s in stages if s["failures"]]
        if bad != ([1] if name == "control" else []):
            raise RuntimeError(f"Unexpected failure stages for {name}: {bad}")
        try:
            audit_fleet_solution(*args, require_balance=True)
        except FleetAuditError as exc:
            if name != "control" or "after stop 1" not in str(exc) or "drive=" not in str(exc):
                raise
        else:
            if name == "control":
                raise RuntimeError("Control should have failed the drive-axle check")


if __name__ == "__main__":
    main()
