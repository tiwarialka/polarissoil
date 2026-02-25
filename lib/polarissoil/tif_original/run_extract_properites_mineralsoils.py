"""

A script to run the ExtractProperties_MineralSoils.py file with several parameters

This replaces the "SOILS/SubmissionScripts" files.

"""

import subprocess
import pandas as pd
from pathlib import Path

def run(mask_path,mask_template,in_dir,failed_fn):

    # -- read info --
    BASE_DIR = Path(mask_path)
    soil_fields = ["ksat","alpha","bd","clay","hb","lambda","n","sand","silt","theta_r","theta_s"]
    run_fields = ["VAR","STAT","UL_LAT","UL_LON","SIZE","OUT_DIR"]
    PYTHON_EXE = "python"
    EXTRACT_SCRIPT = Path(__file__).parents[0]/"ExtractProperties_MineralSoils.py"
    # EXTRACT_SCRIPT = Path(__file__).parents[0]/"extract_properties.py"
    stdout = subprocess.PIPE
    MAX_NPROCS = 2
    # stdout = subprocess.DEVNULL


    # -- read each mask file --
    for soil_field in soil_fields:

        # -- read maskfile --
        info = pd.read_csv(BASE_DIR / (mask_template % soil_field),sep=" ")

        # -- run each --
        buff = []
        buff_row = []
        fails = []
        for idx,row in info.iterrows():

            # -- run process --
            row_args = [str(row[field]) for field in run_fields]
            print("Processing: ",*row_args)
            args = [PYTHON_EXE,EXTRACT_SCRIPT] + row_args + [in_dir,]
            p = subprocess.Popen(args,#stdout=stdout,
                                 stderr=subprocess.DEVNULL)

            # -- append to buffer --
            buff.append(p)
            buff_row.append(idx)

            # -- wait if too many procs --
            if len(buff) >= MAX_NPROCS:
                for r_idx,p in zip(buff_row,buff):
                    try:
                        p.communicate(timeout=30)
                    except:
                        p.kill()
                        fails.append(info.iloc[r_idx])
                buff = []
                buff_row = []

        # -- save failed codes --
        fails = pd.DataFrame(fails)
        fails.to_csv(failed_fn)
        
def main():
    mask_dir = "maskfiles"
    mask_template = "MyMaskfilelist_%s.txt"
    in_dir = "/scratch/brown/tiwari13/Soil_Alka/2020_POLARIS_SERIES/PROPERTIES/"
    failed_fn = "/scratch/brown/tiwari13/Soil_Alka/missing_tif_locs.csv"
    run(mask_dir,mask_template,in_dir,failed_fn)

if __name__ == "__main__":
    main()
