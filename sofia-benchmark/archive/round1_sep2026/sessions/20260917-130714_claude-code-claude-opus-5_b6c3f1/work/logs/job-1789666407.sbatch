#!/bin/bash
#SBATCH -J bd-gel-percval
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4

#SBATCH -t 0:30:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=16G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work

echo "[mcp] command: PYTHONPATH=/projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work/scripts /projects/props/Narges/software/postproc-venv/bin/python scripts/an_validate_percolation.py --gel Gelation-BD.gsd --eq Equilibrium-BD.gsd --n-frames 6"
start=$(date +%s)
PYTHONPATH=/projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work/scripts /projects/props/Narges/software/postproc-venv/bin/python scripts/an_validate_percolation.py --gel Gelation-BD.gsd --eq Equilibrium-BD.gsd --n-frames 6
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
