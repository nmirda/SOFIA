#!/bin/bash
#SBATCH -J ref-seed
#SBATCH --partition=gpu
#SBATCH --gres=gpu:v100-sxm2:1
#SBATCH -N 1 -n 1 -t 4:00:00
#SBATCH -o ref-%j.out -e ref-%j.err
set -u
S=$1
REF=/projects/props/Narges/agent-benchmark/reference
source /etc/profile.d/modules.sh >/dev/null 2>&1
source /projects/props/Narges/software/hoomd_mod_env.sh >/dev/null 2>&1
cd "$REF"
mkdir -p "seed$S" && cd "seed$S"
echo "=== seed $S : init ==="
python ../bd_init_fixed_N_phi.py --N 500 --R 1 --phi 0.10 --seed "$S" --output_gsd init.gsd
echo "=== seed $S : equilibrate (2e6, D0=0) ==="
python ../bd_equilibrate_repulsive.py --input_gsd init.gsd --output_gsd Equilibrium.gsd \
  --kT 0.1 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 2000000 --period 10000 \
  --dt 0.001 --seed "$S" --device gpu
echo "=== seed $S : gelation (2e7, D0=20kT) ==="
python ../bd_gelation_morse_gpu.py --input_gsd Equilibrium.gsd --output_gsd Gel.gsd \
  --kT 0.1 --D0_kT 20 --R 1 --kappa 30 --r_c 1.0 --f_contact 100 --steps 20000000 \
  --period 20000 --dt 0.001 --seed "$S" --device gpu
echo "SIM_DONE seed $S"
