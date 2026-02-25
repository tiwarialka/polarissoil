#Load python modules
import sys
import os
import numpy as np
from PIL import Image
from osgeo import gdal
from osgeo import osr
from pathlib import Path
from easydict import EasyDict as edict
verbose = False
NAN_VALUE = -9999


#Makesure GDAL paths are correct
# os.environ['PROJ_LIB'] = r'/home/tiwari13/.conda/envs/cent7/2020.11-py38/polaris_soil/share/proj'
os.environ['GDAL_DATA'] = r'/home/tiwari13/.conda/envs/cent7/2020.11-py38/polaris_soil/share'

def input_check():
    #Set Usage for command line inputs 
    if(len(sys.argv) != 8):
        print("USAGE:")
        print("Example: python ./ExtractProperties.py <variable> <stat> <upper left latitude> <upper left longitude> <out cell size (deg)> <output directory> <input_dir>")
        print("Example: python ./ExtractProperties.py ksat p50 41 -87 0.0625 OUTPUTS in_dir")
        print("Example vars:")
        print("    silt (silt, %), sand (sand, %), clay (clay, %), bd (bulk density, g/cm3),")
        print("    theta_s (saturated soil water content, m3/m3), theta_r (residual soil water content, m3/m3)")
        print("    ksat (saturated hydraulic conductivity, log10(cm/hr)), ph (soil pH in H20), om (organic matter, log10(%))")
        print("    lambda (pore size distribution index (brooks-corey)), hb (bubbling pressure, brooks-corey, log10(kPa))")
        print("    alpha (scale parameter inversely proportional to mean pore diameter (van genuchten), log10(kPa-1)) ")
        print("    n (measure of the pore size distribution (van genuchten))")
        print("Example stats:")
        print("    mean (arithmetic mean), mode (mode), p50 (median), p5 (5th percentile), p95 (95th percentile)")
        sys.exit(1)

def var2conv(var):
   #Unit Conversions, MAY NEED TO UPDATE IF PROPERTY YOU NEED IS NOT INCLUDED
   #Conversion Factor Default is 1, unless otherwise specified below
   conv = 1.0
   #Ksat cm/hr (POLARIS) -->  mm/day (VIC)
   if var == "ksat":
       conv = 240.0
   #Bulk Density g/cm^3 (POLARIS) --> kg/m^3 (VIC)
   if var == "bd":
       conv = 1000.0
   #Bubbling Pressure kPa (POLARIS) --> cm H2O (VIC)
   if var == "hb":
       conv = 10.19716
   #Alpha kPa-1 (POLARIS) --> cm-1 H20
   if var == "alpha":
       conv = (1/10.19716)
   #Sand %, Silt %, Clay %, Organic Matter % (POLARIS) --> fraction (VIC)
   if ((var == "sand") or (var == "silt") or (var == "clay") or (var == "om")):
       conv = 0.01
   return conv

def get_hist_mask(in_dir,layers,base):

    #Calc depth weighted average OC in top 60 cm of soil profile
    #Organic Matter (OM) is assumed to contain 58% Organic Carbon (OC)
    om = edict()
    for li,layer in enumerate(layers):
        if li <= 3:
            om_fn = in_dir/("%s/%s/%s/%s.tif" % ('om', 'p50', layers[0], base))
            om[layer] = np.array(Image.open(om_fn))
            om[layer] = np.where(om[layer] != -9999, om[layer], np.nan)
            om[layer] = 10.0 ** om[layer]
    oc_wtavg = 0.58*(om['0_5']*(5./60.) + om['5_15']*(10./60.) + \
                     om['15_30']*(15./60.) + om['30_60']*(30./60.))

    #Calc clay content 
    clay = edict()
    for li,layer in enumerate(layers):
        if li <= 3:
            clay_fn = in_dir/("%s/%s/%s/%s.tif" % ('clay', 'p50', layers[0], base))
            clay[layer] = np.array(Image.open(clay_fn))
            clay[layer] = np.where(clay[layer] != -9999, clay[layer], np.nan)
            clay[layer] = 10.0 ** clay[layer]

    #Calc depth weighted average clay in top 60 cm of soil profile
    clay_wtavg = (clay['0_5']*(5./60.) + clay['5_15']*(10./60.) + \
                  clay['15_30']*(15./60.) + clay['30_60']*(30./60.))

    #Make histosol mask based on combination of clay and organic carbon, assuming an artifically drained soil
    #If clay <60%, between 12 - 18% OC needed
    # y = 0.1x + 12; where y = OC% requirement for histosol based on x= clay %
    clay_bool = clay_wtavg <= 60.
    oc_bool = oc_wtavg >= (0.1*clay_wtavg + 12)
    hist_mask = np.where(clay_bool & oc_bool, np.nan, 1)
    #print("[hist_mask] perc of not-nan: ",np.mean(1.*(hist_mask == np.nan)))

    #If clay > 60%. at least 18% OC needed
    hist_mask = np.where((clay_wtavg > 60.) & (oc_wtavg >= 18.0), np.nan, hist_mask)
    #hist_mask = 1.

    # -- clean up --
    for key in om.keys(): del om[key]
    for key in clay.keys(): del clay[key]
    del om,clay
    del oc_wtavg, clay_wtavg

    # -- return --
    return hist_mask

def get_converted(in_dir,var,stat,layers,base):
    #IMPORTING SOIL PROPERTIES TO ARRAYS
    #Import POLARIS variable to layer property array
    converted = edict()
    conv = var2conv(var)
    for li,layer in enumerate(layers):
        fn_l = in_dir/("%s/%s/%s/%s.tif" % (var, stat, layer, base))
        prop = np.array(Image.open(fn_l))
        #Set specific values to nan (no-data, will not be included in averaging)
        prop = np.where(prop != NAN_VALUE, prop, np.nan)

        #For log-10 space variables, remove from log-10 space
        if ((var == "ksat") or (var == "om") or (var == "hb") or (var == "alpha")):
            prop = 10.0 ** prop
    
        #No drainage mask, so mask is 1 for all locations
        mask = 1.0

        #Convert POLARIS Units to be compatibale with VIC model units
        converted[layer] =  conv * mask * hist_mask * prop
    return converted

def aggregate(data,lnames,layers,n):
    if verbose: print("Aggregating...")
    agg = edict()
    for lname,layer in zip(lnames,layers):
        if verbose: print("Layer %s" % lname)
        agg[lname] = np.empty((n,n))
        agg[lname][:] = np.nan
        for row in range(0,n,1):
            for col in range(0,n,1):
                agg[lname][col,row] = np.nanmedian(data[layer][col*w:(col+1)*w, row*w:(row+1)*w])
    return agg

def check_n(n):
   if 3600 % n == 0:
       w = int(3600/n)
   else: 
       print("The number of pixels (3600) in input property .tifs is not evenly divisable")
       print("by %s rows/colomns needed for the specified output cell size: %s" % (n, out_cell_size )) 
       print("Window size: 3600/%s = %s" % (n, 3600/n ))
       sys.exit(1)

    

#Function to write formated geotiffs
def write_geotiff(tiff_path, data, upper_left_lon, upper_left_lat, step, noData, AREA_OR_POINT='Point'):
    """
    Function to format output geotiffs
    """
    # print("perc of not-nan: ",np.mean(1.*(data != np.nan)))
    rows, columns = data.shape
    bands = 1
    pixel_width = step
    pixel_height = -step
    half_step = step / 2
    upper_left_x = upper_left_lon - half_step
    upper_left_y = upper_left_lat + half_step
    driver = gdal.GetDriverByName('GTiff')
    dataset = driver.Create(tiff_path, columns, rows, bands, gdal.GDT_Float32)
    dataset.SetMetadataItem('AREA_OR_POINT', AREA_OR_POINT)
    dataset.SetGeoTransform([upper_left_x, pixel_width, 0, upper_left_y, 0, pixel_height])
    sr = osr.SpatialReference()
    sr.SetWellKnownGeogCS('WGS84')
    dataset.SetProjection(sr.ExportToWkt())
    dataset.GetRasterBand(1).SetNoDataValue(noData)
    dataset.GetRasterBand(1).WriteArray(data)
    dataset.FlushCache()
    dataset = None 

# -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-
#
#    Primary Exec Function
#
# -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-

def run_allow_fail(var,stat,upper_left_corner_lat,upper_left_corner_lon,
                   out_cell_size,out_dir,in_dir):
    try:
        return run(var,stat,upper_left_corner_lat,upper_left_corner_lon,
                   out_cell_size,out_dir,in_dir)
    except:
        return 1
    
def run(var,stat,upper_left_corner_lat,upper_left_corner_lon,
        out_cell_size,out_dir,in_dir):

    print("Starting %s,%s" % (var,stat))

    # -- fmt --
    in_dir = Path(in_dir)
    out_dir = Path(out_dir)
    out_cell_size = float(out_cell_size)
    upper_left_corner_lat = int(upper_left_corner_lat)
    upper_left_corner_lon = int(upper_left_corner_lon)

    # -- init --
    layers = ["0_5", "5_15", "15_30", "30_60", "60_100", "100_200"]
    lnames = ["L1","L2","L3","L4","L5","L6"]
    n = int(1/out_cell_size)
    check_n(n)
    base = 'lat%s%s_lon%s%s' % (upper_left_corner_lat -1, upper_left_corner_lat , \
                                upper_left_corner_lon, upper_left_corner_lon+1) 

    # -- core logic -
    hist_mask = get_hist_mask(in_dir,layers,base)
    converted = get_converted(in_dir,var,stat,layers,base)
    agg = aggregate(converted,lnames,layers,n)

    #Adjusts upper left corner positions to be centroid (node) of upper left output grid cell size for saving GeoTIFFs
    upper_left_lon = upper_left_corner_lon + (out_cell_size/2)
    upper_left_lat = upper_left_corner_lat - (out_cell_size/2)
    for lname in lnames:
        tiff_path = "%s/%s_%s_%s_16th_deg.tif" % (out_dir, base, var, lname)
        if verbose: print("Writing %s" % str(tiff_path))
        write_geotiff(tiff_path, agg_list[lname], upper_left_lon, upper_left_lat, 
                      out_cell_size, -9999, AREA_OR_POINT='Point')

    if verbose: print("Complete!")

    # -- remove vars --
    del hist_mask,converted,agg,upper_left_lon,upper_left_lat
    del base, upper_left_lat, upper_left_lon, layers, lnames, n
    return 0

def main():

    # -- input --
    input_check()

    # -- unpack --
    var = sys.argv[1]
    stat = sys.argv[2]
    upper_left_corner_lat = int(sys.argv[3])
    upper_left_corner_lon = int(sys.argv[4])
    out_cell_size = float(sys.argv[5])
    out_dir = sys.argv[6]
    in_dir = Path(sys.argv[7])

    # -- run --
    run(var,stat,upper_left_corner_lat,upper_left_corner_lon,
        out_cell_size,out_dir,in_dir)

if __name__ == "__main__":
    main()
