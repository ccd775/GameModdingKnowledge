#!/usr/bin/env python3
"""Skeleton proportion retarget for RE Engine character replacement: format-free reference math.

Method ("route A" in references/RE_ENGINE_SKELETON_PROPORTIONS.md): the runtime base pose keeps
every native joint ORIENTATION and scale; only local translations change.

- pinned joints (root / COG / Hip, joints that motions translate, the face) keep their native
  local translation;
- a mapped joint sits at its source offset carried by the geometry rotation of its nearest mapped
  ancestor. For the ancestor's aim child ("chain" joint) that is exactly the source bone length
  along the native bone direction. For any other mapped child ("branch": thigh under Hip, clavicle,
  finger roots) it keeps the source offset itself;
- an unmapped helper splits its native offset from the parent into an axial part along the
  parent's native bone (scaled with that bone's new/native length ratio) and a radial part (kept).
  Two thresholds: a bone shorter than min_segment (2 cm) gives helpers ratio 1; a bone shorter than
  min_aim (2 mm, e.g. a 1 mm Hip -> Spine_0) has no usable direction - its rotation is inherited and
  its child is not a chain joint. Short phalanges (~1.7 cm) still aim.

Every mapped joint also gets one geometry matrix T(new) @ R @ T(-source) that carries
(similarity-placed) source geometry into the new rest; source skin weights blend them (LBS).
R is solved hierarchically: a child first follows its parent's rotation, then swings minimally
onto the native direction. Joints listed in `roll` also align a second axis (palm, sole), and a
mapped joint without an aim child inherits its parent's rotation (never a silent identity).

Nothing here reads or writes a game file. Feed it the world rest of whichever resource provides
the base pose (fbxskel / refskel / mesh table), as 4x4 matrices with column vectors, and patch
only the translations back with the game's own writer. Requires numpy.

CLI (JSON in, JSON out):
    python re_proportion_retarget.py solve plan.json --output result.json
    python re_proportion_retarget.py legcurve --thigh 0.40 --shin 0.43 --native-thigh 0.42 \
        --native-shin 0.41
plan.json: {"native": {"names": [...], "parents": [...], "world": [[16 floats row-major], ...]},
            "source": {"name": [x, y, z], ...}, "mapping": {"native": "source", ...},
            "aim": {...}, "roll": {"native": ["a", "b"]}, "pinned": [...], "min_segment": 0.02,
            "min_aim": 0.002}
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Skeleton:
    names: list[str]
    parents: list[int]
    world: np.ndarray  # (N, 4, 4), column vectors, translation in [:3, 3]

    def __post_init__(self):
        self.world = np.asarray(self.world, dtype=float).reshape(len(self.names), 4, 4)
        if len(self.parents) != len(self.names) or len(set(self.names)) != len(self.names):
            raise ValueError("names must be unique and parents must match names")
        self.index = {n: i for i, n in enumerate(self.names)}

    def order(self) -> list[int]:
        """Parents before children (fbxskel usually is, but do not rely on it)."""
        children = [[] for _ in self.names]
        roots = []
        for i, p in enumerate(self.parents):
            (roots if p < 0 else children[p]).append(i)
        out, stack = [], roots[::-1]
        while stack:
            i = stack.pop()
            out.append(i)
            stack.extend(children[i][::-1])
        if len(out) != len(self.names):
            raise ValueError("skeleton has a cycle or a parent index out of range")
        return out

    def local(self, world: np.ndarray | None = None) -> np.ndarray:
        world = self.world if world is None else world
        out = np.empty_like(world)
        for i, p in enumerate(self.parents):
            out[i] = world[i] if p < 0 else np.linalg.inv(world[p]) @ world[i]
        return out


@dataclass
class Plan:
    mapping: dict[str, str]                      # native joint -> source joint
    aim: dict[str, str] = field(default_factory=dict)   # native joint -> native aim child
    roll: dict[str, tuple[str, str]] = field(default_factory=dict)  # second axis a -> b
    pinned: set[str] = field(default_factory=set)
    min_segment: float = 0.02   # below this a bone gives helpers ratio 1
    min_aim: float = 0.002      # below this a bone has no direction: inherit, no chain child


def unit(v):
    n = float(np.linalg.norm(v))
    if n < 1e-12:
        raise ValueError("zero-length direction")
    return np.asarray(v, dtype=float) / n


def swing(a, b) -> np.ndarray:
    """Smallest rotation taking direction a onto direction b."""
    a, b = unit(a), unit(b)
    c = float(np.clip(a @ b, -1.0, 1.0))
    axis = np.cross(a, b)
    s = float(np.linalg.norm(axis))
    if s < 1e-12:
        if c > 0:
            return np.eye(3)
        helper = np.eye(3)[int(np.argmin(np.abs(a)))]
        return axis_angle(np.cross(a, helper), math.pi)
    return axis_angle(axis, math.atan2(s, c))


def axis_angle(axis, angle) -> np.ndarray:
    x, y, z = unit(axis)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * (k @ k)


def twist_onto(rotation, axis, second_from, second_to) -> np.ndarray:
    """Turn `rotation` about `axis` so that rotation @ second_from lines up with second_to."""
    axis = unit(axis)
    a = rotation @ second_from
    a, b = a - (a @ axis) * axis, np.asarray(second_to, float) - (second_to @ axis) * axis
    if np.linalg.norm(a) < 1e-9 or np.linalg.norm(b) < 1e-9:
        return rotation
    a, b = unit(a), unit(b)
    angle = math.atan2(float(np.cross(a, b) @ axis), float(np.clip(a @ b, -1, 1)))
    return axis_angle(axis, angle) @ rotation


def translation(v) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = v
    return m


def anchor_similarity(native_anchor, source_anchor, up: int = 1):
    """Uniform scale + horizontal offset that puts the source anchor on the native anchor height
    and keeps the source ground (up = 0) on the game ground. Returns (scale, offset)."""
    native_anchor, source_anchor = np.asarray(native_anchor, float), np.asarray(source_anchor, float)
    if source_anchor[up] <= 0:
        raise ValueError("source anchor must be above the ground")
    s = native_anchor[up] / source_anchor[up]
    offset = native_anchor - s * source_anchor
    offset[up] = 0.0
    return s, offset


def similarity(points: dict, scale: float, offset) -> dict:
    return {k: scale * np.asarray(v, float) + offset for k, v in points.items()}


def solve(native: Skeleton, source: dict, plan: Plan) -> dict:
    """New rest (native orientations) and per-joint geometry matrices. `source` holds the
    similarity-placed source joint positions, keyed by source name."""
    idx, parents, order = native.index, native.parents, native.order()
    nat = native.world[:, :3, 3]
    nat_local = native.local()
    mapped = {n for n, s in plan.mapping.items() if n in idx and s in source}
    unknown = (set(plan.pinned) | set(plan.aim) | set(plan.roll)) - set(idx)
    if unknown:
        raise ValueError(f"plan names not in the native skeleton: {sorted(unknown)}")
    src = {n: np.asarray(source[plan.mapping[n]], float) for n in mapped}

    children = {n: [] for n in native.names}
    for i, p in enumerate(parents):
        if p >= 0:
            children[native.names[p]].append(native.names[i])

    def mapped_ancestor(i):
        p = parents[i]
        while p >= 0 and native.names[p] not in mapped:
            p = parents[p]
        return native.names[p] if p >= 0 else None

    aim: dict[str, str | None] = {}
    for n in mapped:
        if n in plan.aim:
            if plan.aim[n] not in mapped:
                raise ValueError(f"aim child {plan.aim[n]} of {n} is not mapped")
            aim[n] = plan.aim[n]
            continue
        # mapped descendants whose nearest mapped ancestor is n
        cands = [m for m in mapped if m != n and mapped_ancestor(idx[m]) == n]
        if len(cands) > 1:
            raise ValueError(f"{n} has several mapped children {sorted(cands)}: give plan.aim")
        aim[n] = cands[0] if cands else None

    # ratio = new / native bone length. The new length is the source length, unless the aim child
    # is pinned (then it keeps its native offset). A bone shorter than min_aim has no usable
    # direction (a 1 mm Hip -> Spine_0): rotation inherited, child not a chain joint.
    ratio, degenerate = {}, set()
    for n, c in aim.items():
        if c is None:
            continue
        native_len = float(np.linalg.norm(nat[idx[c]] - nat[idx[n]]))
        source_len = float(np.linalg.norm(src[c] - src[n]))
        if min(native_len, source_len) < plan.min_aim:
            degenerate.add(n)
        new_len = native_len if c in plan.pinned else source_len
        ratio[n] = new_len / native_len if native_len >= plan.min_segment and n not in degenerate else 1.0

    new = nat.copy()
    rot: dict[str, np.ndarray] = {}
    geo: dict[str, np.ndarray] = {}
    kind: dict[str, str] = {}
    for i in order:
        n, p = native.names[i], parents[i]
        anchor = mapped_ancestor(i)
        if p < 0:
            new[i], kind[n] = nat[i], "root"
        elif n in plan.pinned:
            new[i] = new[p] + native.world[p][:3, :3] @ nat_local[i][:3, 3]
            kind[n] = "pinned"
        elif n in mapped and anchor is not None:
            new[i] = new[idx[anchor]] + rot[anchor] @ (src[n] - src[anchor])
            kind[n] = "chain" if aim.get(anchor) == n and anchor not in degenerate else "branch"
        elif n in mapped:
            new[i], kind[n] = src[n], "free"
        else:
            off = nat[i] - nat[p]
            pn = native.names[p]
            c = aim.get(pn)
            if c is not None and ratio.get(pn, 1.0) != 1.0:
                axis = unit(nat[idx[c]] - nat[idx[pn]])
                axial = (off @ axis) * axis
                off = axial * ratio[pn] + (off - axial)
            new[i], kind[n] = new[p] + off, "helper"
        if n in mapped:
            base = rot[anchor] if anchor is not None else np.eye(3)
            c = aim.get(n)
            if c is None or n in degenerate:
                r = base                  # terminal or degenerate joint: inherit, explicitly
                kind[n] += "+inherit"
            else:
                d_nat = nat[idx[c]] - nat[i]
                r = swing(base @ (src[c] - src[n]), d_nat) @ base
                if n in plan.roll:
                    a, b = plan.roll[n]
                    r = twist_onto(r, d_nat, src[b] - src[a], nat[idx[b]] - nat[idx[a]])
            rot[n] = r
            m = np.eye(4)
            m[:3, :3] = r
            geo[n] = translation(new[i]) @ m @ translation(-src[n])

    world = native.world.copy()
    world[:, :3, 3] = new
    return {"world": world, "local": native.local(world), "rotation": rot, "geometry": geo,
            "kind": kind, "ratio": ratio, "aim": aim, "degenerate": sorted(degenerate)}


def source_bone_matrices(result: dict, mapping: dict, source_parents: dict) -> dict:
    """One matrix per source bone: its own mapped joint's, else its nearest mapped ancestor's."""
    reverse = {s: n for n, s in mapping.items() if n in result["geometry"]}
    out = {}
    for bone in source_parents:
        cursor, seen = bone, set()
        while cursor is not None and cursor not in reverse:
            if cursor in seen:
                raise ValueError(f"source hierarchy cycle at {cursor}")
            seen.add(cursor)
            cursor = source_parents.get(cursor)
        out[bone] = result["geometry"][reverse[cursor]] if cursor is not None else np.eye(4)
    return out


def bake(points, indices, weights, matrices, normals=None):
    """Linear blend skinning of rest geometry: points (N,3), indices (N,K) into matrices (M,4,4),
    weights (N,K). Normals use the inverse transpose of each vertex's blended linear part."""
    points, weights = np.asarray(points, float), np.asarray(weights, float)
    blend = np.einsum("nk,nkij->nij", weights, np.asarray(matrices, float)[np.asarray(indices)])
    out = np.einsum("nij,nj->ni", blend[:, :3, :3], points) + blend[:, :3, 3]
    if normals is None:
        return out, None
    inv_t = np.transpose(np.linalg.inv(blend[:, :3, :3]), (0, 2, 1))
    n = np.einsum("nij,nj->ni", inv_t, np.asarray(normals, float))
    return out, n / np.linalg.norm(n, axis=1, keepdims=True)


def check(native: Skeleton, result: dict, tol: float = 1e-6) -> dict:
    """Offline gates: only translations changed, FK read-back, chain directions, pinned joints,
    left/right segment lengths."""
    nl, rl = native.local(), result["local"]
    linear = float(np.max(np.abs(nl[:, :3, :3] - rl[:, :3, :3])))
    fk = np.empty_like(rl)
    for i in native.order():
        p = native.parents[i]
        fk[i] = rl[i] if p < 0 else fk[p] @ rl[i]
    fk_err = float(np.max(np.abs(fk - result["world"])))
    angles, pinned_err = [0.0], [0.0]
    for n, k in result["kind"].items():
        i = native.index[n]
        if k.startswith("chain"):
            a, b = nl[i][:3, 3], rl[i][:3, 3]
            if np.linalg.norm(a) > 1e-9 and np.linalg.norm(b) > 1e-9:
                angles.append(math.degrees(math.acos(float(np.clip(unit(a) @ unit(b), -1, 1)))))
        if k.startswith(("pinned", "root")):
            pinned_err.append(float(np.max(np.abs(nl[i][:3, 3] - rl[i][:3, 3]))))
    lengths = {n: float(np.linalg.norm(rl[native.index[n]][:3, 3])) for n in native.names}
    asym = {}
    for n in native.names:
        if n.startswith("L_") and "R_" + n[2:] in lengths:
            asym[n[2:]] = abs(lengths[n] - lengths["R_" + n[2:]])
    errors = []
    if linear > tol:
        errors.append(f"local rotation/scale changed by {linear:.3g}")
    if fk_err > tol:
        errors.append(f"FK read-back differs by {fk_err:.3g}")
    if max(angles) > 1e-3:
        errors.append(f"a chain joint left its native direction by {max(angles):.4f} deg")
    if max(pinned_err) > tol:
        errors.append(f"a pinned joint moved by {max(pinned_err):.3g}")
    return {"local_linear_change": linear, "fk_readback": fk_err,
            "chain_direction_deg": max(angles), "pinned_change": max(pinned_err),
            "left_right_length_diff": dict(sorted(asym.items(), key=lambda kv: -kv[1])[:8]),
            "errors": errors, "passed": not errors}


def bind_closure(bind_world: dict, base_world: dict, shared, tol: float = 1e-5) -> dict:
    """Mesh bind == base pose for every shared weighted joint. An empty comparison set fails."""
    shared = sorted(set(shared))
    missing = [n for n in shared if n not in bind_world or n not in base_world]
    compared = [n for n in shared if n in bind_world and n in base_world]
    worst = max((float(np.max(np.abs(np.asarray(bind_world[n]) - np.asarray(base_world[n]))))
                 for n in compared), default=float("inf"))
    passed = bool(compared) and not missing and worst <= tol
    return {"expected": len(shared), "compared": len(compared), "missing": missing,
            "max_error": worst, "passed": passed}


def leg_error_curve(thigh, shin, native_thigh, native_shin, knee_degrees=range(0, 141, 10)):
    """Foot error when native leg rotations drive other leg lengths with the hip at its native
    (animated) height. Planar model: the native pose keeps the ankle under the hip. Positive
    `sink` = the foot goes below the native contact; `drift` = forward/back slide."""
    rows = []
    for k in knee_degrees:
        kr = math.radians(k)
        # native: thigh angle a (from vertical) with L1 sin a + L2 sin(a - k) = 0
        a = math.atan2(native_shin * math.sin(kr), native_thigh + native_shin * math.cos(kr))
        native_drop = native_thigh * math.cos(a) + native_shin * math.cos(a - kr)
        drop = thigh * math.cos(a) + shin * math.cos(a - kr)
        drift = thigh * math.sin(a) + shin * math.sin(a - kr)
        rows.append({"knee_deg": k, "sink_m": drop - native_drop, "drift_m": drift})
    return rows


def hand_contact_shift(native_world: dict, new_world: dict, left_arm, right_arm) -> dict:
    """How far the two hands move relative to each other when native arm rotations drive the new
    arm lengths (clavicles near rest, upper arm and forearm ratios close).

    Each hand lands at upper_arm + k * (native hand - native upper_arm), k = new / native reach,
    so the hand-to-hand vector changes by (new L - new R upper arm) - k * (native L - native R)
    in every pose. Contacts between the hands (palms together, two-handed grips) survive only if
    the shoulder-width ratio equals k. `lateral_m` < 0: the hands cross past each other."""
    def pos(world, name):  # a position or a 4x4 world matrix
        p = np.asarray(world[name], float)
        return p[:3, 3] if p.shape == (4, 4) else p.reshape(3)

    def reach(world, arm):
        return sum(float(np.linalg.norm(pos(world, b) - pos(world, a))) for a, b in zip(arm, arm[1:]))

    k = (reach(new_world, left_arm) + reach(new_world, right_arm)) / (
        reach(native_world, left_arm) + reach(native_world, right_arm))
    nat_span = pos(native_world, left_arm[0]) - pos(native_world, right_arm[0])
    new_span = pos(new_world, left_arm[0]) - pos(new_world, right_arm[0])
    shift = new_span - k * nat_span
    return {"arm_ratio": k, "shoulder_ratio": float(np.linalg.norm(new_span) / np.linalg.norm(nat_span)),
            "shift": shift.tolist(), "shift_m": float(np.linalg.norm(shift)),
            "lateral_m": float(shift @ unit(nat_span))}


def edge_ratio(before, after, edges) -> float:
    """Largest edge stretch caused by baking (catches LBS collapse at large swings)."""
    before, after, edges = np.asarray(before, float), np.asarray(after, float), np.asarray(edges)
    lb = np.linalg.norm(before[edges[:, 0]] - before[edges[:, 1]], axis=1)
    la = np.linalg.norm(after[edges[:, 0]] - after[edges[:, 1]], axis=1)
    keep = lb > 1e-9
    return float(np.max(np.maximum(la[keep] / lb[keep], lb[keep] / np.maximum(la[keep], 1e-12))))


def _load_plan(path: Path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    n = doc["native"]
    world = np.asarray(n["world"], float).reshape(-1, 4, 4)
    native = Skeleton(n["names"], n["parents"], world)
    plan = Plan(doc["mapping"], doc.get("aim", {}), {k: tuple(v) for k, v in doc.get("roll", {}).items()},
                set(doc.get("pinned", [])), float(doc.get("min_segment", 0.02)),
                float(doc.get("min_aim", 0.002)))
    return native, doc["source"], plan


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="RE Engine skeleton proportion retarget (format-free).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("solve", help="solve a plan JSON (source positions already similarity-placed)")
    s.add_argument("plan", type=Path)
    s.add_argument("--output", type=Path, required=True)
    g = sub.add_parser("legcurve", help="foot sink / drift over knee flexion")
    for name in ("thigh", "shin", "native-thigh", "native-shin"):
        g.add_argument(f"--{name}", type=float, required=True)
    args = ap.parse_args(argv)
    if args.cmd == "legcurve":
        print(json.dumps(leg_error_curve(args.thigh, args.shin, args.native_thigh, args.native_shin), indent=1))
        return 0
    native, source, plan = _load_plan(args.plan)
    result = solve(native, source, plan)
    gates = check(native, result)
    out = {"names": native.names, "kind": result["kind"], "ratio": result["ratio"],
           "local_translation": result["local"][:, :3, 3].round(7).tolist(),
           "world": result["world"].reshape(len(native.names), 16).round(7).tolist(),
           "geometry": {k: v.reshape(16).round(7).tolist() for k, v in result["geometry"].items()},
           "gates": gates}
    args.output.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(gates, indent=1, ensure_ascii=False))
    return 0 if gates["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
