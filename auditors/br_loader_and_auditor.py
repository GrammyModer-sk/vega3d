"""Standalone Parser & Zero-Approximation Independent Auditor for Bischoff & Ratcliff (BR1-BR15).

Parses official OR-Library thpack1..thpack7 (BR1-BR7, 700 instances) and Davies & Bischoff
thpack8..thpack15 (BR8-BR15, 800 instances) = 1,500 canonical 3D-CLP benchmark instances.

Auditor checks (exact integer geometry, zero discretization error):
  1. Bounds: 0 <= x, x+dx <= L; 0 <= y, y+dy <= W; 0 <= z, z+dz <= H.
  2. Orientation legality: (dx, dy, dz) allowed by per-axis vertical flags (r1, r2, r3).
  3. Inventory limit: used count of each box type <= available qty.
  4. Pairwise 3D AABB non-overlap (O(N^2) exact integer check).
  5. Full base support (100% of bottom face supported by floor z=0 or top faces at z'=z)
     via exact sweep-line 2D rectangle union area (zero grid approximation!).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

BR_DIR = Path(__file__).resolve().parent / "br_datasets"


@dataclass(frozen=True)
class BRBoxType:
    type_id: int
    d1: int
    r1: int
    d2: int
    r2: int
    d3: int
    r3: int
    qty: int

    def legal_orientations(self) -> List[Tuple[int, int, int]]:
        orients = set()
        if self.r1:
            orients.add((self.d2, self.d3, self.d1))
            orients.add((self.d3, self.d2, self.d1))
        if self.r2:
            orients.add((self.d1, self.d3, self.d2))
            orients.add((self.d3, self.d1, self.d2))
        if self.r3:
            orients.add((self.d1, self.d2, self.d3))
            orients.add((self.d2, self.d1, self.d3))
        return sorted(orients)


@dataclass(frozen=True)
class BRInstance:
    br_class: str
    instance_idx: int
    seed_id: int
    L: int
    W: int
    H: int
    box_types: Tuple[BRBoxType, ...]

    @property
    def container_volume(self) -> int:
        return self.L * self.W * self.H

    @property
    def total_boxes(self) -> int:
        return sum(bt.qty for bt in self.box_types)

    @property
    def total_box_volume(self) -> int:
        return sum(bt.d1 * bt.d2 * bt.d3 * bt.qty for bt in self.box_types)


def parse_br_file(path: Path, br_class: str) -> List[BRInstance]:
    tokens = path.read_text(encoding="utf-8", errors="ignore").split()
    pos = 0
    n_inst = int(tokens[pos])
    pos += 1
    instances: List[BRInstance] = []
    for _ in range(n_inst):
        inst_id = int(tokens[pos])
        seed_id = int(tokens[pos + 1])
        pos += 2
        L, W, H = int(tokens[pos]), int(tokens[pos + 1]), int(tokens[pos + 2])
        pos += 3
        n_types = int(tokens[pos])
        pos += 1
        btypes: List[BRBoxType] = []
        for _t in range(n_types):
            tid = int(tokens[pos])
            d1, r1 = int(tokens[pos + 1]), int(tokens[pos + 2])
            d2, r2 = int(tokens[pos + 3]), int(tokens[pos + 4])
            d3, r3 = int(tokens[pos + 5]), int(tokens[pos + 6])
            qty = int(tokens[pos + 7])
            pos += 8
            btypes.append(BRBoxType(tid, d1, r1, d2, r2, d3, r3, qty))
        instances.append(BRInstance(br_class, inst_id, seed_id, L, W, H, tuple(btypes)))
    assert pos == len(tokens), f"{path}: trailing tokens ({pos} != {len(tokens)})"
    return instances


def load_br_class(k: int) -> List[BRInstance]:
    return parse_br_file(BR_DIR / f"thpack{k}.txt", f"BR{k}")


def _rect_union_area(rects: Sequence[Tuple[int, int, int, int]]) -> int:
    """Exact 2D area of union of axis-aligned integer rectangles (x1, y1, x2, y2)."""
    if not rects:
        return 0
    xs = sorted({r[0] for r in rects} | {r[2] for r in rects})
    area = 0
    for i in range(len(xs) - 1):
        x_lo, x_hi = xs[i], xs[i + 1]
        if x_lo >= x_hi:
            continue
        intervals = sorted((r[1], r[3]) for r in rects if r[0] <= x_lo and r[2] >= x_hi)
        if not intervals:
            continue
        y_cov = 0
        cur_lo, cur_hi = intervals[0]
        for lo, hi in intervals[1:]:
            if lo <= cur_hi:
                if hi > cur_hi:
                    cur_hi = hi
            else:
                y_cov += cur_hi - cur_lo
                cur_lo, cur_hi = lo, hi
        y_cov += cur_hi - cur_lo
        area += (x_hi - x_lo) * y_cov
    return area


def independent_audit_br(
    inst: BRInstance,
    placements: Sequence[Tuple[int, int, int, int, int, int, int]],
    full_support: bool = True,
) -> Dict[str, float]:
    """Exact independent audit of a 3D-CLP solution.

    Each placement tuple: (x, y, z, dx, dy, dz, type_id) where type_id is 1-based BRBoxType.type_id.
    Raises AssertionError on ANY violation.
    """
    type_map: Dict[int, BRBoxType] = {bt.type_id: bt for bt in inst.box_types}
    orient_map: Dict[int, set] = {bt.type_id: set(bt.legal_orientations()) for bt in inst.box_types}
    used_counts: Dict[int, int] = {bt.type_id: 0 for bt in inst.box_types}

    n = len(placements)
    total_vol = 0

    for idx, (x, y, z, dx, dy, dz, tid) in enumerate(placements):
        assert tid in type_map, f"Box {idx}: unknown type_id {tid}"
        assert dx > 0 and dy > 0 and dz > 0, f"Box {idx}: non-positive dims {(dx, dy, dz)}"
        assert 0 <= x and x + dx <= inst.L, f"Box {idx}: X out of bounds [{x}, {x + dx}] vs {inst.L}"
        assert 0 <= y and y + dy <= inst.W, f"Box {idx}: Y out of bounds [{y}, {y + dy}] vs {inst.W}"
        assert 0 <= z and z + dz <= inst.H, f"Box {idx}: Z out of bounds [{z}, {z + dz}] vs {inst.H}"
        assert (dx, dy, dz) in orient_map[tid], (
            f"Box {idx} (type {tid}): illegal orientation {(dx, dy, dz)} not in {orient_map[tid]}"
        )
        used_counts[tid] += 1
        assert used_counts[tid] <= type_map[tid].qty, (
            f"Type {tid}: used {used_counts[tid]} > qty {type_map[tid].qty}"
        )
        total_vol += dx * dy * dz

    # Pairwise 3D AABB non-overlap
    for i in range(n):
        x1, y1, z1, dx1, dy1, dz1, _ = placements[i]
        for j in range(i + 1, n):
            x2, y2, z2, dx2, dy2, dz2, _ = placements[j]
            if (
                x1 < x2 + dx2 and x2 < x1 + dx1
                and y1 < y2 + dy2 and y2 < y1 + dy1
                and z1 < z2 + dz2 and z2 < z1 + dz1
            ):
                raise AssertionError(
                    f"3D overlap between box {i} {(x1,y1,z1,dx1,dy1,dz1)} and box {j} {(x2,y2,z2,dx2,dy2,dz2)}"
                )

    # Full 100% base support verification
    if full_support:
        by_top_z: Dict[int, List[Tuple[int, int, int, int]]] = {}
        for x, y, z, dx, dy, dz, _ in placements:
            by_top_z.setdefault(z + dz, []).append((x, y, x + dx, y + dy))
        for idx, (x, y, z, dx, dy, dz, _) in enumerate(placements):
            if z == 0:
                continue
            supporters = by_top_z.get(z, [])
            clipped = []
            x2, y2 = x + dx, y + dy
            for sx1, sy1, sx2, sy2 in supporters:
                cx1 = max(x, sx1)
                cy1 = max(y, sy1)
                cx2 = min(x2, sx2)
                cy2 = min(y2, sy2)
                if cx1 < cx2 and cy1 < cy2:
                    clipped.append((cx1, cy1, cx2, cy2))
            cov = _rect_union_area(clipped)
            base_area = dx * dy
            if cov != base_area:
                raise AssertionError(
                    f"Box {idx} at {(x,y,z,dx,dy,dz)}: full-support violation ({cov}/{base_area} = {cov/base_area:.4f})"
                )

    fill = total_vol / float(inst.container_volume)
    return {
        "n_placed": float(n),
        "volume_used": float(total_vol),
        "container_volume": float(inst.container_volume),
        "fill_ratio": fill,
        "fill_pct": fill * 100.0,
    }


if __name__ == "__main__":
    total = 0
    for k in range(1, 16):
        insts = load_br_class(k)
        total += len(insts)
        avg_types = sum(len(i.box_types) for i in insts) / len(insts)
        avg_boxes = sum(i.total_boxes for i in insts) / len(insts)
        avg_vol_ratio = sum(i.total_box_volume / i.container_volume for i in insts) / len(insts)
        print(
            f"BR{k:2d}: {len(insts)} insts | dims={insts[0].L}x{insts[0].W}x{insts[0].H} | "
            f"avg_types={avg_types:5.1f} | avg_boxes={avg_boxes:5.1f} | cargo/bin={avg_vol_ratio*100:5.1f}%"
        )
    print(f"TOTAL VERIFIED OFFICIAL INSTANCES: {total}")
