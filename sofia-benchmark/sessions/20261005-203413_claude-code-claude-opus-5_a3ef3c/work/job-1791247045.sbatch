#!/bin/bash
#SBATCH -J final-poresize-A
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8

#SBATCH -t 4:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=48G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261005-203413_claude-code-claude-opus-5_a3ef3c/work

echo "[mcp] command: cd /projects/props/Narges/agent-benchmark/sessions/20261005-133102_claude-code-claude-opus-5_c9a1da/work && python scripts/poresize.py --gsd outputs/RunA-Gelation-part03.gsd --R 1 --colloid-type A --expect-n 500 --trials 8000000 --bg-samples 400000 --grids 64 96 128 176 --out outputs/runA-poresize.json --npz outputs/runA-poresize-samples.npz"
start=$(date +%s)
cd /projects/props/Narges/agent-benchmark/sessions/20261005-133102_claude-code-claude-opus-5_c9a1da/work && python scripts/poresize.py --gsd outputs/RunA-Gelation-part03.gsd --R 1 --colloid-type A --expect-n 500 --trials 8000000 --bg-samples 400000 --grids 64 96 128 176 --out outputs/runA-poresize.json --npz outputs/runA-poresize-samples.npz
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
