#!/bin/bash -l
# Predictores ambientales (env_predictors.py), un año por tarea: año = 2000 + tarea.
# Entrada y salida en $BASE/outputs/tracking/match_d24_2000_2025/by_year/
# Uso: sbatch --array=0-25 slurm/env_predictors.slurm   (salta los años que ya tienen salida)
#SBATCH --job-name=env_pred
#SBATCH --account=tbeucler_default
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --chdir=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico
#SBATCH --output=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico/logs/env_pred-%A_%a.log
#SBATCH --export=NONE

set -eo pipefail
source ~/.aitchazard_env
module load apptainer/1.4.1

Y=$((2000 + SLURM_ARRAY_TASK_ID))
D=$BASE/outputs/tracking/match_d24_2000_2025/by_year
if [ -s "$D/env_predictors_$Y.csv" ]; then echo "ya existe $Y"; exit 0; fi
apptainer exec --bind /work --env PYTHONPATH=$REPO/src,OMP_NUM_THREADS=1 $SIF \
  python -u scripts/tracking/env_predictors.py \
  --matches $D/matches_long_$Y.csv --out $D/env_predictors_$Y.csv
