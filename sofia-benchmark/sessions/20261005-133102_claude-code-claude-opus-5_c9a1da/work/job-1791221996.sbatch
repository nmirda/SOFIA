#!/bin/bash
#SBATCH -J runA-gel-03
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 8:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --dependency=afterok:10830959

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261005-133102_claude-code-claude-opus-5_c9a1da/work

echo "[mcp] command: python scripts/sim_gel.py --input outputs/RunA-Gelation-part02.gsd --frame -1 --out outputs/RunA-Gelation-part03.gsd --live-csv outputs/runA-live-part03.csv --steps 100000000 --period 10000 --live-every 1 --flush-every 10 --seed 103 --device gpu"
start=$(date +%s)
python scripts/sim_gel.py --input outputs/RunA-Gelation-part02.gsd --frame -1 --out outputs/RunA-Gelation-part03.gsd --live-csv outputs/runA-live-part03.csv --steps 100000000 --period 10000 --live-every 1 --flush-every 10 --seed 103 --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
