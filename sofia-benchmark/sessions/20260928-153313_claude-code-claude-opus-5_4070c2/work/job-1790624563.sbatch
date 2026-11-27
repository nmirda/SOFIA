#!/bin/bash
#SBATCH -J bd-arrest-base
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 04:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260928-153313_claude-code-claude-opus-5_4070c2/work

echo "[mcp] command: python scripts/sim-eq-BD.py --input outputs/Equilibrium-BD.gsd --frame -1 --out outputs/EquilibriumBaseline-BD.gsd --stage baseline --steps 50000000 --period 10000 --kT 0.1 --D0_kT 0 --kappa 30 --dt 1e-3 --R 1.0 --r_c 1.0 --f_contact 100 --reset-timestep --device gpu"
start=$(date +%s)
python scripts/sim-eq-BD.py --input outputs/Equilibrium-BD.gsd --frame -1 --out outputs/EquilibriumBaseline-BD.gsd --stage baseline --steps 50000000 --period 10000 --kT 0.1 --D0_kT 0 --kappa 30 --dt 1e-3 --R 1.0 --r_c 1.0 --f_contact 100 --reset-timestep --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
