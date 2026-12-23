"""Schema-agnostic deterministic verifier for industrial digital-twin specs."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List


def _aabb_overlap(a: Dict, b: Dict, clearance: float) -> bool:
    for axis in ("x", "y", "z"):
        a_min, a_max = a["pos"][axis], a["pos"][axis] + a["size"][axis]
        b_min, b_max = b["pos"][axis], b["pos"][axis] + b["size"][axis]
        if a_max + clearance <= b_min or b_max + clearance <= a_min:
            return False
    return True


def evaluate_plant(plant: Dict) -> List[Dict]:
    """Return a list of invariant violations; empty list means PASS."""
    violations: List[Dict] = []
    units: List[Dict] = plant.get("units", [])
    edges: List[Dict] = plant.get("edges", [])
    by_id = {u["id"]: u for u in units}
    min_clearance = float(plant.get("min_clearance_m", 0.5))

    # 1. 3D bounding-box collision / clearance check
    for i in range(len(units)):
        for j in range(i + 1, len(units)):
            if _aabb_overlap(units[i], units[j], min_clearance):
                violations.append({
                    "rule": "collision_clearance",
                    "units": [units[i]["id"], units[j]["id"]],
                    "message": f"Units {units[i]['id']} and {units[j]['id']} violate {min_clearance}m clearance",
                })

    # 2. Telemetry capability check
    for u in units:
        if u.get("category") == "static_vessel" and "vibration_mm_s" in u.get("telemetry", []):
            violations.append({
                "rule": "telemetry_binding",
                "units": [u["id"]],
                "message": f"Static vessel {u['id']} cannot bind rotary vibration_mm_s telemetry",
            })

    # 3. Edge topology, gravity-drain elevation, and phase compatibility
    inflow: Dict[str, float] = {u["id"]: 0.0 for u in units}
    outflow: Dict[str, float] = {u["id"]: 0.0 for u in units}

    for edge in edges:
        src = by_id.get(edge["from"])
        dst = by_id.get(edge["to"])
        if not src or not dst:
            violations.append({
                "rule": "edge_reference",
                "units": [edge["from"], edge["to"]],
                "message": f"Dangling edge {edge['from']} -> {edge['to']}",
            })
            continue

        flow = float(edge.get("mass_kg_h", 0.0))
        outflow[src["id"]] += flow
        inflow[dst["id"]] += flow

        if edge.get("flow_mode") == "gravity":
            src_z = float(src.get("outlet_z", src["pos"]["z"]))
            dst_z = float(dst.get("inlet_z", dst["pos"]["z"] + dst["size"]["z"]))
            if src_z <= dst_z:
                violations.append({
                    "rule": "gravity_elevation",
                    "units": [src["id"], dst["id"]],
                    "message": f"Gravity edge {src['id']} ({src_z}m) -> {dst['id']} ({dst_z}m) lacks downward head",
                })

        accepted = dst.get("accepted_phases")
        if accepted and edge.get("phase") not in accepted:
            violations.append({
                "rule": "phase_compatibility",
                "units": [src["id"], dst["id"]],
                "message": f"Unit {dst['id']} rejects phase '{edge.get('phase')}' (accepts {accepted})",
            })

    # 4. Mass balance on interior (transfer/process) nodes
    for u in units:
        if u.get("role") == "interior":
            i_flow, o_flow = inflow[u["id"]], outflow[u["id"]]
            if max(i_flow, o_flow) > 0:
                rel_err = abs(i_flow - o_flow) / max(i_flow, o_flow)
                if rel_err > 0.01:
                    violations.append({
                        "rule": "mass_balance",
                        "units": [u["id"]],
                        "message": f"Interior unit {u['id']} imbalance: in={i_flow}, out={o_flow} kg/h",
                    })

    return violations


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python evaluator.py <plants.json>")
        return 2
    data = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    failed = 0
    for plant in data:
        issues = evaluate_plant(plant)
        status = "PASS" if not issues else f"FAIL ({len(issues)})"
        print(f"[{status}] {plant['id']} ({plant['domain']})")
        for issue in issues:
            print(f"  - {issue['rule']}: {issue['message']}")
        if issues:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
