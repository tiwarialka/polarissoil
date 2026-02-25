"""

A script to run the ExtractProperties_MineralSoils.py file with several parameters

This replaces the "SOILS/SubmissionScripts" files.

"""

import tqdm
import glob
import subprocess
import pandas as pd
from pathlib import Path
verbose = True

def run(TIF_DIR,OUT_DIR,soil_fields,layers,xyz_prefix="example"):

    # -- setup env --
    GMT_EXE = "/depot/phig/apps/linux/GMT/bin/gmt"
    subprocess.call([GMT_EXE,] + r" gmtset FORMAT_FLOAT_OUT = %.5f".split(" "),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL)

    # -- ensure xyz folder exists --
    OUT_DIR = Path(OUT_DIR)
    if not OUT_DIR.exists():
        OUT_DIR.mkdir(parents=True)

    # -- each soil field --
    for soil_field in soil_fields:

        # -- each soil layer --
        for layer in layers:

            # -- info --
            if verbose: 
                print("Processing (var,layer): (%s,%s)" % (soil_field,layer))

            # -- output info --
            out_fn = OUT_DIR/("%s_%s_%s.xyz" % (xyz_prefix,soil_field,layer))
            if out_fn.exists():
                if verbose: print("Output file [%s] exists. skipping." % out_fn)
                continue

            # -- glob info --
            glob_str = Path(TIF_DIR)/("*_%s_%s_16th_deg.tif" % (soil_field,layer))

            # -- run each file --
            for fn in glob.glob(str(TIF_DIR/glob_str)):
                cmd = r"%s grd2xyz %s >> %s" % (GMT_EXE,fn,out_fn)
                subprocess.run(cmd.split(" "),
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)

def main():
    # -- read info --
    TIF_DIR = "/scratch/brown/tiwari13/soil_output/TIF_FILES"
    OUT_DIR = "/scratch/brown/tiwari13/soil_output/XYZFILES"
    soil_fields = ["ksat","alpha","bd","clay","hb","lambda","n",
                   "sand","silt","theta_r","theta_s"]
    layers = ["L1", "L2", "L3", "L4", "L5", "L6"]
    prefix = "example"
    run(TIF_DIR,OUT_DIR,soil_fields,layers,prefix)

if __name__ == "__main__":
    main()

