
# -*- coding: utf-8 -*-
"""
ExtractProperties.py
Created by: Charlotte Lee (lee1876@purdue.edu)
Last Edited: June 13, 2022

This script takes input arguments and reads in and processes the corresponding POLARIS series properties 1x1 degree variable .tif files in a specific output directory. Variables are recalcuated using a moving window producing median value for the specified output resolution for 6 depths: 0-5cm, 5-15cm, 15-30cm, 30-60cm, 60-100cm, and 100-200cm are output as tif files. Note: you could change the output statistic provided by the moving window (e.g. mean, mode, etc.). Makefilelist.txt & CalcProps.csh are used in tandum to process this script on Brown. 

Data are then aggregated to the specified output resolution in degrees (gird cell size). The median, 
not including nans, is calculated over the window and saved to a new array.

Outputs:
Masked 30m data is saved in netcdf format, containing properties for all layers. 

To use this script & associated python environment, load the following modules:            
    module load anaconda/2020.11-py38
    module load use.own                                      
    module load conda-env/polarispackages-py3.8.5             
    conda activate ~/.conda/envs/cent7/2020.11-py38/polarispackages/
    
Run command: 
python ./ExtractProperties.py <variable> <stat> <upper left latitude> <upper left longitude> <out cell size (deg)>

"""

#Load python modules
import sys
import os
import numpy as np
from PIL import Image
from osgeo import gdal
from osgeo import osr
from pathlib import Path

#Change working directory
#os.chdir('/scratch/brown/lee1876/2020_POLARIS_SERIES/POORDRN_MASK/')
#os.chdir('/scratch/brown/tiwari13/Soil_Alka/2020_POLARIS_SERIES/POORDRN_MASK/')
#Makesure GDAL paths are correct
os.environ['PROJ_LIB'] = r'/home/tiwari13/.conda/envs/cent7/2020.11-py38/polaris_soil/share/proj'
os.environ['GDAL_DATA'] = r'/home/tiwari13/.conda/envs/cent7/2020.11-py38/polaris_soil/share'
#IN_DIR = "/scratch/brown/tiwari13/Soil_Alka/2020_POLARIS_SERIES/PROPERTIES/"

#Set Usage for command line inputs 
if(len(sys.argv) != 8):
    print("USAGE:")
    print("Example: python ./ExtractProperties.py <variable> <stat> <upper left latitude> <upper left longitude> <out cell size (deg)> <output directory> <input_dir>")
    print("Example: python ./ExtractProperties.py ksat p50 41 -87 0.0625 OUTPUTS IN_DIR")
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

#Pass Variable, Statistic, layer, and filename to create string for files
var = sys.argv[1]
stat = sys.argv[2]
upper_left_corner_lat = int(sys.argv[3])
upper_left_corner_lon = int(sys.argv[4])
out_cell_size = float(sys.argv[5])
out_dir = sys.argv[6]
IN_DIR = Path(sys.argv[7])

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

#Set base name for reading/saving files from upper left corner lat/lon
base = 'lat%s%s_lon%s%s' % (upper_left_corner_lat -1, upper_left_corner_lat , upper_left_corner_lon, upper_left_corner_lon+1) 

#Adjusts upper left corner positions to be centroid (node) of upper left output grid cell size for saving GeoTIFFs
upper_left_lon = upper_left_corner_lon + (out_cell_size/2)
upper_left_lat = upper_left_corner_lat - (out_cell_size/2)

#Make file paths to soil property files
layers = ["0_5", "5_15", "15_30", "30_60", "60_100", "100_200"]
f_0_5 =     IN_DIR/("%s/%s/%s/%s.tif" % (var, stat, layers[0], base))
f_5_15 =    IN_DIR/("%s/%s/%s/%s.tif" % (var, stat, layers[1], base))
f_15_30 =   IN_DIR/("%s/%s/%s/%s.tif" % (var, stat, layers[2], base))
f_30_60 =   IN_DIR/("%s/%s/%s/%s.tif" % (var, stat, layers[3], base))
f_60_100 =  IN_DIR/("%s/%s/%s/%s.tif" % (var, stat, layers[4], base))
f_100_200 = IN_DIR/("%s/%s/%s/%s.tif" % (var, stat, layers[5], base))

#Create Mask for Organic Soils
#Import organic matter to mask out properties associated with organic soils (histosols)
om_0_5 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('om', 'p50', layers[0], base))))
om_5_15 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('om', 'p50', layers[1], base))))
om_15_30 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('om', 'p50', layers[2], base))))
om_30_60 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('om', 'p50', layers[3], base))))

om_0_5 = np.where(om_0_5 != -9999, om_0_5, np.nan)
om_5_15 = np.where(om_5_15 != -9999, om_5_15, np.nan)
om_15_30 = np.where(om_15_30 != -9999, om_15_30, np.nan)
om_30_60 = np.where(om_30_60 != -9999, om_30_60, np.nan)

om_0_5 = 10.0 ** om_0_5
om_5_15 = 10.0 ** om_5_15
om_15_30 = 10.0 ** om_15_30
om_30_60 = 10.0 ** om_30_60

#Calc depth weighted average OC in top 60 cm of soil profile
#Organic Matter (OM) is assumed to contain 58% Organic Carbon (OC)
oc_wtavg = 0.58*(om_0_5*(5./60.) + om_5_15*(10./60.) + om_15_30*(15./60.) + om_30_60*(30./60.))

#Calc clay content 
clay_0_5 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('clay', 'p50', layers[0], base))))
clay_5_15 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('clay', 'p50', layers[1], base))))
clay_15_30 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('clay', 'p50', layers[2], base))))
clay_30_60 = np.array(Image.open(IN_DIR/("%s/%s/%s/%s.tif" % ('clay', 'p50', layers[3], base))))

clay_0_5 = np.where(clay_0_5 != -9999, clay_0_5, np.nan)
clay_5_15 = np.where(clay_5_15 != -9999, clay_5_15, np.nan)
clay_15_30 = np.where(clay_15_30 != -9999, clay_15_30, np.nan)
clay_30_60 = np.where(clay_30_60 != -9999, clay_30_60, np.nan)

#Calc depth weighted average clay in top 60 cm of soil profile
clay_wtavg = (clay_0_5*(5./60.) + clay_5_15*(10./60.) + clay_15_30*(15./60.) + clay_30_60*(30./60.))

#Make histosol mask based on combination of clay and organic carbon, assuming an artifically drained soil
#If clay <60%, between 12 - 18% OC needed
# y = 0.1x + 12; where y = OC% requirement for histosol based on x= clay %
hist_mask = np.where((clay_wtavg <= 60.) & (oc_wtavg >= (0.1*clay_wtavg + 12)), np.nan, 1)
#print("[hist_mask] perc of not-nan: ",np.mean(1.*(hist_mask == np.nan)))

#If clay > 60%. at least 18% OC needed
hist_mask = np.where((clay_wtavg > 60.) & (oc_wtavg >= 18.0), np.nan, hist_mask)
#hist_mask = 1.

#Clean up variables to clear memory
del om_0_5, om_5_15, om_15_30, om_30_60, clay_0_5, clay_5_15, clay_15_30, clay_30_60
del oc_wtavg, clay_wtavg

#IMPORTING SOIL PROPERTIES TO ARRAYS
#Import POLARIS variable to layer property array
prop_0_5 =     np.array(Image.open(f_0_5))
prop_5_15 =    np.array(Image.open(f_5_15))
prop_15_30 =   np.array(Image.open(f_15_30))
prop_30_60 =   np.array(Image.open(f_30_60))
prop_60_100 =  np.array(Image.open(f_60_100))
prop_100_200 = np.array(Image.open(f_100_200))

#Set specific values to nan (no-data, will not be included in averaging)
nan_value = -9999
#print("perc of not-nan: ",np.mean(1.*(prop_0_5 != nan_value)))
prop_0_5 = np.where(prop_0_5 != nan_value, prop_0_5, np.nan)
prop_5_15 = np.where(prop_5_15 != nan_value, prop_5_15, np.nan) 
prop_15_30 = np.where(prop_15_30 != nan_value, prop_15_30, np.nan) 
prop_30_60 = np.where(prop_30_60 != nan_value, prop_30_60, np.nan) 
prop_60_100 = np.where(prop_60_100 != nan_value, prop_60_100, np.nan) 
prop_100_200 = np.where(prop_100_200 != nan_value, prop_100_200, np.nan) 
#print("perc of nan: ",np.mean(1.*(np.isnan(prop_0_5))))


#For log-10 space variables, remove from log-10 space
if ((var == "ksat") or (var == "om") or (var == "hb") or (var == "alpha")):
    prop_0_5 =     10.0 ** prop_0_5
    prop_5_15 =    10.0 ** prop_5_15
    prop_15_30 =   10.0 ** prop_15_30
    prop_30_60 =   10.0 ** prop_30_60
    prop_60_100 =  10.0 ** prop_60_100
    prop_100_200 = 10.0 ** prop_100_200 
    
#Clean up variables to clear memory
del f_0_5, f_5_15, f_15_30, f_30_60, f_60_100, f_100_200

#No drainage mask, so mask is 1 for all locations
mask = 1.0


#Convert POLARIS Units to be compatibale with VIC model units
converted_0_5 =     conv * mask * hist_mask * prop_0_5
converted_5_15 =    conv * mask * hist_mask * prop_5_15
converted_15_30 =   conv * mask * hist_mask * prop_15_30
converted_30_60 =   conv * mask * hist_mask * prop_30_60
converted_60_100 =  conv * mask * hist_mask * prop_60_100
converted_100_200 = conv * mask * hist_mask * prop_100_200

#Clean up variables to clear memory
del prop_0_5, prop_5_15, prop_15_30, prop_30_60, prop_60_100, prop_100_200

# AGGREGATE FROM 1 ARCSECOND TO 225 ARCSECONDS (1/16 DEGREE)
print("Aggregating...")
#Calculate number of equal sized rows & columns in output
n = int(1/out_cell_size)

#Calculate number of pixels needed for each window to aggregate to output grid cell size
#Make sure value is evenly divisable, if not output error and end program.
if 3600 % n == 0:
    w = int(3600/n)
else: 
    print("The number of pixels (3600) in input property .tifs is not evenly divisable")
    print("by %s rows/colomns needed for the specified output cell size: %s" % (n, out_cell_size )) 
    print("Window size: 3600/%s = %s" % (n, 3600/n ))
    sys.exit(1)

#Aggregate Layer 1
print("Layer 1")
agg_L1 = np.empty((n,n))
agg_L1 [:] = np.nan
for row in range(0,n,1):
    for col in range(0,n,1):
        agg_L1[col,row] = np.nanmedian(converted_0_5[col*w:(col+1)*w, row*w:(row+1)*w])

#Aggregate Layer 2
print("Layer 2")
agg_L2 = np.empty((n,n))
agg_L2 [:] = np.nan
for row in range(0,n,1):
    for col in range(0,n,1):
        agg_L2[col,row] = np.nanmedian(converted_5_15[col*w:(col+1)*w, row*w:(row+1)*w])

#Aggregate Layer 3
print("Layer 3")
agg_L3 = np.empty((n,n))
agg_L3 [:] = np.nan
for row in range(0,n,1):
    for col in range(0,n,1):
        agg_L3[col,row] = np.nanmedian(converted_15_30[col*w:(col+1)*w, row*w:(row+1)*w])

#Aggregate Layer 4
print("Layer 4")
agg_L4 = np.empty((n,n))
agg_L4 [:] = np.nan
for row in range(0,n,1):
    for col in range(0,n,1):
        agg_L4[col,row] = np.nanmedian(converted_30_60[col*w:(col+1)*w, row*w:(row+1)*w])

#Aggregate Layer 5
print("Layer 5")
agg_L5 = np.empty((n,n))
agg_L5 [:] = np.nan
for row in range(0,n,1):
    for col in range(0,n,1):
        agg_L5[col,row] = np.nanmedian(converted_60_100[col*w:(col+1)*w, row*w:(row+1)*w])

#Aggregate Layer 6
print("Layer 6")
agg_L6 = np.empty((n,n))
agg_L6 [:] = np.nan
for row in range(0,n,1):
    for col in range(0,n,1):
        agg_L6[col,row] = np.nanmedian(converted_100_200[col*w:(col+1)*w, row*w:(row+1)*w])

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

#Save Output Geotiff
print("Saving GeoTiffs...")
agg_list = [agg_L1, agg_L2, agg_L3, agg_L4, agg_L5, agg_L6]
agg_name = ['L1', 'L2', 'L3', 'L4', 'L5', 'L6']
for i in range(0,6,1):
    tiff_path = "%s/%s_%s_%s_16th_deg.tif" % (out_dir, base, var, agg_name[i])
    #print(tiff_path)
    write_geotiff(tiff_path, agg_list[i], upper_left_lon, upper_left_lat, out_cell_size, -9999, AREA_OR_POINT='Point')

print("Complete!")
#Remove remaining variables
del converted_0_5, converted_5_15, converted_15_30, converted_30_60, converted_60_100, converted_100_200
del var, stat, upper_left_corner_lat, upper_left_corner_lon, out_cell_size, out_dir, mask, conv
del base, upper_left_lat, upper_left_lon, layers, n
del agg_L1, agg_L2, agg_L3, agg_L4, agg_L5, agg_L6
del agg_list, agg_name, tiff_path
del hist_mask
