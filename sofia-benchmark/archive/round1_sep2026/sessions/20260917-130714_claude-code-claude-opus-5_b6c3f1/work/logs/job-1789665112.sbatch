#!/bin/bash
#SBATCH -J bd-gel-smoke
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 0:15:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work

echo "[mcp] command: mkdir -p smoke && cd smoke && python ../scripts/sim-init-BD.py --N 500 --R 1 --phi 0.10 --out init-BD.gsd --force && python ../scripts/sim-eq-BD.py --steps 5000 --period 1000 --force && python ../scripts/sim-gel-BD.py --steps 5000 --period 1000 --force && echo SMOKE_OK"
start=$(date +%s)
mkdir -p smoke && cd smoke && python ../scripts/sim-init-BD.py --N 500 --R 1 --phi 0.10 --out init-BD.gsd --force && python ../scripts/sim-eq-BD.py --steps 5000 --period 1000 --force && python ../scripts/sim-gel-BD.py --steps 5000 --period 1000 --force && echo SMOKE_OK
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
