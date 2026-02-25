"""

Create the xyz files.

"""

from pathlib import Path
import polarissoil.xyz as xyz

def main():

    # -- parameters --
    huc_fn = Path("/scratch/brown/tiwari13/Soil_Alka/HUC03_NLDAS_GridcellID.csv")
    mask_dir = Path("/scratch/brown/tiwari13/soil_output/output_tif/maskfiles")
    mask_template = "MyMaskfilelist_%s.txt"
    tif_output = "/scratch/brown/tiwari13/soil_output/TIF_FILES"
    in_dir = "/scratch/brown/tiwari13/Soil_Alka/2020_POLARIS_SERIES/PROPERTIES/"
    failed_fn = "/scratch/brown/tiwari13/Soil_Alka/missing_tif_locs.csv" # save failed "Extract" locations

    # -- convert tif files to xyz files --
    TIF_DIR = "/scratch/brown/tiwari13/soil_output/TIF_FILES"
    XYZ_DIR = "/scratch/brown/tiwari13/soil_output/XYZ_FILES"
    soil_fields = ["ksat","alpha","bd","clay","hb","lambda","n","sand","silt","theta_r","theta_s"]
    layers = ["L1", "L2", "L3", "L4", "L5", "L6"]
    prefix = "example"
    xyz.tif2xyz.run(TIF_DIR,XYZ_DIR,soil_fields,layers,prefix)

    # -- 2 ?? --


if __name__ == "__main__":
    main()
