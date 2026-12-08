"""37_heat_extra.py
Second review round (R5 M7, m11; R7 M7): additional heat exposures for Design B, reported as labelled,
exploratory deviations from the pre-analysis plan.
1. Daily 2 m wet-bulb temperature (NASA POWER T2MWET) at the same district centroids as T2M_MAX.
2. For each district and date: days in [date, date+29] with Tmax above the district's own 95th percentile
   (1996-2019), days with wet-bulb temperature above the district's own 95th percentile, and days with
   Tmax >= 40 C in the 270 days before the date (pregnancy window).
Outputs: raw/temperature/twet_district_daily.csv, analysis/heat_district_date_extra.csv
"""
import json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import geopandas as gpd
import pandas as pd

ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
out = Path(f"{ROOT}/raw/temperature")
fw = out / "twet_district_daily.csv"
if not fw.exists():
    xw = pd.read_csv(f"{ROOT}/crosswalk/disth_to_adm3.csv")
    a3 = gpd.read_file(f"{ROOT}/raw/boundaries/shp/pak_admin3.shp")[["adm3_pcode", "geometry"]]
    d = a3.merge(xw, on="adm3_pcode").dissolve(by=["province", "dist_h"]).reset_index()
    c = d.to_crs(32642).centroid.to_crs(4326)

    def get(args):
        (p, n), pt = args
        url = (f"https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2MWET&community=AG"
               f"&longitude={pt.x:.4f}&latitude={pt.y:.4f}&start=19960101&end=20191231&format=JSON")
        for attempt in range(4):
            try:
                js = json.load(urllib.request.urlopen(url, timeout=180))
                return [(p, n, day, v) for day, v in js["properties"]["parameter"]["T2MWET"].items()]
            except Exception:
                time.sleep(10)
        raise SystemExit(f"failed {n}")

    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(get, zip(d[["province", "dist_h"]].values.tolist(), c)))
    rows = [r for x in res for r in x]
    t = pd.DataFrame(rows, columns=["province", "dist_h", "date", "twet"])
    t.loc[t.twet <= -900, "twet"] = None
    t.to_csv(fw, index=False)
    print("wet-bulb rows", len(t), flush=True)

tm = pd.read_csv(out / "tmax_district_daily.csv", dtype={"date": str})
tw = pd.read_csv(fw, dtype={"date": str})
t = tm.merge(tw, on=["province", "dist_h", "date"], how="left")
t["date"] = pd.to_datetime(t.date, format="%Y%m%d")
t = t.sort_values(["province", "dist_h", "date"])
res = []
for (p, n), g in t.groupby(["province", "dist_h"]):
    g = g.set_index("date")
    q_t, q_w = g.tmax.quantile(0.95), g.twet.quantile(0.95)
    for col, ind in [("p95d", (g.tmax > q_t)), ("wb95d", (g.twet > q_w))]:
        g[col] = ind.astype(int)[::-1].rolling(30, min_periods=30).sum()[::-1].values
    hot = (g.tmax >= 40).astype(int)
    g["preg40d"] = hot.shift(1).rolling(270, min_periods=270).sum().values
    g = g.reset_index()
    res.append(g[["province", "dist_h", "date", "p95d", "wb95d", "preg40d"]])
h = pd.concat(res).dropna()
h["date_stata"] = (h.date - pd.Timestamp("1960-01-01")).dt.days
h.drop(columns="date").to_csv(f"{ROOT}/analysis/heat_district_date_extra.csv", index=False)
print(len(h), "district-days")
