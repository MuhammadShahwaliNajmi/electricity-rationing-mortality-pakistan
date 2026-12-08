"""45_pdhs_mics_omission.py
Omission check (R3 M1, R5 M2, R7): compare neonatal mortality by electricity status and birth period in the MICS6
birth histories with the PDHS 2017-18 birth histories, which cover the same provinces and birth cohorts and are
fielded within 1-2 years of the MICS. If MICS omits early deaths differently by electricity status or by period,
the crude difference-in-differences will differ between the two surveys. Unweighted crude rates; electricity
from any source in both (MICS grid or off-grid; PDHS v119).
Output: output/numbers_omission.csv
"""
import csv
import pandas as pd

ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
m = pd.read_stata(f"{ROOT}/analysis/births_analysis.dta", columns=["grid", "offgrid", "neonatal", "birth_year", "province"],
                  convert_categoricals=False)
m["elec"] = ((m.grid == 1) | (m.offgrid == 1)).astype(int)
p = pd.read_stata(f"{ROOT}/analysis/births_pdhs.dta")
p = p[(p.survey == "PDHS 2017-18") & p.province.isin(["Punjab", "Sindh", "KP", "Balochistan"])].copy()
p["elec"] = p.grid
out = []


def rates(d, lab):
    d = d.dropna(subset=["neonatal", "elec"])
    d = d[d.birth_year.between(1997, 2016)]
    d["per"] = pd.cut(d.birth_year, [1996, 2004, 2007, 2016], labels=["pre", "mid", "cri"])
    r = d.groupby(["elec", "per"], observed=True).neonatal.mean().mul(1000).unstack()
    n = d.groupby(["elec", "per"], observed=True).size().unstack()
    for e in [0, 1]:
        for q in ["pre", "cri"]:
            out.append((f"om_{lab}_{e}_{q}", f"{lab} neonatal per 1,000, elec={e}, {q}", f"{r.loc[e, q]:.1f}", "45"))
            out.append((f"om_{lab}_{e}_{q}_n", "births", f"{int(n.loc[e, q]):,}", "45"))
    did = (r.loc[1, "cri"] - r.loc[1, "pre"]) - (r.loc[0, "cri"] - r.loc[0, "pre"])
    out.append((f"om_{lab}_did", f"{lab} crude DiD, electricity x crisis", f"{did:.1f}", "45"))
    return r


rm = rates(m, "mics")
rp = rates(p, "pdhs")
for e in [0, 1]:
    for q in ["pre", "cri"]:
        out.append((f"om_ratio_{e}_{q}", f"MICS / PDHS neonatal rate, elec={e}, {q}", f"{rm.loc[e, q]/rp.loc[e, q]:.2f}", "45"))
with open(f"{ROOT}/output/numbers_omission.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "what", "value", "source"])
    w.writerows(out)
for r in out:
    print(r[0], r[2])
