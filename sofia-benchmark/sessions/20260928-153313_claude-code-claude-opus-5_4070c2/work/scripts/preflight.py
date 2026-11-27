#!/usr/bin/env python
"""Preflight parameter sanity check for the BD colloid gelation task.

Implements the postprocessing_catalog(name="preflight") conventions:
  * box edge  L = (N * (4/3) pi R^3 / phi)^(1/3), and L must comfortably
    exceed 2*(r_cut_total + nlist buffer) so the minimum image convention holds
  * peak Morse force ~ kappa*D0/2 compared against f_contact
  * dt must be well below ~0.01 for BD at these energies

Writes outputs/preflight.json and prints a human-readable report.
No trajectory required -- run this BEFORE submitting any GPU work.
"""
import argparse
import json
import math
import os


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--N', type=int, default=500)
    p.add_argument('--phi', type=float, default=0.10)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0_kT', type=float, default=20.0, help='well depth in units of kT')
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--r_c', type=float, default=1.0, help='surface-to-surface cutoff')
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--f_contact', type=float, default=100.0)
    p.add_argument('--nlist_buffer', type=float, default=0.05)
    p.add_argument('--out', default='outputs/preflight.json')
    a = p.parse_args()

    V_p = (4.0 / 3.0) * math.pi * a.R ** 3
    L = (a.N * V_p / a.phi) ** (1.0 / 3.0)
    L_diam = L / (2.0 * a.R)

    # r0 = 2R in this build's Morse, so the real pair cutoff is r_c + 2R
    r_cut_total = a.r_c + 2.0 * a.R
    min_image_limit = 2.0 * (r_cut_total + a.nlist_buffer)
    min_image_ok = bool(L > min_image_limit)

    D0 = a.D0_kT * a.kT
    # Morse U(r) = D0[exp(-2k(r-r0)) - 2exp(-k(r-r0))]; |F| is maximal at
    # r-r0 = ln(2)/kappa, where F = -kappa*D0/2 (attractive, pulling inward).
    peak_force = a.kappa * D0 / 2.0
    ratio = peak_force / a.f_contact
    force_ok = bool(ratio < 1.0)

    dt_ok = bool(a.dt <= 0.01)

    # range of attraction ~ 3/kappa must fit inside the cutoff
    attraction_range = 3.0 / a.kappa
    range_ok = bool(a.r_c >= attraction_range)

    # free-draining BD reference numbers (gamma = alpha * diameter in HOOMD)
    eta0 = 1.0
    alpha_drag = 3.0 * math.pi * eta0
    gamma = alpha_drag * (2.0 * a.R)
    D_free = a.kT / gamma
    tau_D = (a.R ** 2) / D_free          # time to diffuse one radius
    dt_over_tauD = a.dt / tau_D

    # random-placement coordination expectation for the contact-gap cutoff
    r_bond = 2.0 * a.R + 0.1
    Z_random = (a.N / L ** 3) * (4.0 / 3.0) * math.pi * r_bond ** 3

    verdict = 'GO' if (min_image_ok and force_ok and dt_ok and range_ok) else 'NO-GO'

    res = {
        'N': a.N, 'phi': a.phi, 'R': a.R, 'kT': a.kT,
        'D0_kT': a.D0_kT, 'D0_energy': D0, 'kappa': a.kappa,
        'dt': a.dt, 'f_contact': a.f_contact,
        'box_L': L,
        'box_L_in_diameters': L_diam,
        'r_c_surface_to_surface': a.r_c,
        'r0_used': 2.0 * a.R,
        'r_cut_total': r_cut_total,
        'min_image_limit_2x_rcut_plus_buffer': min_image_limit,
        'min_image_ok': min_image_ok,
        'peak_morse_force_kappa_D0_over_2': peak_force,
        'peak_force_vs_f_contact': ratio,
        'peak_force_ok': force_ok,
        'dt_ok': dt_ok,
        'attraction_range_3_over_kappa': attraction_range,
        'attraction_range_fits_in_rcut': range_ok,
        'gamma_BD': gamma,
        'D_free_single_particle': D_free,
        'tau_diffusive_R2_over_D': tau_D,
        'dt_over_tau_D': dt_over_tauD,
        'bond_cutoff_contact_gap': r_bond,
        'Z_random_expectation': Z_random,
        'verdict': verdict,
    }

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(res, f, indent=2)

    print('==== PREFLIGHT ====')
    print(f"N = {a.N}, phi = {a.phi}, R = {a.R}")
    print(f"box_L                      = {L:.4f}  ({L_diam:.2f} particle diameters)")
    print(f"r_cut total (r_c + 2R)     = {r_cut_total:.3f}")
    print(f"min-image needs L >        = {min_image_limit:.3f}   -> min_image_ok = {min_image_ok}")
    print(f"D0                         = {D0:.4f} energy ({a.D0_kT:g} kT)")
    print(f"peak Morse force kappa*D0/2= {peak_force:.3f}")
    print(f"f_contact                  = {a.f_contact:.3f}")
    print(f"peak_force_vs_f_contact    = {ratio:.4f}  -> ok = {force_ok}")
    print(f"dt                         = {a.dt:g}  -> dt_ok = {dt_ok}")
    print(f"3/kappa (attraction range) = {attraction_range:.4f} <= r_c({a.r_c:g})? {range_ok}")
    print(f"gamma = alpha*diameter     = {gamma:.4f}")
    print(f"D_free = kT/gamma          = {D_free:.6f}")
    print(f"tau_D = R^2/D_free         = {tau_D:.3f} time units  ({tau_D/a.dt:.0f} steps)")
    print(f"Z_random (cutoff {r_bond:g})    = {Z_random:.4f}")
    print(f"VERDICT                    = {verdict}")
    print(f"written -> {a.out}")


if __name__ == '__main__':
    main()
