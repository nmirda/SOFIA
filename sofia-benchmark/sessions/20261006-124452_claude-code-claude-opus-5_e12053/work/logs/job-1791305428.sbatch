#!/bin/bash
#SBATCH -J finish-runB-figs
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8

#SBATCH -t 20:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=96G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261006-124452_claude-code-claude-opus-5_e12053/work

echo "[mcp] command: bash scripts/run_postproc_B_finish.sh && SKIP_TABLE=1 bash scripts/run_verdicts.sh && bash scripts/run_figures.sh"
start=$(date +%s)
bash scripts/run_postproc_B_finish.sh && SKIP_TABLE=1 bash scripts/run_verdicts.sh && bash scripts/run_figures.sh
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
