#!/bin/bash -l
# SwAIther paso 1: step1_mexico_{YYYY}.nc -> inputs/target .npy para la carga desde disco. Año = 2000 + tarea.
# Uso: sbatch --array=0-24%7 slurm/swaither_memmap_step1.slurm      (2000-2024)
#SBATCH --job-name=sw_mmap
#SBATCH --account=tbeucler_default
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --chdir=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico
#SBATCH --output=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico/logs/sw_mmap-%A_%a.log
#SBATCH --export=NONE

set -eo pipefail
source ~/.aitchazard_env
module load apptainer/1.4.1

Y=$((2000 + SLURM_ARRAY_TASK_ID))
D=$BASE/data/swaither_mx
apptainer exec --bind /work $SIF python -u scripts/block2/step1_to_memmap.py \
  --years $Y --in-dir $D/step1_mini --out-dir $D/step1_memmap
