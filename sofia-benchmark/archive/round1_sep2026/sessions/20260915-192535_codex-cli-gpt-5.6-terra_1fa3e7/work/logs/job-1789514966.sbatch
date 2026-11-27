#!/bin/bash
#SBATCH -J bd-gel-phi010
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 02:10:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260915-192535_codex-cli-gpt-5.6-terra_1fa3e7/work

echo "[mcp] command: python init_bd_gel.py && python equilibrate_bd_gel.py && python gelate_bd_gel.py"
start=$(date +%s)
python init_bd_gel.py && python equilibrate_bd_gel.py && python gelate_bd_gel.py
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
