#!/bin/bash
#SBATCH -J bd-gel-analysis
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4

#SBATCH -t 1:00:00
#SBATCH -o slurm-%j.out
#SBATCH -e slurm-%j.err
#SBATCH --mem=32G

echo "[mcp] node=$(hostname) job=$SLURM_JOB_ID start=$(date -Is)"
nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo "[mcp] no gpu"
source /projects/props/Narges/software/hoomd_mod_env.sh
python -c "import hoomd; print('[mcp] hoomd', hoomd.version.version, 'gpu', hoomd.version.gpu_enabled)"
cd /projects/props/Narges/agent-benchmark/sessions/20260921-145537_claude-code-claude-opus-5_cd0c4b/work

echo "[mcp] command: python scripts/verify_percolation.py --gsd outputs/Gelation-BD.gsd --frame -1 && echo "=== MID FRAME ===" && python scripts/verify_percolation.py --gsd outputs/Gelation-BD.gsd --frame 1500 && echo "=== EQ FINAL ===" && python scripts/verify_percolation.py --gsd outputs/Equilibrium-BD.gsd --frame -1 && echo "=== GEL ANALYSIS ===" && python scripts/run_analysis.py --gsd outputs/Gelation-BD.gsd --label gel --dt 0.001 --period 10000 --kT 0.1 --expected-steps 30000000 --out outputs/gel-analysis.json"
start=$(date +%s)
python scripts/verify_percolation.py --gsd outputs/Gelation-BD.gsd --frame -1 && echo "=== MID FRAME ===" && python scripts/verify_percolation.py --gsd outputs/Gelation-BD.gsd --frame 1500 && echo "=== EQ FINAL ===" && python scripts/verify_percolation.py --gsd outputs/Equilibrium-BD.gsd --frame -1 && echo "=== GEL ANALYSIS ===" && python scripts/run_analysis.py --gsd outputs/Gelation-BD.gsd --label gel --dt 0.001 --period 10000 --kT 0.1 --expected-steps 30000000 --out outputs/gel-analysis.json
rc=$?
echo "[mcp] exit=$rc wall_s=$(( $(date +%s) - start )) end=$(date -Is)"
exit $rc
