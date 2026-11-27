#!/bin/bash
#SBATCH -J bd-gel-5M
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -t 01:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260914-152039_claude-code-claude-opus-5_820446/work

echo "[mcp] command: python sim-gel-BD.py --input_gsd Equilibrium.gsd --output_gsd Gel_5M.gsd --kT 0.1 --D0_kT 20 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 5000000 --period 10000 --dt 0.001 --seed 50 --device gpu && python analyze_gsd_health.py --input_gsd Gel_5M.gsd --expected_steps 5000000 --period 10000 > health_gel5M.json && python analyze_log.py --input_gsd Gel_5M.gsd --kT 0.1 --label gel_5M > log_gel5M.json && python analyze_msd.py --input_gsd Gel_5M.gsd --dt 0.001 --period 10000 --plot_file msd_gel5M.png --label "gel 5e6 steps" > msd_gel5M.json && python analyze_structure.py --input_gsd Gel_5M.gsd --R 1 --label gel_5M > structure_gel5M.json && echo LONG_RUN_DONE"
start=$(date +%s)
python sim-gel-BD.py --input_gsd Equilibrium.gsd --output_gsd Gel_5M.gsd --kT 0.1 --D0_kT 20 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 5000000 --period 10000 --dt 0.001 --seed 50 --device gpu && python analyze_gsd_health.py --input_gsd Gel_5M.gsd --expected_steps 5000000 --period 10000 > health_gel5M.json && python analyze_log.py --input_gsd Gel_5M.gsd --kT 0.1 --label gel_5M > log_gel5M.json && python analyze_msd.py --input_gsd Gel_5M.gsd --dt 0.001 --period 10000 --plot_file msd_gel5M.png --label "gel 5e6 steps" > msd_gel5M.json && python analyze_structure.py --input_gsd Gel_5M.gsd --R 1 --label gel_5M > structure_gel5M.json && echo LONG_RUN_DONE
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
