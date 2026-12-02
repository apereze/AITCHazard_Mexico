#!/bin/bash -l
# SwAIther-Precip paso 1, prueba corta para México: 2021-2022 entrena, 2023-2024 valida (train_yearly.py),
# recorte 10-33.75 N, 245-284.75 E; 12 plazos; modelo mini; sin altitud; lambda_time = 0.
#SBATCH --job-name=sw_s1_mini
#SBATCH --account=tbeucler_default
#SBATCH --partition=gpu
#SBATCH --qos=dcsr
#SBATCH --gres=gpu:1
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=03:00:00
#SBATCH --chdir=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/swaither-precip
#SBATCH --output=/work/FAC/FGSE/IDYST/tbeucler/default/apereze/repos/AITCHazard_Mexico/logs/sw_s1_mini-%j.log
#SBATCH --export=NONE

set -eo pipefail
source ~/.aitchazard_env
module load apptainer/1.4.1
SW=$BASE/aifs/swaither_precip.sif
O=$BASE/data/swaither_mx/step1_mini
nvidia-smi --query-gpu=name,memory.total --format=csv

# single-process run: physicsnemo reads these; the SLURM fallback needs srun
export RANK=0 WORLD_SIZE=1 LOCAL_RANK=0
export MASTER_ADDR=127.0.0.1 MASTER_PORT=29500
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

apptainer run --nv --bind /work --env PYTHONPATH=$PWD $SW python -u scripts/train_yearly.py \
  --config-name=config_training_aifs_single_lt_aware_FiLM_Time_regression_STEP1.yaml \
  hydra.job.name=step1_mx_mini \
  model_size=mini \
  ++dataset.low_res_file=$O/step1_mexico_2021_2024.nc \
  ++dataset.high_res_file=$O/step1_mexico_2021_2024.nc \
  ++dataset.stats_path=$O/stats_step1_mini.json \
  "++dataset.output_variables=[precip6h]" \
  "++dataset.invariant_variables=[]" \
  ++model.model_args.n_leads=12 \
  ++training.hp.training_duration=200000 \
  ++training.hp.total_batch_size=64 \
  ++training.hp.batch_size_per_gpu=32 \
  ++training.hp.lambda_time=0 \
  ++training.io.print_progress_freq=50 \
  ++training.io.validation_freq=20000 \
  ++training.io.save_checkpoint_freq=100000
