#!/bin/env csh
#SBATCH -A phig
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --mem-per-cpu=20G
#SBATCH --time=8:00:00
#SBATCH --job-name create_xyz

module load gmt
conda activate polaris_soil
python -u ./scripts/create_xyz.py
