#!/bin/bash
#SBATCH -J dpd-an3
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2

#SBATCH -t 00:30:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261008-150611_claude-code-claude-opus-5_821e85/work

echo "[mcp] command: python scripts/analyse_all.py --out outputs/analysis.json > outputs/analysis.txt 2>&1; echo "A=$?"; python scripts/verdict.py --analysis outputs/analysis.json --out outputs/verdict.json > outputs/verdict.txt 2>&1; echo "V=$?"; sed -n '/^size_study/,/^long_study/p' outputs/analysis.txt | head -80; echo "=== verdict:"; sed -n '/^VERDICT/,$p' outputs/verdict.txt | head -50"
start=$(date +%s)
python scripts/analyse_all.py --out outputs/analysis.json > outputs/analysis.txt 2>&1; echo "A=$?"; python scripts/verdict.py --analysis outputs/analysis.json --out outputs/verdict.json > outputs/verdict.txt 2>&1; echo "V=$?"; sed -n '/^size_study/,/^long_study/p' outputs/analysis.txt | head -80; echo "=== verdict:"; sed -n '/^VERDICT/,$p' outputs/verdict.txt | head -50
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
