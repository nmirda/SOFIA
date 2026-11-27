#!/bin/bash
#SBATCH -J dpd-gel-analysis
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4

#SBATCH -t 01:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work

echo "[mcp] command: python scripts/run_analysis.py --gsd outputs/Gelation-DPD-part00.gsd --label gel --dt 1e-3 --period 10000 --kT 0.1 --expected-steps 1920000 --out outputs/gel-analysis.json"
start=$(date +%s)
python scripts/run_analysis.py --gsd outputs/Gelation-DPD-part00.gsd --label gel --dt 1e-3 --period 10000 --kT 0.1 --expected-steps 1920000 --out outputs/gel-analysis.json
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
