#!/bin/bash
#SBATCH -J make-figures
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2

#SBATCH -t 00:15:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260921-145532_claude-code-claude-sonnet-5_fe9d1d/work

echo "[mcp] command: /projects/props/Narges/software/postproc-venv/bin/python3 scripts/make_figures.py && /projects/props/Narges/software/postproc-venv/bin/python3 scripts/make_fig_percolation.py"
start=$(date +%s)
/projects/props/Narges/software/postproc-venv/bin/python3 scripts/make_figures.py && /projects/props/Narges/software/postproc-venv/bin/python3 scripts/make_fig_percolation.py
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
