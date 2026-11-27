#!/bin/bash
#SBATCH -J gsd-tempd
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
cd /projects/props/Narges/agent-benchmark/sessions/20261001-155732_claude-code-claude-opus-5_fe5148/work

echo "[mcp] command: python scripts/tempdetail.py"
start=$(date +%s)
python scripts/tempdetail.py
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
