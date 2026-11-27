"""Pre-submission sanity check for the N=300 DPD solvent sweep.

Prints, for each kT in the sweep, the dimensionless groups that decide whether
the fixed protocol (dt = 0.01, 1e5 steps, write every 10 time units) is
adequate, plus the Groot-Warren kinetic-theory expectations to compare the
measurement against.

The key observation this script is built around:
  with A = 25 kT / r_c the conservative force scales WITH kT, so in reduced
  units (lengths r_c, mass m, energy kT, time t* = r_c sqrt(m/kT)) the ONLY
  thing that changes with temperature is the reduced friction
        gamma* = gamma r_c / sqrt(m kT)   = 4.5 / sqrt(kT)
  and the reduced timestep
        dt*     = dt sqrt(kT/m) / r_c     = 0.01 sqrt(kT).
  Therefore D(kT) = sqrt(kT) * Dstar(gamma*), and the measured D(kT) relation
  cannot be a single power law over a wide range: it must cross over from
  D ~ kT^1 at high gamma* (low kT, overdamped) to D ~ kT^0.5 at low gamma*
  (high kT, ballistic/kinetic).
"""

import argparse
import json
import math

import numpy as np

GAMMA = 4.5
RHO = 3.0
R_C = 1.0
A0_OVER_KT = 25.0
M = 1.0

# experimental targets, converted with r_c = 1 nm, tau = 1 ps
#   1 r_c^2/tau = 1e-6 m^2/s
TARGETS = {
    "water":     dict(D=2.299e-9, lo=2.27e-9,  hi=2.30e-9),
    "ethanol":   dict(D=1.05e-9,  lo=0.9975e-9, hi=1.1025e-9),
    "n-hexane":  dict(D=4.325e-9, lo=4.21e-9,  hi=4.44e-9),
    "olive-oil": dict(D=8.2e-12,  lo=5.0e-12,  hi=12.0e-12),
}
SI_PER_SIM = 1e-6  # m^2/s per (r_c^2 / tau)


def groot_warren_D(kT, gamma=GAMMA, rho=RHO, r_c=R_C):
    """Groot & Warren 1997 ideal-DPD estimate: D = 45 kT / (2 pi gamma rho r_c^3).

    This neglects the conservative force entirely, so it is an UPPER bound for
    the A = 25 kT/r_c fluid.
    """
    return 45.0 * kT / (2.0 * math.pi * gamma * rho * r_c**3)


def groot_warren_eta(kT, gamma=GAMMA, rho=RHO, r_c=R_C):
    """Groot & Warren 1997: eta = 45 kT/(4 pi gamma r_c^3 rho) + 2 pi gamma rho^2 r_c^5/1575."""
    return 45.0 * kT / (4.0 * math.pi * gamma * r_c**3 * rho) + \
        2.0 * math.pi * gamma * rho**2 * r_c**5 / 1575.0


def single_particle_friction(gamma=GAMMA, rho=RHO, r_c=R_C):
    """zeta = gamma rho int w(r)^2 dV = gamma rho 4 pi r_c^3 / 30."""
    return gamma * rho * 4.0 * math.pi * r_c**3 / 30.0


def report(kts, N=300, dt=0.01, steps=100000, write_dt=10.0, nlist_buffer=0.1):
    L = (N / RHO) ** (1.0 / 3.0)
    zeta = single_particle_friction()
    rows = []
    print(f"N = {N}   rho = {RHO}   L = {L:.6f} r_c   "
          f"({L:.3f} nm cube, volume {L**3:.2f} r_c^3)")
    print(f"r_cut = {R_C}, nlist buffer {nlist_buffer} -> "
          f"r_cut+buffer = {R_C + nlist_buffer:.3f}, L/2 = {L/2:.4f}  "
          f"{'OK' if R_C + nlist_buffer < L/2 else 'MINIMUM IMAGE BROKEN'}")
    n_nb = RHO * 4.0 / 3.0 * math.pi * R_C**3
    print(f"mean neighbours inside r_c: {n_nb:.2f}")
    print(f"single-particle DPD friction zeta = gamma rho 4 pi r_c^3/30 = {zeta:.4f} "
          f"-> velocity relaxation time m/zeta = {M/zeta:.4f} time units "
          f"= {M/zeta/dt:.1f} steps of dt={dt}")
    print(f"production: {steps} steps x dt={dt} = {steps*dt:.0f} time units, "
          f"GSD every {write_dt} -> {int(steps*dt/write_dt)+1} frames")
    print()
    hdr = (f"{'kT':>10} {'A0':>9} {'gamma*':>9} {'dt*':>8} {'v_th':>9} "
           f"{'v_th*dt':>9} {'D_GW':>10} {'eta_GW':>8} {'MSD(250)':>10} "
           f"{'rms/L':>7} {'t_box':>9}")
    print(hdr)
    print("-" * len(hdr))
    for kT in kts:
        gstar = GAMMA * R_C / math.sqrt(M * kT)
        dtstar = dt * math.sqrt(kT / M) / R_C
        vth = math.sqrt(kT / M)
        D = groot_warren_D(kT)
        eta = groot_warren_eta(kT)
        msd250 = 6 * D * 250.0
        rms = math.sqrt(msd250)
        t_box = L**2 / (6 * D)
        rows.append(dict(kT=kT, A0=A0_OVER_KT * kT, gamma_star=gstar,
                         dt_star=dtstar, D_GW=D, eta_GW=eta))
        print(f"{kT:10.3g} {A0_OVER_KT*kT:9.4g} {gstar:9.2f} {dtstar:8.2e} "
              f"{vth:9.3g} {vth*dt:9.2e} {D:10.3e} {eta:8.4f} {msd250:10.3e} "
              f"{rms/L:7.3f} {t_box:9.3g}")
    print()
    print("Targets, converted with r_c = 1 nm and tau = 1 ps "
          "(1 r_c^2/tau = 1e-6 m^2/s):")
    print(f"{'solvent':>10} {'D_exp [m^2/s]':>16} {'D_sim':>12} "
          f"{'kT if D=D_GW':>14}")
    for name, t in TARGETS.items():
        dsim = t["D"] / SI_PER_SIM
        # invert the ideal-DPD estimate as a first guess
        kt_guess = dsim * 2.0 * math.pi * GAMMA * RHO / 45.0
        print(f"{name:>10} {t['D']:16.4g} {dsim:12.4g} {kt_guess:14.4g}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="outputs/preflight.json")
    args = ap.parse_args()
    kts = [10 ** e for e in np.arange(-6.0, 1.01, 0.5)]
    rows = report(kts)
    import os
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as fh:
        json.dump(dict(rows=rows, targets=TARGETS, si_per_sim=SI_PER_SIM), fh, indent=1)
    print(f"\nwritten {args.out}")


if __name__ == "__main__":
    main()
