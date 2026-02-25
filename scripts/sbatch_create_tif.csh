#!/bin/env csh
#SBATCH -A phig
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --mem-per-cpu=20G
#SBATCH --time=48:00:00
#SBATCH --job-name create_tif

conda activate polaris_soil
python -u ./scripts/create_tif.py
