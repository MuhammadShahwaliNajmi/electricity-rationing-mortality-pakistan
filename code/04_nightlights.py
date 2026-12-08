"""04_nightlights.py
District-year night-time lights for the 126 harmonized districts, 1992-2024.
Source: Li, Zhou, Zhao and Zhao (2020), harmonized DMSP-VIIRS annual composites (figshare 9828827, v10).
Years 1992-2013 are calibrated DMSP; 2014-2024 are VIIRS converted to DMSP-like digital numbers (0-63).
The 2013 simulated-VIIRS file overlaps the 2013 DMSP file and is used to check the seam.
Output: Data_v2/analysis/nightlights_district_year.csv
Stats per district-year: mean DN, sum DN, share of pixels with DN > 0 (lit share), share with DN >= 7
(the authors' recommended threshold to separate stable lights from noise in the harmonized series).
"""
import glob, os, re
import geopandas as gpd, pandas as pd, numpy as np, rasterio
from rasterio.mask import mask

ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
xw = pd.read_csv(f"{ROOT}/crosswalk/disth_to_adm3.csv")
a3 = gpd.read_file(f"{ROOT}/raw/boundaries/shp/pak_admin3.shp")[["adm3_pcode", "geometry"]]
d = a3.merge(xw, on="adm3_pcode").dissolve(by=["province", "dist_h"]).reset_index()[["province", "dist_h", "geometry"]]

rows = []
files = sorted(glob.glob(f"{ROOT}/raw/nightlights/*.tif"))
for f in files:
    name = os.path.basename(f)
    year = int(re.search(r"(\d{4})", name).group(1))
    sensor = "simVIIRS" if "simVIIRS" in name else "calDMSP"
    with rasterio.open(f) as src:
        geoms = d.to_crs(src.crs)
        for r in geoms.itertuples():
            arr, _ = mask(src, [r.geometry], crop=True, filled=False)
            v = arr[0].compressed().astype(float)
            v = v[(v >= 0) & (v <= 63)]
            rows.append(dict(province=r.province, dist_h=r.dist_h, year=year, sensor=sensor,
                             n_pix=v.size, ntl_mean=v.mean(), ntl_sum=v.sum(),
                             lit_share=(v > 0).mean(), lit7_share=(v >= 7).mean()))
    print(name, "done", flush=True)

out = pd.DataFrame(rows)
# The 2013 seam check needs both 2013 files; the panel keeps calibrated DMSP for 2013.
seam = out[out.year == 2013].pivot_table(index="dist_h", columns="sensor", values="ntl_mean")
if seam.shape[1] == 2:
    print("2013 seam: correlation calDMSP vs simVIIRS district means =",
          round(seam.corr().iloc[0, 1], 3), "| ratio of sums simVIIRS/calDMSP =",
          round(seam["simVIIRS"].sum() / seam["calDMSP"].sum(), 3))
panel = out[~((out.year == 2013) & (out.sensor == "simVIIRS"))]
panel.to_csv(f"{ROOT}/analysis/nightlights_district_year.csv", index=False)
print("rows:", len(panel), "| districts:", panel.dist_h.nunique(), "| years:", panel.year.min(), "-", panel.year.max())
print(panel.groupby("year")[["ntl_mean", "lit_share"]].mean().round(3).to_string())
