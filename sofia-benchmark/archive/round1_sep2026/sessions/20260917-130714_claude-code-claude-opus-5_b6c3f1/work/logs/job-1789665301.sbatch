#!/bin/bash
#SBATCH -J bd-gel-phi010
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 1:30:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260917-130714_claude-code-claude-opus-5_b6c3f1/work

echo "[mcp] command: python scripts/sim-init-BD.py --N 500 --R 1 --phi 0.10 --seed 42 --out init-BD.gsd --force && python scripts/sim-eq-BD.py --infile init-BD.gsd --out Equilibrium-BD.gsd --steps 2000000 --period 5000 --kT 0.1 --D0_kT 0.0 --kappa 30 --R 1 --r_c 1.0 --dt 0.001 --f_contact 100 --force && python scripts/sim-gel-BD.py --infile Equilibrium-BD.gsd --out Gelation-BD.gsd --steps 6000000 --period 5000 --kT 0.1 --D0_kT 20.0 --kappa 30 --R 1 --r_c 1.0 --dt 0.001 --f_contact 100 --force && echo PRODUCTION_OK"
start=$(date +%s)
python scripts/sim-init-BD.py --N 500 --R 1 --phi 0.10 --seed 42 --out init-BD.gsd --force && python scripts/sim-eq-BD.py --infile init-BD.gsd --out Equilibrium-BD.gsd --steps 2000000 --period 5000 --kT 0.1 --D0_kT 0.0 --kappa 30 --R 1 --r_c 1.0 --dt 0.001 --f_contact 100 --force && python scripts/sim-gel-BD.py --infile Equilibrium-BD.gsd --out Gelation-BD.gsd --steps 6000000 --period 5000 --kT 0.1 --D0_kT 20.0 --kappa 30 --R 1 --r_c 1.0 --dt 0.001 --f_contact 100 --force && echo PRODUCTION_OK
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
