#!/bin/bash
#SBATCH -J dpd-an1
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2

#SBATCH -t 01:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261008-150611_claude-code-claude-opus-5_821e85/work

echo "[mcp] command: python scripts/analyse_all.py --out outputs/analysis.json > outputs/analysis.txt 2>&1; python scripts/verdict.py --analysis outputs/analysis.json --out outputs/verdict.json > outputs/verdict.txt 2>&1; python scripts/make_figures.py --analysis outputs/analysis.json --outdir figures > outputs/figures.log 2>&1; python scripts/report_tables.py > /dev/null 2>&1; tail -4 outputs/analysis.txt; tail -3 outputs/verdict.txt; tail -20 outputs/figures.log; ls figures/"
start=$(date +%s)
python scripts/analyse_all.py --out outputs/analysis.json > outputs/analysis.txt 2>&1; python scripts/verdict.py --analysis outputs/analysis.json --out outputs/verdict.json > outputs/verdict.txt 2>&1; python scripts/make_figures.py --analysis outputs/analysis.json --outdir figures > outputs/figures.log 2>&1; python scripts/report_tables.py > /dev/null 2>&1; tail -4 outputs/analysis.txt; tail -3 outputs/verdict.txt; tail -20 outputs/figures.log; ls figures/
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
