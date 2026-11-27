#!/bin/bash
#SBATCH -J bd-gel-analysis
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2

#SBATCH -t 00:30:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err


echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260914-152039_claude-code-claude-opus-5_820446/work

echo "[mcp] command: set -x
python analyze_gsd_health.py --input_gsd Gel.gsd --expected_steps 500000 --period 1000 > health_gel.json
python analyze_gsd_health.py --input_gsd Equilibrium.gsd --expected_steps 100000 --period 1000 > health_eq.json
python analyze_log.py --input_gsd Gel.gsd --kT 0.1 --label gel > log_gel.json
python analyze_log.py --input_gsd Equilibrium.gsd --kT 0.1 --label equilibrium > log_eq.json
python analyze_msd.py --input_gsd Gel.gsd --dt 0.001 --period 1000 --plot_file msd_gel.png --label gel > msd_gel.json
python analyze_msd.py --input_gsd Equilibrium.gsd --dt 0.001 --period 1000 --plot_file msd_eq.png --label equilibrium > msd_eq.json
python analyze_structure.py --input_gsd Gel.gsd --R 1 --label gel > structure_gel.json
python analyze_structure.py --input_gsd Equilibrium.gsd --R 1 --label equilibrium > structure_eq.json
echo ALL_ANALYSES_DONE"
start=$(date +%s)
set -x
python analyze_gsd_health.py --input_gsd Gel.gsd --expected_steps 500000 --period 1000 > health_gel.json
python analyze_gsd_health.py --input_gsd Equilibrium.gsd --expected_steps 100000 --period 1000 > health_eq.json
python analyze_log.py --input_gsd Gel.gsd --kT 0.1 --label gel > log_gel.json
python analyze_log.py --input_gsd Equilibrium.gsd --kT 0.1 --label equilibrium > log_eq.json
python analyze_msd.py --input_gsd Gel.gsd --dt 0.001 --period 1000 --plot_file msd_gel.png --label gel > msd_gel.json
python analyze_msd.py --input_gsd Equilibrium.gsd --dt 0.001 --period 1000 --plot_file msd_eq.png --label equilibrium > msd_eq.json
python analyze_structure.py --input_gsd Gel.gsd --R 1 --label gel > structure_gel.json
python analyze_structure.py --input_gsd Equilibrium.gsd --R 1 --label equilibrium > structure_eq.json
echo ALL_ANALYSES_DONE
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
