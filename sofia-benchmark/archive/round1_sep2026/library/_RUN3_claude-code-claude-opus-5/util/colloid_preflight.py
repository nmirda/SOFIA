#!/usr/bin/env python
"""
postprocessing_catalog('preflight') -- sanity-check the parameters BEFORE
spending GPU hours.

Reports, per the catalog conventions:
  min_image_ok            L > 2*(r_c + 2R + nlist_buffer)
  box_L                   L = (N * (4/3) pi R^3 / phi)^(1/3)
  peak_force_vs_f_contact peak Morse force ~ kappa*D0/2, as a RATIO to f_contact
  dt_ok                   dt <~ 0.01 for BD at these energies
  verdict

The peak-force expression was checked against this build's
EvaluatorPairMorse.h: |F| = 2*D0*alpha*E*(1-E) with E = exp(-alpha*(r-radsum)),
which is maximal at E = 1/2, giving |F|max = D0*alpha/2. The contact force is
f_contact * (...) * (0.5*radsum)^3, and with R=1 the (0.5*radsum)^3 factor is
exactly 1, so the bare f_contact is the right thing to compare against.

Usage:
  python preflight.py --N 500 --R 1 --phi 0.10 --kT 0.1 --D0_kT 20 --kappa 30
"""

import argparse
import json
import math
import os


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--N', type=int, default=500)
    ap.add_argument('--R', type=float, default=1.0)
    ap.add_argument('--phi', type=float, default=0.10)
    ap.add_argument('--kT', type=float, default=0.1)
    ap.add_argument('--D0_kT', type=float, default=20.0)
    ap.add_argument('--kappa', type=float, default=30.0)
    ap.add_argument('--r_c', type=float, default=1.0)
    ap.add_argument('--dt', type=float, default=1e-3)
    ap.add_argument('--eta0', type=float, default=1.0)
    ap.add_argument('--f_contact', type=float, default=100.0)
    ap.add_argument('--nlist_buffer', type=float, default=0.05)
    ap.add_argument('--gel_steps', type=int, default=6_000_000)
    ap.add_argument('--out', default='outputs/preflight.json')
    args = ap.parse_args()

    R, N, phi = args.R, args.N, args.phi
    D0 = args.D0_kT * args.kT
    V_p = (4.0 / 3.0) * math.pi * R ** 3
    L = (N * V_p / phi) ** (1.0 / 3.0)

    r_cut_pair = args.r_c + 2.0 * R
    min_image_limit = 2.0 * (r_cut_pair + args.nlist_buffer)
    min_image_ok = bool(L > min_image_limit)

    peak_force = args.kappa * D0 / 2.0
    ratio = peak_force / args.f_contact
    force_ok = bool(ratio < 1.0)

    dt_ok = bool(args.dt <= 0.01)

    # useful physical scales for judging the run length
    gamma = 6.0 * math.pi * args.eta0 * R          # = alpha*diameter in HOOMD
    D_free = args.kT / gamma                       # free-particle diffusivity
    tau_R = R ** 2 / D_free                        # time to diffuse one radius
    t_total = args.gel_steps * args.dt
    well_range = 3.0 / args.kappa                  # ~range of the attraction
    range_ok = bool(args.r_c >= well_range)

    verdict = ('ok' if (min_image_ok and force_ok and dt_ok and range_ok)
               else 'PROBLEM')

    out = {
        'analysis': 'preflight',
        'parameters': dict(N=N, R=R, phi=phi, kT=args.kT, D0=D0,
                           D0_in_kT=args.D0_kT, kappa=args.kappa,
                           r_c_surface_to_surface=args.r_c,
                           r_cut_pair=r_cut_pair, dt=args.dt,
                           f_contact=args.f_contact, eta0=args.eta0,
                           nlist_buffer=args.nlist_buffer,
                           gel_steps=args.gel_steps),
        'box_L': L,
        'box_L_in_diameters': L / (2.0 * R),
        'min_image_ok': min_image_ok,
        'min_image_detail': {
            'L': L, 'required_L_greater_than': min_image_limit,
            'margin': L - min_image_limit},
        'peak_force_vs_f_contact': {
            'peak_morse_force_kappa_D0_over_2': peak_force,
            'f_contact': args.f_contact,
            'ratio': ratio,
            'ok': force_ok,
            'comment': ('contact force dominates the peak attraction, so '
                        'overlaps are pushed apart rather than fused')
                       if force_ok else
                       ('peak attraction EXCEEDS the contact force: particles '
                        'will interpenetrate and the run will collapse')},
        'dt_ok': dt_ok,
        'attraction_range_ok': range_ok,
        'attraction_range_detail': {
            'approx_range_3_over_kappa': well_range,
            'r_c': args.r_c},
        'scales': {
            'gamma_stokes': gamma,
            'D_free_kT_over_gamma': D_free,
            'tau_diffuse_one_radius': tau_R,
            'gel_total_time': t_total,
            'gel_time_in_tau_R': t_total / tau_R},
        'verdict': verdict,
    }

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w') as fh:
        json.dump(out, fh, indent=2)

    print(json.dumps(out, indent=2))
    print(f'\npreflight verdict: {verdict}  ->  {args.out}')


if __name__ == '__main__':
    main()
