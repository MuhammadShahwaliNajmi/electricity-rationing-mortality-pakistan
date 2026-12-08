"""05_shortfall.py
National electricity shortfall series from NTDC, Power System Statistics 49th Edition (2024).
  Table 1.9: fiscal-year recorded and computed peak demand (MW), 1996-97 to 2023-24.
  Tables 3.1 and 3.2: month-wise recorded and computed peak (MW), July 1999 to June 2024.
Computed peak = demand that would have been served without load-shedding (NTDC's own estimate).
Shortfall = computed - recorded peak (MW); shortfall_share = shortfall / computed.
Scope: NTDC system (excludes K-Electric's own network serving Karachi; KE's import from NTDC
is included). Karachi districts need a separate supply series or are treated as a robustness exclusion.
Outputs: Data_v2/analysis/shortfall_annual.csv, Data_v2/analysis/shortfall_monthly.csv
"""
import re, pandas as pd
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
txt = open(f"{ROOT}/raw/ntdc/Power_System_Statistics_49th_Edition_Final.txt").read().splitlines()
num = lambda s: int(s.replace(",", ""))

def block(title):
    # Lines from the table heading up to (not including) the next "Table" heading
    i = max(k for k, l in enumerate(txt) if title in l)
    j = next((k for k in range(i + 1, len(txt)) if "Table " in txt[k]), len(txt))
    return txt[i:j]

# Annual (Table 1.9): fiscal year, recorded peak incl. KE export, computed peak incl. KE export, ...
ann = []
i = max(k for k, l in enumerate(txt) if "Table 1.9 Maximum Demand" in l)
for l in txt[i:i + 90]:
    m = re.match(r"\s*(\d{4})-(\d{2})\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)", l)
    if m:
        fy = int(m.group(1))
        ann.append(dict(fy_start=fy, fiscal_year=f"{fy}-{m.group(2)}", recorded_peak=num(m.group(3)),
                        computed_peak=num(m.group(4)), energy_gwh=num(m.group(7))))
ann = pd.DataFrame(ann)
ann["shortfall_mw"] = ann.computed_peak - ann.recorded_peak
ann["shortfall_share"] = ann.shortfall_mw / ann.computed_peak
ann.to_csv(f"{ROOT}/analysis/shortfall_annual.csv", index=False)

# Monthly (Tables 3.1 recorded, 3.2 computed); columns Jul..Jun of fiscal year
def monthly(title, col):
    out = []
    for l in block(title):
        m = re.match(r"\s*(\d{4})-(\d{2})((?:\s+[\d,]+){12})\s*$", l)
        if m:
            fy = int(m.group(1)); vals = [num(v) for v in m.group(3).split()]
            for j, v in enumerate(vals):
                month = (j + 6) % 12 + 1          # Jul=7 ... Jun=6
                year = fy if month >= 7 else fy + 1
                out.append(dict(year=year, month=month, **{col: v}))
    return pd.DataFrame(out)
mo = monthly("Table 3.1 NTDC Month-Wise Historical Recorded Peak", "recorded_peak").merge(
     monthly("Table 3.2 NTDC Month-Wise Historical Computed Peak", "computed_peak"), on=["year", "month"])
mo["shortfall_mw"] = mo.computed_peak - mo.recorded_peak
mo["shortfall_share"] = mo.shortfall_mw / mo.computed_peak
mo["cmc"] = (mo.year - 1900) * 12 + mo.month
mo = mo.sort_values("cmc")
mo.to_csv(f"{ROOT}/analysis/shortfall_monthly.csv", index=False)

print("annual rows", len(ann), ann.fiscal_year.iloc[0], "-", ann.fiscal_year.iloc[-1])
print(ann[["fiscal_year", "recorded_peak", "computed_peak", "shortfall_mw", "shortfall_share"]].round(3).to_string(index=False))
print("monthly rows", len(mo), "| negative shortfalls:", (mo.shortfall_mw < 0).sum())
cal = mo.groupby("year")[["shortfall_mw", "shortfall_share"]].mean().round(3)
print(cal.to_string())
