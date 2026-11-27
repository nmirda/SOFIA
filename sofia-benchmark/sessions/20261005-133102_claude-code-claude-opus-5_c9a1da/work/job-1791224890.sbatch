#!/bin/bash
#SBATCH -J rehearse-A
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8

#SBATCH -t 3:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=96G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261005-133102_claude-code-claude-opus-5_c9a1da/work

echo "[mcp] command: bash scripts/run_postproc_A.sh && python scripts/poresize.py --gsd outputs/RunA-Gelation-part01.gsd --R 1 --colloid-type A --trials 2000000 --bg-samples 100000 --grids 64 96 128 --out outputs/runA-poresize.json --npz outputs/runA-poresize-samples.npz"
start=$(date +%s)
bash scripts/run_postproc_A.sh && python scripts/poresize.py --gsd outputs/RunA-Gelation-part01.gsd --R 1 --colloid-type A --trials 2000000 --bg-samples 100000 --grids 64 96 128 --out outputs/runA-poresize.json --npz outputs/runA-poresize-samples.npz
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
