#!/usr/bin/env python
"""Print the pore-size result tables that go into REPORT.md."""
import json
import sys

d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "outputs/poresize.json"))
print("CHECKS"); print(json.dumps(d["checks"], indent=1))
print("\nTORQUATO"); print(json.dumps(d["torquato"], indent=1))
print("\nBHATTACHARYA-GUBBINS"); print(json.dumps(d["bg"], indent=1))
print("\nRESOLUTION"); print(json.dumps(d["resolution"], indent=1))
print("\nGRID CONVERGENCE  (lower bound / rigorous upper bound)")
for c in d["convergence_grid"]:
    b, u = c["bg"], c["bg_upper_bound"]
    print(f"  n={c['grid_n']:4d} h={c['h']:.4f} candidates={c['n_candidates']:9d}"
          f"  mean {b['mean']:.4f}/{u['mean']:.4f}"
          f"  median {b['median']:.4f}/{u['median']:.4f}"
          f"  p95 {b['p95']:.4f}/{u['p95']:.4f}")
print("\nMONTE-CARLO CONVERGENCE")
for c in d["convergence_mc"]:
    t, b = c["torquato"], c["bg"]
    print(f"  n={c['n_void_samples']:8d}  torquato mean {t['mean']:.4f} "
          f"median {t['median']:.4f} p95 {t['p95']:.4f} | r_BG mean "
          f"{b['mean']:.4f} median {b['median']:.4f} p95 {b['p95']:.4f}")
print(f"\nlargest inscribed sphere radius = {d['largest_inscribed_sphere_radius']:.4f}")
print(f"runtime_s = {d['runtime_s']:.1f}")
