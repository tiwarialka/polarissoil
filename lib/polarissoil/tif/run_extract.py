"""

Refactored method using joblib

"""


from joblib import Parallel, delayed
import pandas as pd
from pathlib import Path
from functools import partial
from .extract_properties import run_allow_fail as extract_exe

def run(mask_path,mask_template,in_dir,failed_fn):

    # -- read info --
    BASE_DIR = Path(mask_path)
    soil_fields = ["ksat","alpha","bd","clay","hb","lambda","n","sand","silt","theta_r","theta_s"]
    run_fields = ["VAR","STAT","UL_LAT","UL_LON","SIZE","OUT_DIR"]
    MAX_NPROCS = 4

    # -- read each mask file --
    for soil_field in soil_fields:

        # -- read maskfile --
        info = pd.read_csv(BASE_DIR / (mask_template % soil_field),sep=" ")

        # -- run each --
        jobs = []
        for idx,row in info.iterrows():
            # -- run process --
            row_args = [str(row[field]) for field in run_fields]
            args = row_args + [in_dir,]
            # extract_exe_p = partial(extract_exe,args)
            jobs.append(delayed(extract_exe)(*args))
        # -- run parallel jobs --
        outs = Parallel(n_jobs=MAX_NPROCS)(jobs)

        # -- save failed codes --
        fails = []
        for idx,out in enumerate(outs):
            fails.append(info.iloc[idx])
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

