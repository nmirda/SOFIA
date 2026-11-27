#!/bin/bash
#SBATCH -J runB-init-eq
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 2:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20261005-133102_claude-code-claude-opus-5_c9a1da/work

echo "[mcp] command: python scripts/sim_init.py --N 3000 --phi 0.10 --R 1 --seed 42 --out outputs/RunB-init.gsd && python scripts/sim_eq.py --input outputs/RunB-init.gsd --frame -1 --stage clear --out outputs/RunB-Equilibrium.gsd --steps 1000000 --period 1000 --reset-timestep --seed 50 --device gpu"
start=$(date +%s)
python scripts/sim_init.py --N 3000 --phi 0.10 --R 1 --seed 42 --out outputs/RunB-init.gsd && python scripts/sim_eq.py --input outputs/RunB-init.gsd --frame -1 --stage clear --out outputs/RunB-Equilibrium.gsd --steps 1000000 --period 1000 --reset-timestep --seed 50 --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
