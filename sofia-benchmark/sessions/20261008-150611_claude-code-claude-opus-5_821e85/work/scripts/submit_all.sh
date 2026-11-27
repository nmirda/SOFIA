#!/usr/bin/env bash
# Not submitted directly -- this file records the exact command line of every
# job in the run, in the order submitted, so the whole campaign is reproducible.
#
#   job A (prebuild + sweep shard 0):
#     python scripts/prebuild_equil.py && \
#     python scripts/run_sweep.py --spec specs/sweep_0.json --outdir outputs/sweep --results outputs/sweep_res_0.json
#
#   jobs B..H (sweep shards 1..7), each:
#     python scripts/wait_for_equil.py --spec specs/sweep_K.json && \
#     python scripts/run_sweep.py --spec specs/sweep_K.json --outdir outputs/sweep --results outputs/sweep_res_K.json
#
#   timestep study:
#     python scripts/wait_for_equil.py --spec specs/dt.json && \
#     python scripts/run_sweep.py --spec specs/dt.json --outdir outputs/dtstudy --results outputs/dt_results.json
#
#   finite-size study (3 shards):
#     python scripts/wait_for_equil.py --spec specs/size_K.json && \
#     python scripts/run_sweep.py --spec specs/size_K.json --outdir outputs/size --results outputs/size_res_K.json
#
#   DPDMorse vs stock DPD:
#     python scripts/wait_for_equil.py --spec specs/pair.json && \
#     python scripts/run_sweep.py --spec specs/pair.json --outdir outputs/pairx --results outputs/pair_results.json
#
#   10x-long runs (2 shards):
#     python scripts/wait_for_equil.py --spec specs/long_K.json && \
#     python scripts/run_sweep.py --spec specs/long_K.json --outdir outputs/long --results outputs/long_res_K.json
#
#   equilibration-protocol check:
#     python scripts/wait_for_equil.py --spec specs/equilcheck.json && \
#     python scripts/run_sweep.py --spec specs/equilcheck.json --outdir outputs/equilcheck --results outputs/equilcheck_results.json
echo "see comments"
