#!/bin/bash
# Seguimiento TempestExtremes (te_month.sh, parámetros D24) de un mes por tarea del arreglo.
# Tarea = 7·(año−2000) + (mes−5), la misma numeración del bloque 1.
#   2000–2022: 0-160 · 2023: 161-167 · 2024: 168-174 · 2025: 175-181
# Uso:
#   prueba:  sbatch --array=179 slurm/tracking_te.slurm          (2025-09)
#   resto:   sbatch --array=0-160,175-181%20 slurm/tracking_te.slurm
#SBATCH --job-name=te_month
#SBATCH --account=tbeucler_default
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=01:00:00
#SBATCH --chdir=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico
#SBATCH --output=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico/logs/te_month-%A_%a.log
#SBATCH --export=NONE

set -euo pipefail
T=${SLURM_ARRAY_TASK_ID}
Y=$((2000 + T / 7))
M=$(printf "%02d" $((5 + T % 7)))
echo "tarea $T -> $Y-$M en $(hostname) $(date '+%F %T')"
bash scripts/tracking/te_month.sh "$Y" "$M"
echo "fin $(date '+%F %T')"
