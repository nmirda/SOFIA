#!/bin/bash
#SBATCH -J bd-arrest-trend
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2

#SBATCH -t 00:15:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=16G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260928-180747_claude-code-claude-opus-5_67b036/work

echo "[mcp] command: python scripts/arrest_trend.py --table outputs/arrest-table.json --threshold 0.35 --out outputs/arrest-trend.json"
start=$(date +%s)
python scripts/arrest_trend.py --table outputs/arrest-table.json --threshold 0.35 --out outputs/arrest-trend.json
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
