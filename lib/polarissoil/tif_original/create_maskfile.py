"""

Create Maskfilelist for the HUC region

"""

# -- data wrangle --
import numpy as np
import pandas as pd
from pathlib import Path

# -- local --
from ..utils.mesh import mesh_pydicts

def rounded_grid(lat,lon):
    lat = lat.round()
    lon = lon.round()
    latlon = np.char.add(lat.astype(str),lon.astype(str))
    inds = np.unique(latlon,return_index=True)[1]
    lat = lat[inds].astype(int)
    lon = lon[inds].astype(int)
    return lat,lon

def run(huc_fn,save_dir,mask_template,tif_output,VAR,STAT):

    # -- output --
    if not save_dir.exists():
        save_dir.mkdir(parents=True)
    
    # -- input lat,lon --
    if not huc_fn.exists():
        print(f"I can't find file [{huc_fn}]. Check path.")
        exit(0)
    huc_data = pd.read_csv(str(huc_fn))
    lat = huc_data['Lat'].to_numpy()
    lon = huc_data['Lon'].to_numpy()
    lat,lon = rounded_grid(lat,lon)
    N = len(lat)

    # -- data summary --
    print("Lat[min,max]: ",lat.min().item(),lat.max().item())
    print("Lon[min,max]: ",lon.min().item(),lon.max().item())
    print("Number of Locations from HUC03: %d" % (N))

    # -- create mask file output dir --
    tif_output = Path(tif_output)
    if not tif_output.exists():
        tif_output.mkdir(parents=True)

    # -- formatting --
    headers = ["VAR","STAT","UL_LAT","UL_LON","SIZE","OUT_DIR"] # ordering

    # -- maskfile options --
    OUT_DIR = [str(tif_output)]
    SIZE = [0.0625]

    # -- creat meshgrid --
    pydicts = {"VAR":VAR,"STAT":STAT,"OUT_DIR":OUT_DIR,"SIZE":SIZE}
    mesh = mesh_pydicts(pydicts)

    # -- fill --
    data = []
    for elem in mesh:
        data_e = {}
        data_e['UL_LAT'] = lat
        data_e['UL_LON'] = lon
        for field in elem:
            data_e[field] = [elem[field] for _ in range(N)]
        data_e = pd.DataFrame(data_e)
        data.append(data_e)

    # -- stack and re-order cols --
    data = pd.concat(data)
    data = data[headers]

    # -- write --
    # data.to_csv(save_dir / "MyMaskfilelist.txt",index=False,sep=" ")

    # -- write each VAR --
    for VAR,vdf in data.groupby("VAR"):
        vdf.to_csv(save_dir / (mask_template%VAR),index=False,sep=" ")

def main():
    huc_fn = "/scratch/brown/tiwari13/Soil_Alka/HUC03_NLDAS_GridcellID.csv"
    mask_dir = Path("/scratch/brown/tiwari13/soil_output/output_tif/maskfiles")
    mask_template = "MyMaskfilelist_%s.txt"
    tif_output = "/scratch/brown/tiwari13/soil_output/TIF_FILES"
    VAR = ["ksat","bd","hb","alpha","sand","theta_r","theta_s","lambda","n","clay"]
    STAT = ["p50"]
    run(huc_fn,mask_dir,mask_template,tif_output,VAR,STAT)

if __name__ == "__main__":
    main()
