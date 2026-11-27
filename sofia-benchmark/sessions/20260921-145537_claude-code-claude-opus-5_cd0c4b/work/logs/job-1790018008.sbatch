#!/bin/bash
#SBATCH -J bd-gel-phi010
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 3:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260921-145537_claude-code-claude-opus-5_cd0c4b/work

echo "[mcp] command: python scripts/sim-gel-BD.py --input outputs/Equilibrium-final.gsd --frame 0 --out outputs/Gelation-BD.gsd --live-csv outputs/gel-live-percolation.csv --max-steps 30000000 --period 10000 --sustain 10 --kT 0.1 --D0_kT 20.0 --kappa 30 --dt 0.001 --f_contact 100 --reset-timestep --device gpu"
start=$(date +%s)
python scripts/sim-gel-BD.py --input outputs/Equilibrium-final.gsd --frame 0 --out outputs/Gelation-BD.gsd --live-csv outputs/gel-live-percolation.csv --max-steps 30000000 --period 10000 --sustain 10 --kT 0.1 --D0_kT 20.0 --kappa 30 --dt 0.001 --f_contact 100 --reset-timestep --device gpu
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
