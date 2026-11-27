#!/bin/bash
#SBATCH -J dpd-eqchk
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1

#SBATCH -t 12:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261008-150611_claude-code-claude-opus-5_821e85/work

echo "[mcp] command: python scripts/wait_for_equil.py --spec specs/equilcheck.json && python scripts/run_sweep.py --spec specs/equilcheck.json --outdir outputs/equilcheck --results outputs/equilcheck_results.json"
start=$(date +%s)
python scripts/wait_for_equil.py --spec specs/equilcheck.json && python scripts/run_sweep.py --spec specs/equilcheck.json --outdir outputs/equilcheck --results outputs/equilcheck_results.json
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
