#!/usr/bin/env python
"""Attraction-off (D0 = 0) DPD equilibration with explicit solvent.

Purpose, per postprocessing_catalog("equilibration"):
  * clear the colloid-colloid overlaps that random placement left behind
  * give the gelation run an initial condition that a criterion certified,
    rather than a guessed step count
  * provide the baseline trajectory that the gel MSD and structure are
    compared against

The DPD thermostat is carried by the pair potential itself (DPDMorse contains
the dissipative and random forces), so the integration method is plain NVE --
hoomd.md.methods.ConstantVolume with NO thermostat.  This is the difference
from the BD task, which used md.methods.Brownian.

Thermodynamic quantities are logged HERE, at write time; they cannot be added
afterwards.  Two ThermodynamicQuantities computes are logged: one over all
particles (dominated by the 56548 solvent beads) and one over the colloids
only, because the colloid kinetic temperature is the one that says whether the
colloids are actually thermalised.

Usage:
  python scripts/sim-eq-DPD.py --input outputs/init-DPD.gsd \
      --out outputs/Equilibrium-DPD.gsd --steps 200000 --period 2000
"""
import argparse
import csv
import json
import os
import sys
import time

import numpy as np
import hoomd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dpd_forcefield import build_dpdmorse, describe          # noqa: E402
from colloid_analysis import frame_structure                 # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='outputs/init-DPD.gsd')
    p.add_argument('--out', default='outputs/Equilibrium-DPD.gsd')
    p.add_argument('--csv', default='outputs/eq-live.csv')
    p.add_argument('--runinfo', default='outputs/eq-runinfo.json')
    p.add_argument('--steps', type=int, default=200000)
    p.add_argument('--period', type=int, default=2000)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0-kT', type=float, default=0.0)
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--r-c', type=float, default=1.0)
    p.add_argument('--f-contact', type=float, default=100.0)
    p.add_argument('--gamma', type=float, default=4.5)
    p.add_argument('--eta0', type=float, default=0.3)
    p.add_argument('--nlist-buffer', type=float, default=0.05)
    p.add_argument('--nlist', default='tree', choices=['tree', 'cell'])
    p.add_argument('--seed', type=int, default=50)
    p.add_argument('--device', default='gpu', choices=['gpu', 'cpu'])
    a = p.parse_args()

    if os.path.exists(a.out):
        print(f'{a.out} already exists -- refusing to overwrite.')
        return 0

    dev = hoomd.device.GPU() if a.device == 'gpu' else hoomd.device.CPU()
    sim = hoomd.Simulation(device=dev, seed=a.seed)
    sim.timestep = 0                      # must precede create_state_from_gsd
    sim.create_state_from_gsd(filename=a.input)

    all_ = hoomd.filter.Type(['A', 'B'])
    colloids = hoomd.filter.Type(['B'])
    solvent = hoomd.filter.Type(['A'])

    sim.state.thermalize_particle_momenta(filter=all_, kT=a.kT)

    nl = (hoomd.md.nlist.Tree(buffer=a.nlist_buffer) if a.nlist == 'tree'
          else hoomd.md.nlist.Cell(buffer=a.nlist_buffer))

    D0 = a.D0_kT * a.kT
    force = build_dpdmorse(nl, kT=a.kT, R_C=a.R, r_c=a.r_c, kappa=a.kappa,
                           D0=D0, f_contact=a.f_contact, gamma=a.gamma,
                           eta0=a.eta0)
    print(describe(force), flush=True)

    nve = hoomd.md.methods.ConstantVolume(filter=all_, thermostat=None)
    sim.operations.integrator = hoomd.md.Integrator(dt=a.dt, forces=[force],
                                                    methods=[nve])

    thermo_all = hoomd.md.compute.ThermodynamicQuantities(filter=all_)
    thermo_col = hoomd.md.compute.ThermodynamicQuantities(filter=colloids)
    thermo_sol = hoomd.md.compute.ThermodynamicQuantities(filter=solvent)
    sim.operations.computes.extend([thermo_all, thermo_col, thermo_sol])

    logger = hoomd.logging.Logger()
    logger.add(thermo_all, quantities=['kinetic_temperature', 'potential_energy',
                                       'kinetic_energy', 'pressure',
                                       'pressure_tensor'], user_name='all')
    logger.add(thermo_col, quantities=['kinetic_temperature', 'kinetic_energy'],
               user_name='colloid')
    logger.add(thermo_sol, quantities=['kinetic_temperature', 'kinetic_energy'],
               user_name='solvent')
    logger.add(sim, quantities=['tps'])

    gsd_writer = hoomd.write.GSD(trigger=hoomd.trigger.Periodic(a.period),
                                 filename=a.out, filter=all_, mode='wb',
                                 dynamic=['property', 'momentum'])
    gsd_writer.write_diameter = True
    gsd_writer.logger = logger
    sim.operations.writers.append(gsd_writer)

    # ---- live monitoring on the COLLOIDS only -------------------------------
    snap0 = sim.state.get_snapshot()
    tid = np.array(snap0.particles.typeid)
    cmask = tid == 1
    L = np.array(sim.state.box.L, dtype=float)
    print(f'N_total={len(tid)}  N_colloid={int(cmask.sum())}  '
          f'N_solvent={int((~cmask).sum())}  L={L}', flush=True)

    fcsv = open(a.csv, 'w', newline='')
    w = csv.writer(fcsv)
    w.writerow(['step', 'n_overlapping_pairs', 'max_interpenetration',
                'n_clusters', 'largest_cluster_fraction', 'mean_coordination',
                'kT_all', 'kT_colloid', 'kT_solvent', 'potential_energy',
                'pressure', 'tps', 'elapsed_s'])

    t0 = time.time()
    n_chunks = a.steps // a.period
    diverged = None
    sim.run(0)                               # instantiate loggables
    for c in range(n_chunks):
        sim.run(a.period, write_at_start=(c == 0))
        snap = sim.state.get_snapshot()
        pos = np.array(snap.particles.position)[cmask]
        if not np.isfinite(pos).all():
            diverged = f'non-finite colloid positions at step {sim.timestep}'
            break
        st = frame_structure(pos, L, R=a.R, bond_gap=0.1, overlap_tol=0.01)
        kT_all = float(thermo_all.kinetic_temperature)
        kT_col = float(thermo_col.kinetic_temperature)
        kT_sol = float(thermo_sol.kinetic_temperature)
        w.writerow([sim.timestep, st['n_overlapping_pairs'],
                    f"{st['max_interpenetration']:.5f}", st['n_clusters'],
                    f"{st['largest_cluster_fraction']:.5f}",
                    f"{st['mean_coordination']:.5f}",
                    f'{kT_all:.6f}', f'{kT_col:.6f}', f'{kT_sol:.6f}',
                    f'{float(thermo_all.potential_energy):.6f}',
                    f'{float(thermo_all.pressure):.6f}',
                    f'{float(sim.tps):.1f}', f'{time.time() - t0:.1f}'])
        fcsv.flush()
        if kT_all > 10.0 * a.kT:
            diverged = f'kinetic temperature runaway ({kT_all}) at step {sim.timestep}'
            break
        if st['max_interpenetration'] > 1.0:
            diverged = (f"serious interpenetration {st['max_interpenetration']:.3f} "
                        f'at step {sim.timestep}')
            break
        if c % 10 == 0 or c == n_chunks - 1:
            print(f"step {sim.timestep:>9d}  overlaps={st['n_overlapping_pairs']:>4d} "
                  f"lccf={st['largest_cluster_fraction']:.3f} "
                  f"Z={st['mean_coordination']:.3f}  kT(all)={kT_all:.4f} "
                  f'kT(col)={kT_col:.4f}  tps={float(sim.tps):.0f}', flush=True)
    fcsv.close()

    info = {
        'stage': 'equilibration',
        'input': a.input, 'out': a.out,
        'steps_requested': a.steps, 'steps_done': int(sim.timestep),
        'period': a.period, 'dt': a.dt, 'kT': a.kT,
        'D0_kT': a.D0_kT, 'kappa': a.kappa, 'r_c': a.r_c,
        'f_contact': a.f_contact, 'gamma': a.gamma, 'eta0': a.eta0,
        'nlist': a.nlist, 'nlist_buffer': a.nlist_buffer,
        'seed': a.seed, 'device': a.device,
        'N_total': int(len(tid)), 'N_colloid': int(cmask.sum()),
        'N_solvent': int((~cmask).sum()), 'box_L': L.tolist(),
        'wall_seconds': time.time() - t0,
        'tps_mean': a.steps / max(time.time() - t0, 1e-9),
        'diverged': diverged,
        'status': 'diverged' if diverged else 'completed',
    }
    with open(a.runinfo, 'w') as f:
        json.dump(info, f, indent=2)
    print(json.dumps(info, indent=2), flush=True)
    return 1 if diverged else 0


if __name__ == '__main__':
    sys.exit(main())
