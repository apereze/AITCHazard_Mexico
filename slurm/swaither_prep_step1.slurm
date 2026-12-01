#!/bin/bash -l
# SwAIther paso 1 (México): una temporada por tarea, año = 2000 + tarea. Recorte de la prueba corta.
# Uso: sbatch --array=23 slurm/swaither_prep_step1.slurm      (2023)
#SBATCH --job-name=sw_prep
#SBATCH --account=tbeucler_default
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=01:00:00
#SBATCH --chdir=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico
#SBATCH --output=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico/logs/sw_prep-%A_%a.log
#SBATCH --export=NONE

set -eo pipefail
source ~/.aitchazard_env
module load apptainer/1.4.1

Y=$((2000 + SLURM_ARRAY_TASK_ID))
O=$BASE/data/swaither_mx/step1_mini
apptainer exec --bind /work --env PYTHONPATH=$REPO/src $SIF python -u scripts/block2/prepare_step1_mexico.py \
  build --years $Y --out-dir $O --bbox 10 33.75 245 284.75
