#!/usr/bin/env python
"""DPD gelation with explicit solvent, run UNTIL the colloid network percolates.

Stopping rule (postprocessing_catalog "structure"): keep going until the
largest colloid cluster winds onto its own periodic image in ALL THREE
directions and has done so for at least 10 consecutive WRITTEN frames.  The
test is evaluated live on the colloid subset of the state, once per write
period, so the run stops when the physics says so rather than at a guessed
step count.

Chaining: the GPU partition kills a job at 8 h, so this script is designed to
be run several times in a row.  Each invocation

  * writes its own part file  (outputs/Gelation-DPD-partNN.gsd)
  * appends to one shared CSV of per-frame live measurements
  * maintains outputs/gel-status.json, which records whether the stopping rule
    has already been met, the list of part files and the last timestep

and exits immediately (status "already_done") if a previous part already
satisfied the rule, hit the global step cap, or diverged.  A chained job
therefore needs no arguments changed: submit the same command N times with
Slurm dependencies.

Divergence: non-finite positions, colloid kinetic temperature runaway, or
serious colloid interpenetration stop the run at once, mark the status
"diverged", and the chain then exits without restarting -- a diverging run is a
result, not something to retry.

The trajectory contains ALL particles, solvent included; the solvent is
filtered out at ANALYSIS time, never at write time.

Usage (first part):
  python scripts/sim-gel-DPD.py --input outputs/Equilibrium-DPD.gsd \
      --input-frame 13 --reset-timestep --steps 60000000 --wall-seconds 26400
Usage (continuation): identical command; it picks up from gel-status.json.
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


def load_status(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return {'done': False, 'reason': None, 'parts': [], 'last_step': None,
            'consecutive_3d_frames': 0, 'diverged': None,
            'first_step_perc': {'1': None, '2': None, '3': None},
            'sustained_3d_start_step': None, 'total_wall_seconds': 0.0}


def save_status(path, st):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(st, f, indent=2)
    os.replace(tmp, path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', default='outputs/Equilibrium-DPD.gsd',
                   help='equilibrium trajectory; only used for the FIRST part')
    p.add_argument('--input-frame', type=int, default=-1,
                   help='frame index in --input that the equilibration '
                        'criterion certified')
    p.add_argument('--reset-timestep', action='store_true',
                   help='start the gelation clock at 0 (first part only)')
    p.add_argument('--out-prefix', default='outputs/Gelation-DPD-part')
    p.add_argument('--status', default='outputs/gel-status.json')
    p.add_argument('--csv', default='outputs/gel-live.csv')
    p.add_argument('--steps', type=int, default=60000000,
                   help='hard cap on TOTAL gelation steps across all parts')
    p.add_argument('--wall-seconds', type=float, default=26400.0,
                   help='stop cleanly before the Slurm wall limit')
    p.add_argument('--period', type=int, default=10000)
    p.add_argument('--sustain-frames', type=int, default=10)
    p.add_argument('--kT', type=float, default=0.1)
    p.add_argument('--D0-kT', type=float, default=20.0)
    p.add_argument('--kappa', type=float, default=30.0)
    p.add_argument('--dt', type=float, default=1e-3)
    p.add_argument('--R', type=float, default=1.0)
    p.add_argument('--r-c', type=float, default=1.0)
    p.add_argument('--f-contact', type=float, default=100.0)
    p.add_argument('--gamma', type=float, default=4.5)
    p.add_argument('--eta0', type=float, default=0.3)
    p.add_argument('--bond-gap', type=float, default=0.1)
    p.add_argument('--nlist-buffer', type=float, default=0.05)
    p.add_argument('--nlist', default='tree', choices=['tree', 'cell'])
    p.add_argument('--seed', type=int, default=51)
    p.add_argument('--device', default='gpu', choices=['gpu', 'cpu'])
    a = p.parse_args()

    st = load_status(a.status)
    if st['done'] or st['diverged']:
        print(json.dumps({'status': 'already_done', **st}, indent=2))
        return 0

    t_job0 = time.time()

    # ---- decide where this part starts --------------------------------------
    if st['parts']:
        src = st['parts'][-1]
        src_frame = -1
        reset = False
        part_index = len(st['parts'])
    else:
        src = a.input
        src_frame = a.input_frame
        reset = a.reset_timestep
        part_index = 0
    out = f'{a.out_prefix}{part_index:02d}.gsd'
    if os.path.exists(out):
        raise SystemExit(f'{out} already exists but is not in the status file; '
                         'refusing to overwrite')

    dev = hoomd.device.GPU() if a.device == 'gpu' else hoomd.device.CPU()
    sim = hoomd.Simulation(device=dev, seed=a.seed + part_index)
    if reset:
        sim.timestep = 0          # must be set BEFORE create_state_from_gsd
    sim.create_state_from_gsd(filename=src, frame=src_frame)
    print(f'part {part_index}: started from {src} frame {src_frame} '
          f'at timestep {sim.timestep}', flush=True)

    all_ = hoomd.filter.Type(['A', 'B'])
    colloids = hoomd.filter.Type(['B'])
    solvent = hoomd.filter.Type(['A'])

    # NO re-thermalisation: velocities carry over from the previous stage/part,
    # as the DPD template does (the DPD thermostat lives in the pair force).

    nl = (hoomd.md.nlist.Tree(buffer=a.nlist_buffer) if a.nlist == 'tree'
          else hoomd.md.nlist.Cell(buffer=a.nlist_buffer))

    D0 = a.D0_kT * a.kT
    force = build_dpdmorse(nl, kT=a.kT, R_C=a.R, r_c=a.r_c, kappa=a.kappa,
                           D0=D0, f_contact=a.f_contact, gamma=a.gamma,
                           eta0=a.eta0, A0_colloid=0.0)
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
                                 filename=out, filter=all_, mode='wb',
                                 dynamic=['property', 'momentum'])
    gsd_writer.write_diameter = True
    gsd_writer.logger = logger
    sim.operations.writers.append(gsd_writer)

    snap0 = sim.state.get_snapshot()
    tid = np.array(snap0.particles.typeid)
    cmask = tid == 1
    L = np.array(sim.state.box.L, dtype=float)
    N_C = int(cmask.sum())
    print(f'N_total={len(tid)}  N_colloid={N_C}  N_solvent={int((~cmask).sum())}  '
          f'L={L}  D0={D0} ({a.D0_kT} kT)  period={a.period}', flush=True)

    new_csv = not os.path.exists(a.csv)
    fcsv = open(a.csv, 'a', newline='')
    w = csv.writer(fcsv)
    if new_csv:
        w.writerow(['part', 'step', 'n_clusters', 'largest_cluster_fraction',
                    'mean_coordination', 'n_perc_dirs', 'perc_x', 'perc_y',
                    'perc_z', 'n_overlapping_pairs', 'max_interpenetration',
                    'kT_all', 'kT_colloid', 'kT_solvent', 'potential_energy',
                    'kinetic_energy', 'pressure', 'tps', 'elapsed_s'])

    start_step = int(sim.timestep)
    consec = int(st.get('consecutive_3d_frames', 0))
    firsts = {int(k): v for k, v in st.get('first_step_perc',
                                           {'1': None, '2': None, '3': None}).items()}
    sustained_start = st.get('sustained_3d_start_step')
    diverged = None
    stop_reason = None
    t0 = time.time()
    chunk_times = []
    first_chunk = True

    while True:
        if int(sim.timestep) >= a.steps:
            stop_reason = 'global_step_cap'
            break
        elapsed = time.time() - t_job0
        budget = (np.mean(chunk_times[-5:]) * 1.5 + 120.0) if chunk_times else 600.0
        if elapsed + budget > a.wall_seconds:
            stop_reason = 'wall_clock'
            break

        tc = time.time()
        # write_at_start only on the very first chunk of the very first part,
        # so the gelation trajectory records its own starting configuration
        sim.run(a.period, write_at_start=(first_chunk and part_index == 0))
        first_chunk = False
        snap = sim.state.get_snapshot()
        chunk_times.append(time.time() - tc)

        pos = np.array(snap.particles.position)[cmask]
        if not np.isfinite(pos).all():
            diverged = f'non-finite colloid positions at step {int(sim.timestep)}'
            break
        s = frame_structure(pos, L, R=a.R, bond_gap=a.bond_gap, overlap_tol=0.01)
        nd = s['n_percolating_directions']
        kT_all = float(thermo_all.kinetic_temperature)
        kT_col = float(thermo_col.kinetic_temperature)
        kT_sol = float(thermo_sol.kinetic_temperature)
        pe = float(thermo_all.potential_energy)
        ke = float(thermo_all.kinetic_energy)
        pr = float(thermo_all.pressure)

        w.writerow([part_index, int(sim.timestep), s['n_clusters'],
                    f"{s['largest_cluster_fraction']:.5f}",
                    f"{s['mean_coordination']:.5f}", nd,
                    int(s['percolates_xyz'][0]), int(s['percolates_xyz'][1]),
                    int(s['percolates_xyz'][2]), s['n_overlapping_pairs'],
                    f"{s['max_interpenetration']:.5f}",
                    f'{kT_all:.6f}', f'{kT_col:.6f}', f'{kT_sol:.6f}',
                    f'{pe:.6f}', f'{ke:.6f}', f'{pr:.6f}',
                    f'{float(sim.tps):.1f}', f'{time.time() - t_job0:.1f}'])
        fcsv.flush()

        for level in (1, 2, 3):
            if nd >= level and firsts.get(level) is None:
                firsts[level] = int(sim.timestep)

        if nd == 3:
            if consec == 0:
                sustained_start = int(sim.timestep)
            consec += 1
        else:
            consec = 0
            sustained_start = None

        if not np.isfinite([kT_all, kT_col, pe]).all():
            diverged = f'non-finite thermodynamics at step {int(sim.timestep)}'
            break
        if kT_col > 10.0 * a.kT:
            diverged = (f'colloid kinetic temperature runaway {kT_col:.4f} '
                        f'at step {int(sim.timestep)}')
            break
        if s['max_interpenetration'] > 1.0:
            diverged = (f"serious colloid interpenetration "
                        f"{s['max_interpenetration']:.3f} at step {int(sim.timestep)}")
            break

        print(f"step {int(sim.timestep):>10d}  nclust={s['n_clusters']:>4d} "
              f"lccf={s['largest_cluster_fraction']:.3f} "
              f"Z={s['mean_coordination']:.3f}  perc={nd}d"
              f"{''.join('xyz'[k] for k in range(3) if s['percolates_xyz'][k])} "
              f"consec={consec}  ov={s['n_overlapping_pairs']} "
              f"kT(col)={kT_col:.4f} PE={pe:.1f} tps={float(sim.tps):.0f}",
              flush=True)

        if consec >= a.sustain_frames:
            stop_reason = 'percolated_3d_sustained'
            break

    fcsv.close()

    st['parts'] = st.get('parts', []) + [out]
    st['last_step'] = int(sim.timestep)
    st['consecutive_3d_frames'] = consec
    st['first_step_perc'] = {str(k): firsts.get(k) for k in (1, 2, 3)}
    st['sustained_3d_start_step'] = sustained_start
    st['diverged'] = diverged
    st['done'] = bool(stop_reason == 'percolated_3d_sustained' or diverged
                      or stop_reason == 'global_step_cap')
    st['reason'] = diverged or stop_reason
    st['total_wall_seconds'] = float(st.get('total_wall_seconds', 0.0)
                                     + (time.time() - t_job0))
    st['params'] = {'dt': a.dt, 'period': a.period, 'kT': a.kT,
                    'D0_kT': a.D0_kT, 'D0': D0, 'kappa': a.kappa,
                    'r_c': a.r_c, 'f_contact': a.f_contact, 'gamma': a.gamma,
                    'eta0': a.eta0, 'bond_gap': a.bond_gap, 'R': a.R,
                    'nlist': a.nlist, 'nlist_buffer': a.nlist_buffer,
                    'sustain_frames': a.sustain_frames, 'global_step_cap': a.steps,
                    'N_total': int(len(tid)), 'N_colloid': N_C,
                    'N_solvent': int((~cmask).sum()), 'box_L': L.tolist()}
    st['steps_this_part'] = int(sim.timestep) - start_step
    st['tps_this_part'] = (st['steps_this_part'] / max(time.time() - t0, 1e-9))
    save_status(a.status, st)

    print(json.dumps(st, indent=2), flush=True)
    return 1 if diverged else 0


if __name__ == '__main__':
    sys.exit(main())
