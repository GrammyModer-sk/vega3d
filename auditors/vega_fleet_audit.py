"""Standalone zero-import independent physical auditor for Vega Fleet Planner.

Re-derives every constraint strictly from absolute coordinates (mm), masses (kg),
and bitmasks — active even when Python is invoked with `-O` (optimized mode):
  1. Exact 1-to-1 unit inventory coverage (no missing, extra, or mismatched boxes).
  2. Orientation legality under exact per-axis vertical flags (r1, r2, r3).
  3. Pallet bounds (including optional overhang), deck support, mass <= max_gross_kg,
     height <= max_height_mm, CoG within +/-cog_tol_x / +/-cog_tol_y, exact solver CoG parity.
  4. Cargo segregation bitmasks: no forbidden pair on the same pallet or inside the same vehicle.
  5. Exact 2D rectangle-union sweep-line support (>= min_box_support) + horizontal CoM-in-support
     when min_box_support < 1.0, plus top-down vertical force-DAG capacity & fragility (0 kg) checks.
  6. Second-tier pallet stacking: aligned footprint, matching rotation, roof coverage >= min_deck_support,
     stop_upper <= stop_lower (when enforce_lifo), upper.mass <= lower.mass, combined <= max_stack_gross,
     lower pallet height & upper pallet height <= second_tier_max_h_mm, lower force-DAG with upper mass.
  7. Exact pairwise 3D AABB non-overlap across ALL flattened bodies (pallet decks, rotated/unrotated
     palletized boxes via true 90-deg rigid quarter-turn, and loose cargo boxes) inside [0,L]x[0,W]x[0,H].
  8. Strict vertical & rear-door (+X) LIFO across all bodies when enforce_lifo is enabled.
  9. Multi-stage static balance/axle physics after EVERY unloading stop (removed_stop = 0, s1, ...):
       * model 0 (AXLE_NONE):        ISO sea container payload, GVW, longitudinal & lateral CoG
       * model 1 (AXLE_RIGID_2AXLE): 1-beam front & rear-drive axle limits + min traction share
       * model 2 (AXLE_ARTIC_5AXLE): 2-beam kingpin/tridem + steer/drive limits + min traction share
     Plus exact statics parity with solver JSON `axes` at removed_stop == 0.
"""

from __future__ import annotations

import itertools
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

AXLE_NONE = 0
AXLE_RIGID_2AXLE = 1
AXLE_ARTIC_5AXLE = 2
TOL = 1e-5


class FleetAuditError(AssertionError):
    """Raised when independent verification detects any geometric or physical violation."""


def _check(cond: bool, msg: str) -> None:
    if not cond:
        raise FleetAuditError(msg)


def _compat(ga: int, fa: int, gb: int, fb: int) -> bool:
    return ((ga & fb) == 0) and ((gb & fa) == 0)


def _legal_orientations(l: int, r1: int, w: int, r2: int, h: int, r3: int) -> set:
    out = set()
    if r1:
        out.add((w, h, l))
        out.add((h, w, l))
    if r2:
        out.add((l, h, w))
        out.add((h, l, w))
    if r3:
        out.add((l, w, h))
        out.add((w, l, h))
    return out


def rect_union_area(rects: Sequence[Tuple[int, int, int, int]]) -> int:
    """Exact sweep-line 2D area of union of integer rectangles (x1, y1, x2, y2)."""
    if not rects:
        return 0
    xs = sorted({x for x1, _, x2, _ in rects for x in (x1, x2)})
    area = 0
    for a, b in zip(xs, xs[1:]):
        if a >= b:
            continue
        intervals = sorted((y1, y2) for x1, y1, x2, y2 in rects if x1 <= a and x2 >= b)
        end: Optional[int] = None
        h = 0
        for lo, hi in intervals:
            if end is None or lo > end:
                h += hi - lo
                end = hi
            elif hi > end:
                h += hi - end
                end = hi
        area += (b - a) * h
    return area


def _overlap_1d(a: int, da: int, b: int, db: int) -> int:
    return max(0, min(a + da, b + db) - max(a, b))


def audit_box_stack(
    boxes: Sequence[Tuple[int, int, int, int, int, int, int, int]],
    item_map: Mapping[int, Mapping[str, Any]],
    *,
    min_box_support: float = 1.0,
    deck_rect: Optional[Tuple[int, int, int, int]] = None,
    roof_mass_kg: float = 0.0,
    roof_ref_area: int = 0,
    min_deck_support: float = 1.0,
    enforce_vertical_lifo: bool = False,
    context: str = "stack",
) -> None:
    """Verify exact sweep-line support & top-down area-share force cascade.

    Each box tuple: (unit_id, type_id, x, y, z, dx, dy, dz).
    """
    n = len(boxes)
    if n == 0:
        _check(roof_mass_kg <= 0.0, f"{context}: empty stack cannot support second tier")
        return

    strict_full = min_box_support >= 1.0 - 1e-9
    loads = [0.0] * n

    if roof_mass_kg > 0.0:
        roof_z = max(b[4] + b[7] for b in boxes)
        faces = [(b[2], b[3], b[2] + b[5], b[3] + b[6]) for b in boxes if b[4] + b[7] == roof_z]
        u_area = rect_union_area(faces)
        _check(
            roof_ref_area > 0 and u_area + 1e-6 >= min_deck_support * roof_ref_area,
            f"{context}: second-tier roof coverage {u_area}/{roof_ref_area} < {min_deck_support:.3f}",
        )
        for i, b in enumerate(boxes):
            if b[4] + b[7] == roof_z:
                loads[i] += roof_mass_kg * (b[5] * b[6]) / float(u_area)

    order = sorted(range(n), key=lambda i: boxes[i][4], reverse=True)
    for i in order:
        uid, tid, x, y, z, dx, dy, dz = boxes[i]
        spec = item_map[tid]
        cap = float(spec["max_top_load_kg"])
        _check(
            loads[i] <= cap + TOL,
            f"{context}: box unit {uid} (type {tid}) carries {loads[i]:.3f} kg > max_top_load {cap:.3f} kg",
        )
        base_area = dx * dy
        if z == 0:
            if deck_rect is not None:
                dx0, dy0, dx1, dy1 = deck_rect
                cov = _overlap_1d(x, dx, dx0, dx1 - dx0) * _overlap_1d(y, dy, dy0, dy1 - dy0)
                if strict_full:
                    _check(cov == base_area, f"{context}: floor box unit {uid} deck overhang ({cov}/{base_area})")
                else:
                    _check(
                        cov + 1e-6 >= min_box_support * base_area,
                        f"{context}: floor box unit {uid} deck support {cov / base_area:.3f} < {min_box_support:.3f}",
                    )
            continue

        supporters: List[Tuple[int, int]] = []
        rects: List[Tuple[int, int, int, int]] = []
        for j, b in enumerate(boxes):
            if b[4] + b[7] != z:
                continue
            ox = _overlap_1d(x, dx, b[2], b[5])
            oy = _overlap_1d(y, dy, b[3], b[6])
            if ox > 0 and oy > 0:
                if enforce_vertical_lifo:
                    _check(
                        int(spec["stop_id"]) <= int(item_map[b[1]]["stop_id"]),
                        f"{context}: vertical LIFO box {uid} (stop {spec['stop_id']}) rests on stop {item_map[b[1]]['stop_id']}",
                    )
                supporters.append((j, ox * oy))
                rects.append((max(x, b[2]), max(y, b[3]), min(x + dx, b[2] + b[5]), min(y + dy, b[3] + b[6])))

        u_area = rect_union_area(rects)
        sum_area = sum(a for _, a in supporters)
        _check(sum_area == u_area, f"{context}: overlapping supporters under box unit {uid}")
        if strict_full:
            _check(u_area == base_area, f"{context}: box unit {uid} missing 100% support ({u_area}/{base_area})")
        else:
            _check(
                u_area > 0 and u_area + 1e-6 >= min_box_support * base_area,
                f"{context}: box unit {uid} support {u_area / base_area:.3f} < {min_box_support:.3f}",
            )
            smin_x = min(r[0] for r in rects)
            smax_x = max(r[2] for r in rects)
            smin_y = min(r[1] for r in rects)
            smax_y = max(r[3] for r in rects)
            cx = x + dx * 0.5
            cy = y + dy * 0.5
            _check(
                smin_x - 1e-6 <= cx <= smax_x + 1e-6 and smin_y - 1e-6 <= cy <= smax_y + 1e-6,
                f"{context}: box unit {uid} CoM ({cx:.1f},{cy:.1f}) outside support bbox",
            )
        wt = float(spec["weight_kg"])
        for j, area in supporters:
            loads[j] += (wt + loads[i]) * (area / float(u_area))


def _compute_stage_axles(
    vehicle: Mapping[str, Any],
    payload: float,
    sum_mx: float,
    sum_my: float,
) -> Dict[str, Any]:
    L = float(vehicle["inner_length_mm"])
    W = float(vehicle["inner_width_mm"])
    model = int(vehicle["axle_model"])
    cog_x = sum_mx / payload if payload > 0.0 else L * 0.5
    cog_y = sum_my / payload if payload > 0.0 else W * 0.5
    lat = cog_y - W * 0.5

    front = drive = rear = kingpin = 0.0
    body_tare = float(vehicle.get("body_tare", 0.0))
    body_tare_x = float(vehicle.get("body_tare_x", L * 0.5))
    front_tare = float(vehicle.get("front_tare", 0.0))
    drive_tare = float(vehicle.get("drive_tare", 0.0))

    if model == AXLE_ARTIC_5AXLE:
        kp_x = float(vehicle["front_axle_x"])
        tr_x = float(vehicle["rear_axle_x"])
        wb = float(vehicle["wheelbase"])
        fw_x = float(vehicle["fifthwheel_x"])
        trailer_total = body_tare + payload
        moment = body_tare * (body_tare_x - kp_x) + (sum_mx - payload * kp_x)
        rear = moment / (tr_x - kp_x)
        kingpin = trailer_total - rear
        drive = drive_tare + kingpin * fw_x / wb
        front = front_tare + kingpin * (1.0 - fw_x / wb)
        gross = trailer_total + front_tare + drive_tare
    elif model == AXLE_RIGID_2AXLE:
        fa_x = float(vehicle["front_axle_x"])
        ra_x = float(vehicle["rear_axle_x"])
        moment = body_tare * (body_tare_x - fa_x) + (sum_mx - payload * fa_x)
        rear = drive_tare + moment / (ra_x - fa_x)
        drive = rear
        gross = front_tare + drive_tare + body_tare + payload
        front = gross - rear
    else:
        gross = body_tare + payload

    failures: List[str] = []
    pl_lim = float(vehicle["payload_limit"])
    gvw_lim = float(vehicle.get("gvw_limit", 0.0))
    lat_lim = float(vehicle["max_lateral_mm"])
    min_drv = float(vehicle.get("min_drive_fraction", 0.0))

    if payload > pl_lim + TOL:
        failures.append(f"payload={payload:.1f}>{pl_lim:.1f}")
    if gvw_lim > 0.0 and gross > gvw_lim + TOL:
        failures.append(f"gross={gross:.1f}>{gvw_lim:.1f}")
    if abs(lat) > lat_lim + TOL:
        failures.append(f"lateral={lat:.1f}mm (limit +/-{lat_lim:.1f})")

    if model == AXLE_ARTIC_5AXLE:
        for nm, val, lim in (
            ("steer", front, float(vehicle["front_limit"])),
            ("drive", drive, float(vehicle["drive_limit"])),
            ("tridem", rear, float(vehicle["rear_limit"])),
        ):
            if val < -TOL or val > lim + TOL:
                failures.append(f"{nm}={val:.1f} (limit {lim:.1f})")
        if kingpin < -TOL:
            failures.append(f"kingpin={kingpin:.1f}<0")
        if drive + TOL < min_drv * gross:
            failures.append(f"traction={drive:.1f}<{min_drv * gross:.1f}")
        axle_vec = [front, drive, rear / 3.0, rear / 3.0, rear / 3.0]
    elif model == AXLE_RIGID_2AXLE:
        fl = float(vehicle["front_limit"])
        rl = float(vehicle["rear_limit"])
        dl = float(vehicle.get("drive_limit", 0.0))
        eff_r = min(rl, dl) if dl > 0.0 else rl
        if front < -TOL or front > fl + TOL:
            failures.append(f"front={front:.1f} (limit {fl:.1f})")
        if rear < -TOL or rear > eff_r + TOL:
            failures.append(f"rear={rear:.1f} (limit {eff_r:.1f})")
        if rear + TOL < min_drv * gross:
            failures.append(f"traction={rear:.1f}<{min_drv * gross:.1f}")
        axle_vec = [front, rear]
    else:
        long_lim = float(vehicle.get("max_longitudinal_mm", 0.0))
        if payload > 0.0 and long_lim > 0.0 and abs(cog_x - L * 0.5) > long_lim + TOL:
            failures.append(f"longitudinal_cog={cog_x - L * 0.5:.1f}mm (limit +/-{long_lim:.1f})")
        axle_vec = []

    return {
        "model": model,
        "payload": payload,
        "gross": gross,
        "front": front,
        "drive": drive,
        "rear": rear,
        "kingpin": kingpin,
        "cog_x": cog_x,
        "cog_y": cog_y,
        "lateral_offset": lat,
        "axle_loads_kg": axle_vec,
        "failures": failures,
    }


def audit_fleet_solution(
    items: Sequence[Mapping[str, Any]],
    pallets_specs: Sequence[Mapping[str, Any]],
    vehicle_spec: Mapping[str, Any],
    solution: Mapping[str, Any],
    *,
    min_box_support: float = 1.0,
    min_deck_support: float = 1.0,
    auto_loose_oversized: bool = True,
    require_balance: bool = True,
    check_flattened_body_overlap: bool = True,
) -> Dict[str, Any]:
    """Full zero-trust independent audit of a `vega_fleet_solve()` JSON solution."""
    item_map = {int(it["id"]): it for it in items}
    pspec_map = {int(ps["id"]): ps for ps in pallets_specs}
    orients_map = {
        int(it["id"]): _legal_orientations(
            int(it["length_mm"]), int(it["r1"]),
            int(it["width_mm"]), int(it["r2"]),
            int(it["height_mm"]), int(it["r3"]),
        )
        for it in items
    }

    expected_units: Dict[int, int] = {}
    uid_cur = 1
    for it in items:
        tid = int(it["id"])
        for _ in range(int(it["qty"])):
            expected_units[uid_cur] = tid
            uid_cur += 1

    L = int(vehicle_spec["inner_length_mm"])
    W = int(vehicle_spec["inner_width_mm"])
    H = int(vehicle_spec["inner_height_mm"])
    enforce_lifo = bool(vehicle_spec.get("enforce_lifo", True))
    allow_tier2 = bool(vehicle_spec.get("allow_second_tier", True))
    allow_loose_stack = bool(vehicle_spec.get("allow_loose_stacking", True))
    max_floor = int(vehicle_spec.get("max_floor_pallets", 0))

    raw_pallets = solution["pallets"]
    pallets_by_id = {int(p["id"]): p for p in raw_pallets}
    _check(len(pallets_by_id) == len(raw_pallets), "Duplicate pallet id")

    seen_units = set()
    computed_pallets: Dict[int, Dict[str, Any]] = {}
    total_cargo_vol_mm3 = 0

    for pid, p in pallets_by_id.items():
        sid = int(p["spec_id"])
        _check(sid in pspec_map, f"Pallet {pid}: unknown spec_id {sid}")
        ps = pspec_map[sid]
        a, b = int(ps["length_mm"]), int(ps["width_mm"])
        deck_h = int(ps["deck_height_mm"])
        max_h = int(ps["max_height_mm"])
        ox = int(ps.get("overhang_x_mm", 0))
        oy = int(ps.get("overhang_y_mm", 0))
        env_a, env_b = a + 2 * ox, b + 2 * oy
        tare = float(ps["tare_kg"])
        max_gross = float(ps["max_gross_kg"])
        cog_tx = float(ps["cog_tol_x_mm"])
        cog_ty = float(ps["cog_tol_y_mm"])
        max_lh = max_h - deck_h

        mass = tare
        mx = tare * (env_a * 0.5)
        my = tare * (env_b * 0.5)
        mz = tare * (deck_h * 0.5)
        height = deck_h
        p_gb = 0
        p_fp = 0
        p_fv = 0
        pboxes: List[Tuple[int, int, int, int, int, int, int, int]] = []

        for raw_b in p["boxes"]:
            _check(len(raw_b) == 8, f"Pallet {pid}: malformed box tuple")
            uid, tid, x, y, z, dx, dy, dz = (int(v) for v in raw_b)
            _check(uid not in seen_units and expected_units.get(uid) == tid, f"Pallet {pid}: inventory mismatch unit {uid}")
            seen_units.add(uid)
            sp = item_map[tid]
            pmode = int(sp.get("pallet_mode", -1))
            _check(pmode != -2, f"Box unit {uid} (type {tid}) forced LOOSE but placed on pallet {pid}")
            if pmode >= 0:
                _check(pmode == sid, f"Box unit {uid} forced pallet spec {pmode} but placed on spec {sid}")
            _check(int(sp["stop_id"]) == int(p["stop"]), f"Pallet {pid}: mixed stops")
            _check((dx, dy, dz) in orients_map[tid], f"Pallet {pid}: illegal orientation {(dx, dy, dz)} for unit {uid}")
            _check(min(x, y, z) >= 0 and min(dx, dy, dz) > 0, f"Pallet {pid}: negative coords/dims for unit {uid}")
            _check(
                x + dx <= env_a and y + dy <= env_b and z + dz <= max_lh,
                f"Pallet {pid}: box unit {uid} out of bounds {(x, y, z, dx, dy, dz)} vs {(env_a, env_b, max_lh)}",
            )
            bg = int(sp.get("group_bits", 0))
            bfp = int(sp.get("forbid_pallet_bits", 0))
            bfv = int(sp.get("forbid_vehicle_bits", 0))
            _check(_compat(p_gb, p_fp, bg, bfp), f"Pallet {pid}: incompatible cargo segregation violation on unit {uid}")
            p_gb |= bg
            p_fp |= bfp
            p_fv |= bfv

            wt = float(sp["weight_kg"])
            mass += wt
            mx += wt * (x + dx * 0.5)
            my += wt * (y + dy * 0.5)
            mz += wt * (deck_h + z + dz * 0.5)
            height = max(height, deck_h + z + dz)
            total_cargo_vol_mm3 += dx * dy * dz
            pboxes.append((uid, tid, x, y, z, dx, dy, dz))

        for ba, bb in itertools.combinations(pboxes, 2):
            if (_overlap_1d(ba[2], ba[5], bb[2], bb[5]) > 0 and
                    _overlap_1d(ba[3], ba[6], bb[3], bb[6]) > 0 and
                    _overlap_1d(ba[4], ba[7], bb[4], bb[7]) > 0):
                raise FleetAuditError(f"Pallet {pid}: box overlap ({ba[0]}, {bb[0]})")

        deck_rect = (ox, oy, ox + a, oy + b) if (ox > 0 or oy > 0) else None
        audit_box_stack(
            pboxes,
            item_map,
            min_box_support=min_box_support,
            deck_rect=deck_rect,
            context=f"Pallet {pid}",
        )
        cog = (mx / mass, my / mass, mz / mass) if mass > 0.0 else (env_a * 0.5, env_b * 0.5, deck_h * 0.5)
        _check(mass <= max_gross + TOL, f"Pallet {pid}: mass {mass:.2f} > max_gross {max_gross:.2f}")
        _check(height <= max_h, f"Pallet {pid}: height {height} > max_height {max_h}")
        _check(
            abs(cog[0] - env_a * 0.5) <= cog_tx + TOL and abs(cog[1] - env_b * 0.5) <= cog_ty + TOL,
            f"Pallet {pid}: CoG ({cog[0]:.1f},{cog[1]:.1f}) exceeds tol ({cog_tx},{cog_ty})",
        )
        _check(abs(float(p["mass"]) - mass) < TOL and int(p["height"]) == height, f"Pallet {pid}: mass/height mismatch")
        _check(all(abs(float(c1) - c2) < TOL for c1, c2 in zip(p["cog"], cog)), f"Pallet {pid}: CoG mismatch")

        t2_lim = int(ps.get("second_tier_max_h_mm", 0)) or (H // 2)
        max_sg = float(ps.get("max_stack_gross_kg", 0.0)) or max_gross
        computed_pallets[pid] = {
            "spec_id": sid,
            "stop": int(p["stop"]),
            "a": a, "b": b, "env_a": env_a, "env_b": env_b,
            "deck_h": deck_h, "ox": ox, "oy": oy, "tare": tare,
            "mass": mass, "height": height, "cog": cog,
            "allow_rotate": bool(ps.get("allow_rotate", True)),
            "stackable": bool(ps.get("stackable", True)),
            "tier2_max_h": t2_lim,
            "max_stack_gross": max_sg,
            "group_bits": p_gb,
            "forbid_vehicle": p_fv,
            "boxes": pboxes,
        }

    assigned_pallets = set()
    vehicle_audits: List[Dict[str, Any]] = []
    loose_count_total = 0

    for vi, veh in enumerate(solution["vehicles"]):
        raw_pl = veh.get("pallets", [])
        raw_ls = veh.get("loose", [])
        v_gb = 0
        v_fv = 0
        # High-level bodies (whole pallets + loose boxes) for fast LIFO & pallet overlap check.
        macro_bodies: List[Tuple[int, int, int, int, int, int, int, str]] = []
        # Flattened individual bodies (decks + rotated/unrotated boxes + loose) for zero-trust overlap.
        flat_bodies: List[Tuple[int, int, int, int, int, int, str]] = []
        floor_pallets = 0
        parsed_loads: List[Tuple[int, int, int, int, int]] = []

        for entry in raw_pl:
            _check(len(entry) in (4, 5), f"Vehicle {vi}: malformed pallet load")
            pid, px, py, pz = (int(v) for v in entry[:4])
            rot = int(entry[4]) if len(entry) == 5 else 0
            _check(rot in (0, 1), f"Vehicle {vi}: invalid rotation {rot}")
            _check(pid in computed_pallets and pid not in assigned_pallets, f"Vehicle {vi}: missing/dup pallet {pid}")
            assigned_pallets.add(pid)
            cp = computed_pallets[pid]
            if rot:
                _check(cp["allow_rotate"], f"Vehicle {vi}: pallet {pid} rotated when allow_rotate=False")
            _check(_compat(v_gb, v_fv, cp["group_bits"], cp["forbid_vehicle"]),
                   f"Vehicle {vi}: incompatible cargo segregation violation on pallet {pid}")
            v_gb |= cp["group_bits"]
            v_fv |= cp["forbid_vehicle"]

            fx = cp["env_b"] if rot else cp["env_a"]
            fy = cp["env_a"] if rot else cp["env_b"]
            _check(
                px >= 0 and py >= 0 and pz >= 0 and px + fx <= L and py + fy <= W and pz + cp["height"] <= H,
                f"Vehicle {vi}: pallet {pid} out of bounds {(px, py, pz, fx, fy, cp['height'])}",
            )
            if pz == 0:
                floor_pallets += 1
            parsed_loads.append((pid, px, py, pz, rot))
            macro_bodies.append((px, py, pz, px + fx, py + fy, pz + cp["height"], cp["stop"], f"P{pid}"))

            if check_flattened_body_overlap:
                if cp["deck_h"] > 0:
                    if rot:
                        dkx, dky, dkw, dkd = px + cp["oy"], py + (cp["env_a"] - cp["ox"] - cp["a"]), cp["b"], cp["a"]
                    else:
                        dkx, dky, dkw, dkd = px + cp["ox"], py + cp["oy"], cp["a"], cp["b"]
                    flat_bodies.append((dkx, dky, pz, dkx + dkw, dky + dkd, pz + cp["deck_h"], f"Deck{pid}"))
                for uid, _tid, lx, ly, lz, dx, dy, dz in cp["boxes"]:
                    if rot:
                        tx = px + ly
                        ty = py + (cp["env_a"] - lx - dx)
                        tdx, tdy = dy, dx
                    else:
                        tx, ty, tdx, tdy = px + lx, py + ly, dx, dy
                    tz = pz + cp["deck_h"] + lz
                    _check(
                        0 <= tx and tx + tdx <= L and 0 <= ty and ty + tdy <= W and 0 <= tz and tz + dz <= H,
                        f"Vehicle {vi}: flattened box unit {uid} out of vehicle bounds",
                    )
                    flat_bodies.append((tx, ty, tz, tx + tdx, ty + tdy, tz + dz, f"B{uid}"))

        if max_floor > 0:
            _check(floor_pallets <= max_floor, f"Vehicle {vi}: floor pallets {floor_pallets} > {max_floor}")

        # Verify second-tier pallet stacking.
        for pid, px, py, pz, rot in parsed_loads:
            if pz == 0:
                continue
            _check(allow_tier2, f"Vehicle {vi}: second-tier pallet {pid} when allow_second_tier=False")
            cp = computed_pallets[pid]
            _check(cp["stackable"], f"Vehicle {vi}: non-stackable pallet {pid} placed on tier 2")
            lowers = [
                q for q in parsed_loads
                if q[1] == px and q[2] == py and q[3] == 0 and computed_pallets[q[0]]["height"] == pz
            ]
            _check(len(lowers) == 1, f"Vehicle {vi}: second-tier pallet {pid} lacks unique aligned base")
            lpid, _, _, _, lrot = lowers[0]
            lcp = computed_pallets[lpid]
            _check(lcp["stackable"], f"Vehicle {vi}: base pallet {lpid} is not stackable")
            _check(lrot == rot, f"Vehicle {vi}: tier rotation mismatch ({lpid}, {pid})")
            _check((lcp["env_a"], lcp["env_b"], lcp["a"], lcp["b"]) == (cp["env_a"], cp["env_b"], cp["a"], cp["b"]),
                   f"Vehicle {vi}: tier footprint mismatch ({lpid}, {pid})")
            if enforce_lifo:
                _check(lcp["stop"] >= cp["stop"], f"Vehicle {vi}: vertical LIFO violation ({pid} on {lpid})")
            _check(lcp["height"] <= lcp["tier2_max_h"] and cp["height"] <= cp["tier2_max_h"],
                   f"Vehicle {vi}: tier height exceeds second_tier_max_h_mm")
            max_comb = min(lcp["max_stack_gross"], cp["max_stack_gross"])
            _check(lcp["mass"] + cp["mass"] <= max_comb + TOL,
                   f"Vehicle {vi}: stacked mass {lcp['mass'] + cp['mass']:.1f} > {max_comb:.1f}")
            _check(cp["mass"] <= lcp["mass"] + TOL, f"Vehicle {vi}: upper pallet {pid} heavier than base {lpid}")
            deck_rect = (lcp["ox"], lcp["oy"], lcp["ox"] + lcp["a"], lcp["oy"] + lcp["b"]) if (lcp["ox"] or lcp["oy"]) else None
            audit_box_stack(
                lcp["boxes"],
                item_map,
                min_box_support=min_box_support,
                deck_rect=deck_rect,
                roof_mass_kg=cp["mass"],
                roof_ref_area=lcp["a"] * lcp["b"],
                min_deck_support=min_deck_support,
                context=f"Vehicle {vi} Tier2 Base P{lpid}",
            )

        # Verify loose cargo boxes.
        loose_stack: List[Tuple[int, int, int, int, int, int, int, int]] = []
        for entry in raw_ls:
            _check(len(entry) == 9, f"Vehicle {vi}: malformed loose box tuple")
            uid, tid, stp, x, y, z, dx, dy, dz = (int(v) for v in entry)
            _check(uid not in seen_units and expected_units.get(uid) == tid, f"Vehicle {vi}: loose inventory mismatch unit {uid}")
            seen_units.add(uid)
            sp = item_map[tid]
            pmode = int(sp.get("pallet_mode", -1))
            if pmode != -2 and pallets_specs:
                _check(auto_loose_oversized, f"Vehicle {vi}: unit {uid} placed loose while auto_loose_oversized=False")
            _check(int(sp["stop_id"]) == stp, f"Vehicle {vi}: loose unit {uid} stop mismatch")
            _check((dx, dy, dz) in orients_map[tid], f"Vehicle {vi}: loose unit {uid} illegal orientation {(dx, dy, dz)}")
            _check(min(x, y, z) >= 0 and min(dx, dy, dz) > 0, f"Vehicle {vi}: loose unit {uid} negative coords/dims")
            _check(x + dx <= L and y + dy <= W and z + dz <= H, f"Vehicle {vi}: loose unit {uid} out of bounds")
            if z > 0:
                _check(allow_loose_stack, f"Vehicle {vi}: loose unit {uid} stacked at z={z} when allow_loose_stacking=False")
            bg = int(sp.get("group_bits", 0))
            bfv = int(sp.get("forbid_vehicle_bits", 0))
            _check(_compat(v_gb, v_fv, bg, bfv), f"Vehicle {vi}: incompatible vehicle segregation on loose unit {uid}")
            v_gb |= bg
            v_fv |= bfv

            total_cargo_vol_mm3 += dx * dy * dz
            loose_count_total += 1
            loose_stack.append((uid, tid, x, y, z, dx, dy, dz))
            macro_bodies.append((x, y, z, x + dx, y + dy, z + dz, stp, f"L{uid}"))
            if check_flattened_body_overlap:
                flat_bodies.append((x, y, z, x + dx, y + dy, z + dz, f"L{uid}"))

        if loose_stack:
            audit_box_stack(
                loose_stack,
                item_map,
                min_box_support=min_box_support,
                enforce_vertical_lifo=enforce_lifo,
                context=f"Vehicle {vi} Loose",
            )

        # Pairwise macro non-overlap + rear-door & vertical LIFO.
        for a, b in itertools.combinations(macro_bodies, 2):
            ox = min(a[3], b[3]) - max(a[0], b[0])
            oy = min(a[4], b[4]) - max(a[1], b[1])
            oz = min(a[5], b[5]) - max(a[2], b[2])
            _check(not (ox > 0 and oy > 0 and oz > 0), f"Vehicle {vi}: overlap between {a[7]} and {b[7]}")
            if enforce_lifo and oy > 0 and oz > 0:
                if a[3] <= b[0]:
                    _check(b[6] <= a[6], f"Vehicle {vi}: rear-door LIFO {b[7]}(stop {b[6]}) blocks {a[7]}(stop {a[6]})")
                elif b[3] <= a[0]:
                    _check(a[6] <= b[6], f"Vehicle {vi}: rear-door LIFO {a[7]}(stop {a[6]}) blocks {b[7]}(stop {b[6]})")
            if enforce_lifo and ox > 0 and oy > 0:
                if a[5] == b[2]:
                    _check(b[6] <= a[6], f"Vehicle {vi}: vertical LIFO {b[7]} on {a[7]}")
                elif b[5] == a[2]:
                    _check(a[6] <= b[6], f"Vehicle {vi}: vertical LIFO {a[7]} on {b[7]}")

        # Zero-trust pairwise non-overlap of flattened absolute bodies (sweep-line on X for speed).
        if check_flattened_body_overlap and len(flat_bodies) > 1:
            sorted_fb = sorted(flat_bodies, key=lambda r: r[0])
            for i in range(len(sorted_fb)):
                ax0, ay0, az0, ax1, ay1, az1, albl = sorted_fb[i]
                for j in range(i + 1, len(sorted_fb)):
                    bx0, by0, bz0, bx1, by1, bz1, blbl = sorted_fb[j]
                    if bx0 >= ax1:
                        break
                    if ay0 < by1 and by0 < ay1 and az0 < bz1 and bz0 < az1:
                        raise FleetAuditError(f"Vehicle {vi}: flattened 3D overlap between {albl} and {blbl}")

        # Multi-stage axle/CoG audit across EVERY unloading stop (re-derived from flattened box masses!).
        stops_here = sorted({b[6] for b in macro_bodies})
        stages: List[Dict[str, Any]] = []
        for rem in [0] + stops_here:
            payload = 0.0
            sum_mx = 0.0
            sum_my = 0.0
            for pid, px, py, _pz, rot in parsed_loads:
                cp = computed_pallets[pid]
                if cp["stop"] <= rem:
                    continue
                # Re-derive directly from deck + individual rotated box positions!
                if cp["tare"] > 0.0:
                    fx = cp["env_b"] if rot else cp["env_a"]
                    fy = cp["env_a"] if rot else cp["env_b"]
                    payload += cp["tare"]
                    sum_mx += cp["tare"] * (px + fx * 0.5)
                    sum_my += cp["tare"] * (py + fy * 0.5)
                for _uid, tid, lx, ly, _lz, dx, dy, _dz in cp["boxes"]:
                    wt = float(item_map[tid]["weight_kg"])
                    if rot:
                        cx = px + ly + dy * 0.5
                        cy = py + (cp["env_a"] - lx - dx) + dx * 0.5
                    else:
                        cx = px + lx + dx * 0.5
                        cy = py + ly + dy * 0.5
                    payload += wt
                    sum_mx += wt * cx
                    sum_my += wt * cy
            for _uid, tid, x, y, _z, dx, dy, _dz in loose_stack:
                sp = item_map[tid]
                if int(sp["stop_id"]) <= rem:
                    continue
                wt = float(sp["weight_kg"])
                payload += wt
                sum_mx += wt * (x + dx * 0.5)
                sum_my += wt * (y + dy * 0.5)

            st = _compute_stage_axles(vehicle_spec, payload, sum_mx, sum_my)
            st["removed_stop"] = rem
            stages.append(st)
            if rem == 0:
                ax = veh["axes"]
                for key in ("payload", "gross", "front", "drive", "rear", "kingpin", "cog_x", "cog_y"):
                    _check(
                        abs(float(ax[key]) - st[key]) < 1e-4,
                        f"Vehicle {vi}: statics parity mismatch on {key} ({ax[key]} vs {st[key]})",
                    )
            if require_balance:
                _check(not st["failures"], f"Vehicle {vi}: balance/axle fail after stop {rem}: {st['failures']}")

        vehicle_audits.append({
            "stages": stages,
            "penalty": any(bool(s["failures"]) for s in stages),
            "drive_overload": any(
                (s["model"] == AXLE_ARTIC_5AXLE and s["drive"] > float(vehicle_spec["drive_limit"]) + TOL)
                or (s["model"] == AXLE_RIGID_2AXLE and s["rear"] > float(vehicle_spec["rear_limit"]) + TOL)
                for s in stages
            ),
        })

    _check(seen_units == set(expected_units), f"Missing units: {len(expected_units) - len(seen_units)}")
    _check(assigned_pallets == set(computed_pallets), f"Unassigned pallets: {len(computed_pallets) - len(assigned_pallets)}")

    veh_vol = L * W * H
    fill_pct = 100.0 * total_cargo_vol_mm3 / (len(vehicle_audits) * veh_vol) if vehicle_audits else 0.0
    return {
        "pallets": len(computed_pallets),
        "loose_boxes": loose_count_total,
        "vehicles": len(vehicle_audits),
        "fill_pct": fill_pct,
        "drive_overload_trips": sum(1 for t in vehicle_audits if t["drive_overload"]),
        "penalty_trips": sum(1 for t in vehicle_audits if t["penalty"]),
        "geometry_pass": True,
        "audit_pass": not any(t["penalty"] for t in vehicle_audits),
        "trips": vehicle_audits,
    }
