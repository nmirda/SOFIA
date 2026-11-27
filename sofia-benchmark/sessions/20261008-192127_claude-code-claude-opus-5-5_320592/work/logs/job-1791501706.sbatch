#!/bin/bash
#SBATCH -J solv-finish
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1

#SBATCH -t 01:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261008-192127_claude-code-claude-opus-5-5_320592/work

echo "[mcp] command: cd /projects/props/Narges/agent-benchmark/sessions/20261008-150611_claude-code-claude-opus-5_821e85/work && python scripts/check_size_outlier.py > outputs/size_outlier.txt 2>&1; python scripts/converge_analysis.py && python scripts/make_fig_convergence.py && python scripts/build_report.py && ls -la REPORT.md figures/"
start=$(date +%s)
cd /projects/props/Narges/agent-benchmark/sessions/20261008-150611_claude-code-claude-opus-5_821e85/work && python scripts/check_size_outlier.py > outputs/size_outlier.txt 2>&1; python scripts/converge_analysis.py && python scripts/make_fig_convergence.py && python scripts/build_report.py && ls -la REPORT.md figures/
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
