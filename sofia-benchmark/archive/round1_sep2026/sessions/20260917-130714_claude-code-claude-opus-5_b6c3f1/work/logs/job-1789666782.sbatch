#!/bin/bash
#SBATCH -J bd-gel-verdict-figs
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8

#SBATCH -t 0:40:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=32G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work

echo "[mcp] command: PYTHONPATH=/projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work/scripts /projects/props/Narges/software/postproc-venv/bin/python scripts/run_postprocessing.py --gel Gelation-BD.gsd --eq Equilibrium-BD.gsd --gel-steps 6000000 --eq-steps 2000000 --period 5000 --eq-skip 200000 --n-samples 100 --only 6,7,8,9"
start=$(date +%s)
PYTHONPATH=/projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work/scripts /projects/props/Narges/software/postproc-venv/bin/python scripts/run_postprocessing.py --gel Gelation-BD.gsd --eq Equilibrium-BD.gsd --gel-steps 6000000 --eq-steps 2000000 --period 5000 --eq-skip 200000 --n-samples 100 --only 6,7,8,9
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
