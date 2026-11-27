#!/bin/bash
#SBATCH -J dpd-init-bench
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 00:40:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work

echo "[mcp] command: python scripts/sim-init-DPD.py --out outputs/init-DPD.gsd --json-out outputs/init-DPD.json && python scripts/sim-eq-DPD.py --out outputs/bench-tree.gsd --csv outputs/bench-tree.csv --runinfo outputs/bench-tree.json --steps 10000 --period 2000 --nlist tree && python scripts/sim-eq-DPD.py --out outputs/bench-cell.gsd --csv outputs/bench-cell.csv --runinfo outputs/bench-cell.json --steps 10000 --period 2000 --nlist cell"
start=$(date +%s)
python scripts/sim-init-DPD.py --out outputs/init-DPD.gsd --json-out outputs/init-DPD.json && python scripts/sim-eq-DPD.py --out outputs/bench-tree.gsd --csv outputs/bench-tree.csv --runinfo outputs/bench-tree.json --steps 10000 --period 2000 --nlist tree && python scripts/sim-eq-DPD.py --out outputs/bench-cell.gsd --csv outputs/bench-cell.csv --runinfo outputs/bench-cell.json --steps 10000 --period 2000 --nlist cell
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
