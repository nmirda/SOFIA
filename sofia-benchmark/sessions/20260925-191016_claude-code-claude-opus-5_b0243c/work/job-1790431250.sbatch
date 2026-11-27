#!/bin/bash
#SBATCH -J dpd-gel-p1
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 08:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --dependency=afterany:10625167

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260925-191016_claude-code-claude-opus-5_b0243c/work

echo "[mcp] command: python scripts/sim-gel-DPD.py --steps 60000000 --wall-seconds 26400 --period 10000 --D0-kT 20.0 --kappa 30.0 --f-contact 100.0 --nlist tree --device gpu"
start=$(date +%s)
python scripts/sim-gel-DPD.py --steps 60000000 --wall-seconds 26400 --period 10000 --D0-kT 20.0 --kappa 30.0 --f-contact 100.0 --nlist tree --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
