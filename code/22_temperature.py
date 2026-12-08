"""22_temperature.py
Daily maximum 2 m temperature (NASA POWER, T2M_MAX) at each harmonized district's polygon centroid,
1996-01-01 to 2019-12-31. Output: Data_v2/raw/temperature/tmax_district_daily.csv (dist_h, province, date, tmax)
"""
import json, time, urllib.request, geopandas as gpd, pandas as pd
from pathlib import Path
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
out = Path(f"{ROOT}/raw/temperature"); out.mkdir(parents=True, exist_ok=True)
xw = pd.read_csv(f"{ROOT}/crosswalk/disth_to_adm3.csv")
a3 = gpd.read_file(f"{ROOT}/raw/boundaries/shp/pak_admin3.shp")[["adm3_pcode", "geometry"]]
d = a3.merge(xw, on="adm3_pcode").dissolve(by=["province", "dist_h"]).reset_index()
c = d.to_crs(32642).centroid.to_crs(4326)
rows = []
for (p, n), pt in zip(d[["province", "dist_h"]].values, c):
    url = (f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M_MAX&community=AG"
           f"&longitude={pt.x:.4f}&latitude={pt.y:.4f}&start=19960101&end=20191231&format=JSON")
    for attempt in range(3):
        try:
            js = json.load(urllib.request.urlopen(url, timeout=120))
            break
        except Exception as e:
            time.sleep(5)
    else:
        raise SystemExit(f"failed {n}")
    for day, v in js["properties"]["parameter"]["T2M_MAX"].items():
        rows.append((p, n, day, v))
    print(n, flush=True)
t = pd.DataFrame(rows, columns=["province", "dist_h", "date", "tmax"])
t.loc[t.tmax <= -900, "tmax"] = None
t.to_csv(out / "tmax_district_daily.csv", index=False)
print("rows", len(t), "districts", t.dist_h.nunique(), "missing", t.tmax.isna().sum())
