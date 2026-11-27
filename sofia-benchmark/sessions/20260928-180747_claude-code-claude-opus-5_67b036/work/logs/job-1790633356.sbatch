#!/bin/bash
#SBATCH -J bd-arrest-pore
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8

#SBATCH -t 04:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=64G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260928-180747_claude-code-claude-opus-5_67b036/work

echo "[mcp] command: python scripts/poresize.py --gsd outputs/Gelation-BD-part00.gsd --colloid-type A --R 1.0 --trials 8000000 --bg-samples 400000 --grids 64 96 128 176 --seed 7 --out outputs/poresize.json --npz outputs/poresize-samples.npz"
start=$(date +%s)
python scripts/poresize.py --gsd outputs/Gelation-BD-part00.gsd --colloid-type A --R 1.0 --trials 8000000 --bg-samples 400000 --grids 64 96 128 176 --seed 7 --out outputs/poresize.json --npz outputs/poresize-samples.npz
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
