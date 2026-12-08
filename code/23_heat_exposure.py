"""23_heat_exposure.py
Per pre-analysis plan addendum B. For each harmonized district and birth month (CMC):
  hot40 / hot38 = days with T2M_MAX >= 40 / 38 C in the 30 days starting on the 15th of the birth month;
  sf1m = NTDC monthly shortfall share (pp) averaged over the birth month and the following month.
Output: Data_v2/analysis/heat_district_cmc.csv
"""
import pandas as pd
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
t = pd.read_csv(f"{ROOT}/raw/temperature/tmax_district_daily.csv", dtype={"date": str})
t["date"] = pd.to_datetime(t.date, format="%Y%m%d")
rows = []
for (p, n), g in t.groupby(["province", "dist_h"]):
    s = g.set_index("date").tmax.sort_index()
    for y in range(1996, 2020):
        for m in range(1, 13):
            start = pd.Timestamp(y, m, 15)
            w = s[start:start + pd.Timedelta(days=29)]
            if len(w) < 30:
                continue
            rows.append((p, n, (y - 1900) * 12 + m, int((w >= 40).sum()), int((w >= 38).sum()), round(w.mean(), 2)))
h = pd.DataFrame(rows, columns=["province", "dist_h", "dob_cmc", "hot40", "hot38", "tmax_mean"])
sf = pd.read_csv(f"{ROOT}/analysis/shortfall_monthly.csv")[["cmc", "shortfall_share"]].set_index("cmc").shortfall_share
h["sf1m"] = [100 * (sf.get(c, float("nan")) + sf.get(c + 1, float("nan"))) / 2 for c in h.dob_cmc]
h.to_csv(f"{ROOT}/analysis/heat_district_cmc.csv", index=False)
print(len(h), "district-months; mean hot40 by calendar month:")
h["month"] = (h.dob_cmc - 1) % 12 + 1
print(h.groupby("month").hot40.mean().round(2).to_dict())
