# industrial-twin-eval

Minimal, zero-dependency deterministic benchmark for coupled 2D-topology and 3D-spatial plant digital-twin verification across non-reactive discrete mechanical and food/beverage batch lines (craft brewing and metal forging).

## What It Checks (Schema-Agnostic Invariants)
1. **3D Bounding-Box Clearance (`collision_clearance`)**: Every pair of placed equipment units must satisfy minimum clearance without AABB overlap.
2. **Gravity-Drain Elevation (`gravity_elevation`)**: Edges marked `flow_mode: "gravity"` must drop monotonically (`source.outlet_z > target.inlet_z`).
3. **Mass & Phase Conservation (`mass_balance`)**: Interior flow nodes must balance total incoming vs. outgoing mass flow within tolerance (`±1%`), and solid/liquid phases cannot mix into incompatible unit classes.
4. **Equipment-Class Telemetry (`telemetry_binding`)**: Static vessels cannot declare rotary vibration metrics (`vibration_mm_s`).

## Quick Start
```bash
python -m unittest discover -s tests -v
python evaluator.py benchmarks/plants.json
```

No external packages, live plant connections, or cloud credentials are required.
