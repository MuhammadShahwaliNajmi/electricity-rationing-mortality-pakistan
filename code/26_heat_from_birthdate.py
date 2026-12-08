"""26_heat_from_birthdate.py
Revision (reviewers R1 M9/M11, R2 M9): heat exposure starts at the recorded birth date, as the
pre-analysis plan addendum specified; the 15th of the month is used only when the day is unknown (8% of births).
For each district and calendar date: number of days with Tmax >= 40 C and >= 38 C in [date, date + 29].
Output: Data_v2/analysis/heat_district_date.csv (province, dist_h, date_stata, hot40d, hot38d)
date_stata = days since 1 Jan 1960 (Stata daily date).
"""
import pandas as pd
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
t = pd.read_csv(f"{ROOT}/raw/temperature/tmax_district_daily.csv", dtype={"date": str})
t["date"] = pd.to_datetime(t.date, format="%Y%m%d")
t = t.sort_values(["province", "dist_h", "date"])
out = []
for (p, n), g in t.groupby(["province", "dist_h"]):
    s = g.set_index("date").tmax
    for thr, col in [(40, "hot40d"), (38, "hot38d")]:
        hot = (s >= thr).astype(int)
        # forward-looking 30-day sum: reverse, rolling, reverse
        fwd = hot[::-1].rolling(30, min_periods=30).sum()[::-1]
        g[col] = fwd.values
    out.append(g[["province", "dist_h", "date", "hot40d", "hot38d"]])
h = pd.concat(out).dropna()
h["date_stata"] = (h.date - pd.Timestamp("1960-01-01")).dt.days
h.drop(columns="date").to_csv(f"{ROOT}/analysis/heat_district_date.csv", index=False)
print(len(h), "district-days")
