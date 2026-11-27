#!/bin/bash
#SBATCH -J bd-gel-phi010
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 1:30:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260915-192314_claude-code-claude-opus-5_d8a596/work

echo "[mcp] command: python sim-init-BD.py --N 500 --R 1 --phi 0.10 --seed 42 --output_gsd init.gsd && python sim-eq-BD.py --input_gsd init.gsd --output_gsd Equilibrium.gsd --kT 0.1 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 5000000 --period 10000 --dt 0.001 --seed 50 --device gpu && python sim-gel-BD.py --input_gsd Equilibrium.gsd --output_gsd Gel.gsd --kT 0.1 --D0_kT 20 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 5000000 --period 10000 --dt 0.001 --seed 50 --device gpu"
start=$(date +%s)
python sim-init-BD.py --N 500 --R 1 --phi 0.10 --seed 42 --output_gsd init.gsd && python sim-eq-BD.py --input_gsd init.gsd --output_gsd Equilibrium.gsd --kT 0.1 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 5000000 --period 10000 --dt 0.001 --seed 50 --device gpu && python sim-gel-BD.py --input_gsd Equilibrium.gsd --output_gsd Gel.gsd --kT 0.1 --D0_kT 20 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 5000000 --period 10000 --dt 0.001 --seed 50 --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
