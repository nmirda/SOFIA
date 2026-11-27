#!/usr/bin/env python3
"""Catalog analysis: preflight. Sanity-check parameters BEFORE spending GPU hours.

Verifies the box satisfies HOOMD's minimum-image criterion, that the peak Morse
force cannot overwhelm the contact force (which is how these runs collapse),
that the cutoff covers the attraction range, and that dt is stable.
Pure arithmetic -- no trajectory, no GPU. Prints one JSON object.
"""
import argparse, json, math

p = argparse.ArgumentParser()
p.add_argument("--N", type=int, default=500)
p.add_argument("--R", type=float, default=1.0)
p.add_argument("--phi", type=float, default=0.10)
p.add_argument("--kT", type=float, default=0.1)
p.add_argument("--D0_kT", type=float, default=20.0)
p.add_argument("--kappa", type=float, default=30.0)
p.add_argument("--r_c", type=float, default=1.0)
p.add_argument("--f_contact", type=float, default=100.0)
p.add_argument("--dt", type=float, default=0.001)
p.add_argument("--nlist_buffer", type=float, default=0.05)
a = p.parse_args()

checks, worst = [], "ok"


def check(name, ok, level, detail, **extra):
    global worst
    if not ok and level == "fail":
        worst = "fail"
    elif not ok and level == "warn" and worst == "ok":
        worst = "warn"
    checks.append({"check": name, "pass": bool(ok), "detail": detail, **extra})


# --- box geometry ----------------------------------------------------------
v_particle = (4.0 / 3.0) * math.pi * a.R ** 3
L = (a.N * v_particle / a.phi) ** (1.0 / 3.0)
r_cut = a.r_c + 2.0 * a.R                      # surface-surface cutoff + contact diameter
rmax = r_cut + a.nlist_buffer
check("min_image", L > 2.0 * rmax, "fail",
      f"L={L:.3f} must exceed 2*(r_cut+buffer)={2*rmax:.3f}",
      box_L=round(L, 4), r_cut=r_cut, min_L=round(2 * rmax, 4))

# --- attraction vs contact force ------------------------------------------
# Morse U = D0[exp(-2k(r-r0)) - 2exp(-k(r-r0))]; |F| peaks at k*D0/2 near r0.
D0 = a.D0_kT * a.kT
peak_force = a.kappa * D0 / 2.0
ratio = peak_force / a.f_contact if a.f_contact else float("inf")
check("contact_force_sufficient", ratio < 1.0, "fail",
      f"peak Morse force kappa*D0/2 = {peak_force:.2f} vs f_contact = {a.f_contact:.1f} "
      f"(ratio {ratio:.2f}); >1 lets particles interpenetrate and the run collapses",
      peak_force=round(peak_force, 4), f_contact=a.f_contact, ratio=round(ratio, 4))

# --- attraction range vs cutoff -------------------------------------------
attraction_range = 3.0 / a.kappa
check("cutoff_covers_attraction", a.r_c >= attraction_range, "warn",
      f"r_c={a.r_c} should be >= 3/kappa={attraction_range:.3f} or the well is truncated",
      attraction_range=round(attraction_range, 4))

# --- timestep --------------------------------------------------------------
check("dt_stable", 0 < a.dt <= 0.01, "fail",
      f"dt={a.dt}; BD/DPD at these energies is unstable above ~0.01")

# --- gelation plausibility (informational) ---------------------------------
check("attraction_strong_enough", a.D0_kT >= 4.0, "warn",
      f"D0={a.D0_kT} kT; gelation normally needs >= ~4 kT")

# --- finite size (informational, needed for the percolation claim) ---------
box_diam = L / (2.0 * a.R)
check("box_large_enough_for_percolation", box_diam >= 10.0, "warn",
      f"box is {box_diam:.1f} particle diameters across; below ~10 a percolation "
      f"test is dominated by finite-size effects",
      box_L_in_diameters=round(box_diam, 3))

print(json.dumps({
    "verdict": {"ok": "safe_to_submit", "warn": "submit_with_caution",
                "fail": "do_not_submit"}[worst],
    "box_L": round(L, 4),
    "box_L_in_diameters": round(box_diam, 3),
    "r_cut": r_cut,
    "min_image_ok": bool(L > 2.0 * rmax),
    "dt_ok": bool(0 < a.dt <= 0.01),
    "number_density": round(a.N / L ** 3, 5),
    "D0_energy_units": round(D0, 4),
    "peak_force_vs_f_contact": round(ratio, 4),
    "checks": checks,
}, indent=1))
