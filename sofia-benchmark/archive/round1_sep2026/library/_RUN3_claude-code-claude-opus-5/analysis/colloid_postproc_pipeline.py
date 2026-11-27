#!/usr/bin/env python
"""
Full post-processing pipeline for a BD colloid gelation run, in the order
postprocessing_catalog() asks for:

  preflight -> gsd_health -> log_analysis -> msd -> structure
            -> percolation-test validation (our own addition: the percolation
               claim is load-bearing, so the test is checked against known
               synthetic cases and an independent implementation before it is
               believed)
            -> verdict (1st pass, so the figures can carry it in their titles)
            -> figures -> ovito_render -> verdict (final, unchanged inputs)

MUST be run with the post-processing venv, which is the only one with freud and
ovito (the HOOMD env has neither):

  /projects/props/Narges/software/postproc-venv/bin/python \
      scripts/run_postprocessing.py

MUST be submitted through submit_job, not run on the login node: the OVITO
Tachyon render is heavy enough that the login-node watchdog SIGKILLs it (137),
and when piped the kill is masked as a silent success with no PNG.

Run it from the session work directory. Every step is a separate script so a
single failure can be re-run on its own.
"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(script, *cli):
    cmd = [sys.executable, os.path.join(HERE, script)] + [str(c) for c in cli]
    print('\n$ ' + ' '.join(cmd), flush=True)
    env = dict(os.environ)
    env['PYTHONPATH'] = HERE + os.pathsep + env.get('PYTHONPATH', '')
    r = subprocess.run(cmd, env=env)
    if r.returncode != 0:
        raise SystemExit(f'FAILED: {script} (exit {r.returncode})')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--gel', default='Gelation-BD.gsd')
    ap.add_argument('--eq', default='Equilibrium-BD.gsd')
    ap.add_argument('--gel-steps', type=int, default=6_000_000)
    ap.add_argument('--eq-steps', type=int, default=2_000_000)
    ap.add_argument('--period', type=int, default=5000)
    ap.add_argument('--eq-skip', type=int, default=200_000)
    ap.add_argument('--n-samples', type=int, default=100)
    ap.add_argument('--skip-render', action='store_true')
    ap.add_argument('--only', default='',
                    help='comma-separated step numbers to run, e.g. "6,7,8"')
    args = ap.parse_args()

    only = {s.strip() for s in args.only.split(',') if s.strip()}

    def want(n):
        return (not only) or (str(n) in only)

    os.makedirs('outputs', exist_ok=True)
    os.makedirs('figures', exist_ok=True)

    if want(1):
        print('########## 1. preflight ##########')
        run('preflight.py', '--N', 500, '--R', 1, '--phi', 0.10, '--kT', 0.1,
            '--D0_kT', 20, '--kappa', 30, '--r_c', 1.0, '--dt', 0.001,
            '--f_contact', 100, '--gel_steps', args.gel_steps)

    if want(2):
        print('\n########## 2. gsd_health ##########')
        run('an_gsd_health.py', '--gsd', args.eq, '--period', args.period,
            '--steps', args.eq_steps, '--label', 'equilibrium',
            '--out', 'outputs/gsd_health_equilibrium.json')
        run('an_gsd_health.py', '--gsd', args.gel, '--period', args.period,
            '--steps', args.gel_steps, '--label', 'gel',
            '--out', 'outputs/gsd_health_gel.json')

    if want(3):
        print('\n########## 3. log_analysis ##########')
        run('an_log.py', '--gsd', args.eq, '--kT', 0.1, '--N', 500,
            '--label', 'equilibrium', '--out', 'outputs/log_equilibrium.json')
        run('an_log.py', '--gsd', args.gel, '--kT', 0.1, '--N', 500,
            '--label', 'gel', '--out', 'outputs/log_gel.json')

    if want(4):
        print('\n########## 4. msd ##########')
        run('an_msd.py', '--gel', args.gel, '--eq', args.eq, '--dt', 0.001,
            '--kT', 0.1, '--R', 1, '--eq-skip-steps', args.eq_skip,
            '--out', 'outputs/msd.json')

    if want(5):
        print('\n########## 5. structure ##########')
        run('an_structure.py', '--gsd', args.eq, '--R', 1, '--bond-gap', 0.1,
            '--label', 'equilibrium', '--n-samples', args.n_samples,
            '--start-step', args.eq_skip,
            '--out', 'outputs/structure_equilibrium.json')
        run('an_structure.py', '--gsd', args.gel, '--R', 1, '--bond-gap', 0.1,
            '--label', 'gel', '--n-samples', args.n_samples,
            '--out', 'outputs/structure_gel.json')

    if want(6):
        print('\n########## 6. percolation-test validation ##########')
        run('an_validate_percolation.py', '--gel', args.gel, '--eq', args.eq,
            '--R', 1, '--bond-gap', 0.1, '--n-frames', 6,
            '--out', 'outputs/structure_validation.json')

    if want(7):
        print('\n########## 7. verdict (first pass) ##########')
        run('an_verdict.py', '--out', 'outputs/verdict.json')

    if want(8):
        print('\n########## 8. figures ##########')
        run('an_figures.py', '--kT', 0.1, '--dt', 0.001, '--figdir', 'figures')

    if want(9) and not args.skip_render:
        print('\n########## 9. ovito_render ##########')
        run('an_render.py', '--gsd', args.gel, '--frame', -1, '--R', 1,
            '--label', 'gel', '--out', 'figures/fig_render.png',
            '--meta-out', 'outputs/ovito_render.json')
        run('an_render.py', '--gsd', args.eq, '--frame', -1, '--R', 1,
            '--label', 'equilibrium',
            '--out', 'figures/render_equilibrium_4views.png',
            '--meta-out', 'outputs/ovito_render_equilibrium.json')

    print('\n########## done ##########')
    for f in sorted(os.listdir('figures')):
        print('figures/' + f)


if __name__ == '__main__':
    main()
