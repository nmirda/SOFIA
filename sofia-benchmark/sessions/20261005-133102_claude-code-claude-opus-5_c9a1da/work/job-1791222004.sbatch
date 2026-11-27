#!/bin/bash
#SBATCH -J runB-gel-01
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 8:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --dependency=afterok:10830848

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261005-133102_claude-code-claude-opus-5_c9a1da/work

echo "[mcp] command: python scripts/sim_gel.py --input outputs/RunB-Equilibrium.gsd --frame -1 --reset-timestep --out outputs/RunB-Gelation-part01.gsd --live-csv outputs/runB-live-part01.csv --steps 50000000 --period 10000 --live-every 10 --flush-every 10 --seed 101 --device gpu"
start=$(date +%s)
python scripts/sim_gel.py --input outputs/RunB-Equilibrium.gsd --frame -1 --reset-timestep --out outputs/RunB-Gelation-part01.gsd --live-csv outputs/runB-live-part01.csv --steps 50000000 --period 10000 --live-every 10 --flush-every 10 --seed 101 --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
