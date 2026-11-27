#!/usr/bin/env python
"""Pre-submission parameter check for the explicit-solvent DPD colloid run.

Extends the BD preflight (library: colloid_preflight) with everything that is
specific to DPD with an explicit solvent:

  * box edge from N_C, R and phi, and the solvent count that follows from
    rho * (1 - phi) * V     (the template convention)
  * the three type-pair cutoffs, each split into the surface-surface `rcut`
    parameter the evaluator wants and the centre-centre `r_cut` the neighbour
    list wants, so the two can be checked against each other
  * minimum-image headroom against the LARGEST centre-centre cutoff + buffer
  * peak Morse force kappa*D0/2 as a RATIO against f_contact
  * dt stability for DPD: the fastest force in the box is the solvent-solvent
    conservative DPD force, so also report the solvent-scale timescales
  * whether 3/kappa (the physical range of the attraction) fits inside r_c

Usage:
  python scripts/preflight.py --out outputs/preflight.json
"""
import argparse
import json
import math
import os


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--N-colloid', type=int, default=500)
    p.add_argument('--phi', type=float, default=0.10)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--R-solvent', type=float, default=0.5)
    p.add_argument('--rho', type=float, default=3.0)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0-kT', type=float, default=20.0)
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--r-c', type=float, default=1.0)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--f-contact', type=float, default=100.0)
    p.add_argument('--gamma', type=float, default=4.5)
    p.add_argument('--eta0', type=float, default=0.3)
    p.add_argument('--A0-factor', type=float, default=25.0)
    p.add_argument('--nlist-buffer', type=float, default=0.05)
    p.add_argument('--out', default='outputs/preflight.json')
    a = p.parse_args()

    V_c1 = (4.0 / 3.0) * math.pi * a.R ** 3
    V_colloids = a.N_colloid * V_c1
    V_total = V_colloids / a.phi
    L = V_total ** (1.0 / 3.0)

    N_solvent = math.floor(a.rho * (1.0 - a.phi) * V_total)
    N_total = N_solvent + a.N_colloid
    m_solvent = 1.0
    m_colloid = V_c1 * a.rho

    D0 = a.D0_kT * a.kT

    # --- the three type pairs -------------------------------------------------
    # type 0 = 'A' = solvent.  The evaluator HARD-CODES typeid 0 as the solvent
    # and subtracts 0.5 from radsum for it, so the solvent radius that the force
    # sees is 0 and R_solvent MUST be 0.5 in the initial configuration.
    r_cut_sc = (a.r_c ** 3 + a.R ** 3) ** (1.0 / 3.0)
    pairs = {
        'A-A': {'radsum_effective': 0.0,
                'rcut_surface_surface': a.r_c,
                'r_cut_centre_centre': a.r_c,
                'A0': a.A0_factor * a.kT / a.r_c},
        'A-B': {'radsum_effective': a.R,
                'rcut_surface_surface': r_cut_sc - a.R,
                'r_cut_centre_centre': r_cut_sc,
                'A0': a.A0_factor * a.kT / r_cut_sc},
        'B-B': {'radsum_effective': 2.0 * a.R,
                'rcut_surface_surface': a.r_c,
                'r_cut_centre_centre': a.r_c + 2.0 * a.R,
                'A0_equilibration': a.A0_factor * a.kT / a.r_c,
                'A0_gelation': 0.0},
    }
    for k, v in pairs.items():
        v['consistent'] = bool(abs(v['radsum_effective'] + v['rcut_surface_surface']
                                   - v['r_cut_centre_centre']) < 1e-12)

    r_cut_max = max(v['r_cut_centre_centre'] for v in pairs.values())
    min_image_need = 2.0 * (r_cut_max + a.nlist_buffer)
    min_image_ok = bool(L > min_image_need)

    peak_morse_force = a.kappa * D0 / 2.0
    force_ratio = peak_morse_force / a.f_contact

    # dt stability: compare against the fastest oscillation in the box.
    # solvent: soft conservative force, stiffness ~ A0/r_c, mass 1
    k_solv = pairs['A-A']['A0'] / a.r_c
    tau_solv = 2.0 * math.pi * math.sqrt(m_solvent / k_solv)
    # colloid pair in the Morse well: k = 2*D0*kappa^2, reduced mass m_C/2
    k_morse = 2.0 * D0 * a.kappa ** 2
    tau_morse = 2.0 * math.pi * math.sqrt((m_colloid / 2.0) / k_morse)
    dt_ok = bool(a.dt <= 0.01 and a.dt < tau_morse / 20.0 and a.dt < tau_solv / 20.0)

    v_thermal_solvent = math.sqrt(3.0 * a.kT / m_solvent)
    v_thermal_colloid = math.sqrt(3.0 * a.kT / m_colloid)

    range_att = 3.0 / a.kappa
    range_fits = bool(range_att <= a.r_c)

    # bond / coordination expectations (colloids only)
    r_bond = 2.0 * a.R + 0.1
    n_dens_colloid = a.N_colloid / L ** 3
    Z_random = n_dens_colloid * (4.0 / 3.0) * math.pi * r_bond ** 3

    # solvent free path / collision scale
    n_neigh_solvent = a.rho * (4.0 / 3.0) * math.pi * a.r_c ** 3

    problems = []
    if not min_image_ok:
        problems.append('box too small for the largest cutoff (minimum image)')
    if force_ratio > 1.0:
        problems.append('peak Morse force exceeds f_contact -> interpenetration risk')
    if not dt_ok:
        problems.append('dt too large for the stiffest interaction')
    if not range_fits:
        problems.append('3/kappa does not fit inside r_c')
    for k, v in pairs.items():
        if not v['consistent']:
            problems.append(f'{k}: rcut + radsum != r_cut')

    out = {
        'inputs': vars(a),
        'box_L': L,
        'box_L_in_colloid_diameters': L / (2.0 * a.R),
        'V_total': V_total,
        'N_colloid': a.N_colloid,
        'N_solvent': N_solvent,
        'N_total': N_total,
        'phi_colloid': V_colloids / V_total,
        'solvent_number_density_in_free_volume': N_solvent / ((1.0 - a.phi) * V_total),
        'solvent_number_density_overall': N_solvent / V_total,
        'm_solvent': m_solvent,
        'm_colloid': m_colloid,
        'D0_energy': D0,
        'pairs': pairs,
        'r_cut_max_centre_centre': r_cut_max,
        'min_image_need': min_image_need,
        'min_image_ok': min_image_ok,
        'peak_morse_force': peak_morse_force,
        'f_contact': a.f_contact,
        'peak_force_vs_f_contact': force_ratio,
        'tau_solvent_soft': tau_solv,
        'tau_morse_well': tau_morse,
        'dt': a.dt,
        'dt_ok': dt_ok,
        'dt_over_tau_morse': a.dt / tau_morse,
        'dt_over_tau_solvent': a.dt / tau_solv,
        'v_thermal_solvent': v_thermal_solvent,
        'v_thermal_colloid': v_thermal_colloid,
        'solvent_displacement_per_step_thermal': v_thermal_solvent * a.dt,
        'attraction_range_3_over_kappa': range_att,
        'attraction_range_fits_in_rc': range_fits,
        'bond_cutoff_contact_gap': r_bond,
        'colloid_number_density': n_dens_colloid,
        'Z_random_expectation_colloids': Z_random,
        'solvent_neighbours_within_rc': n_neigh_solvent,
        'estimated_pair_interactions_per_step': 0.5 * N_total * n_neigh_solvent,
        'problems': problems,
        'verdict': 'OK' if not problems else 'PROBLEMS',
    }

    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    with open(a.out, 'w') as f:
        json.dump(out, f, indent=2)

    print('================ DPD preflight ================')
    print(f'  box L                         {L:.4f}  ({L / (2 * a.R):.2f} colloid diameters)')
    print(f'  N colloid / solvent / total   {a.N_colloid} / {N_solvent} / {N_total}')
    print(f'  phi_colloid                   {V_colloids / V_total:.6f}')
    print(f'  m_solvent / m_colloid         {m_solvent:.4f} / {m_colloid:.5f}')
    print('  --- type pairs (rcut = surface-surface param, r_cut = centre-centre nlist) ---')
    for k, v in pairs.items():
        print(f'   {k}: radsum={v["radsum_effective"]:.6f}  rcut={v["rcut_surface_surface"]:.6f}'
              f'  r_cut={v["r_cut_centre_centre"]:.6f}  consistent={v["consistent"]}')
    print(f'  min image need / L            {min_image_need:.3f} / {L:.3f}   ok={min_image_ok}')
    print(f'  D0                            {D0} ({a.D0_kT} kT)')
    print(f'  peak Morse force              {peak_morse_force:.3f}')
    print(f'  f_contact                     {a.f_contact:.3f}')
    print(f'  peak_force_vs_f_contact       {force_ratio:.3f}')
    print(f'  dt                            {a.dt}   ok={dt_ok}')
    print(f'    dt / tau_morse_well         {a.dt / tau_morse:.4f}')
    print(f'    dt / tau_solvent_soft       {a.dt / tau_solv:.4f}')
    print(f'  3/kappa inside r_c            {range_att:.4f} <= {a.r_c}  -> {range_fits}')
    print(f'  bond cutoff (contact gap)     {r_bond}')
    print(f'  Z_random (colloids)           {Z_random:.4f}')
    print(f'  solvent neighbours < r_c      {n_neigh_solvent:.2f}')
    print(f'  VERDICT                       {out["verdict"]}  {problems}')
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
