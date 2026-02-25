"""

Create the tif files.

"""

import os
from pathlib import Path
import polarissoil.tif as tif

def main():

    # -- print pid --
    print("PID: ",os.getpid())

    # -- parameters --
    huc_fn = Path("/scratch/brown/tiwari13/Soil_Alka/HUC03_NLDAS_GridcellID.csv")
    mask_dir = Path("/scratch/brown/tiwari13/soil_output/output_tif/maskfiles")
    mask_template = "MyMaskfilelist_%s.txt"
    tif_output = "/scratch/brown/tiwari13/soil_output/TIF_FILES"
    in_dir = "/scratch/brown/tiwari13/Soil_Alka/2020_POLARIS_SERIES/PROPERTIES/"
    failed_fn = "/scratch/brown/tiwari13/Soil_Alka/missing_tif_locs.csv" # save failed "Extract" locations
    VAR = ["ksat","bd","hb","alpha","sand","theta_r","theta_s","lambda","n","clay"]
    STAT = ["p50"]

    # -- create the mask files --
    tif.create_maskfile.run(huc_fn,mask_dir,mask_template,tif_output,VAR,STAT)

    # -- create the tif files --
    tif.extract.run(mask_dir,mask_template,in_dir,failed_fn)

if __name__ == "__main__":
    main()
