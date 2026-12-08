"""43_pdhs_build.py
Independent replication sample (R3, R5, R7 requests): births from the Pakistan Demographic and Health Surveys
2006-07, 2012-13 and 2017-18 (births recodes PKBR53, PKBR61, PKBR71), with household electricity at interview
(v119), district, and the same exposure, outcome and censoring definitions as the MICS analysis.

District assignment
- 2006-07: GPS cluster points (PKGE51FL) in OCHA admin3 polygons, then the admin3 -> dist_h crosswalk.
- 2017-18: the labelled district variable (sdist) matched to dist_h by name; GPS (PKGE71FL) used as a check.
- 2012-13: sdist is unlabelled and there is no GPS file. Its codes (101, 102, ...) are compared with the 2017-18
  labelled codes; they are used only if district urban shares and electrification rates line up closely
  (correlations printed and written to the registry). Otherwise 2012-13 enters with province only.

Outcomes: neonatal death (b6 100-127, days) and infant death (b7 < 12), with at least 2 and 13 months between
birth and interview. Exposure: NTDC fiscal-year shortfall share averaged over the 9 months before birth and the
birth month (neonatal) or through month 11 of life (infant), as in 07_births_analysis_file.do.
Output: analysis/births_pdhs.dta; output/numbers_pdhs_build.csv
"""
import csv
import re
import numpy as np
import pandas as pd
import geopandas as gpd

ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
P = f"{ROOT}/raw/PDHS"
nums = []


def post(k, what, v):
    nums.append(("pd_" + k, what, v, "43_pdhs_build.py"))


cols = ["caseid", "v001", "v002", "v005", "v008", "v024", "v025", "v119", "v190", "v106", "v012", "sdist",
        "bord", "b0", "b3", "b4", "b5", "b6", "b7"]


def read(f):
    d = pd.read_stata(f"{P}/{f}.DTA", columns=cols, convert_categoricals=False)
    it = pd.read_stata(f"{P}/{f}.DTA", iterator=True)
    return d, it.value_labels()


xw = pd.read_csv(f"{ROOT}/crosswalk/disth_to_adm3.csv")
a3 = gpd.read_file(f"{ROOT}/raw/boundaries/shp/pak_admin3.shp")[["adm3_pcode", "geometry"]]
a3 = a3.merge(xw[["adm3_pcode", "province", "dist_h"]], on="adm3_pcode")


def gps_district(ge):
    g = gpd.read_file(f"{P}/{ge}/{ge}.shp")
    g = g[(g.LATNUM != 0) | (g.LONGNUM != 0)].to_crs(a3.crs)
    j = gpd.sjoin(g[["DHSCLUST", "geometry"]], a3[["province", "dist_h", "geometry"]], how="left", predicate="within")
    j = j.drop_duplicates("DHSCLUST")
    return j[["DHSCLUST", "province", "dist_h"]].rename(columns={"DHSCLUST": "v001"})


dh = pd.read_csv(f"{ROOT}/crosswalk/mics_to_disth.csv")[["province", "dist_h"]].drop_duplicates()
norm = lambda x: re.sub(r"[^a-z]", "", str(x).lower())
dhn = {norm(d): (p, d) for p, d in dh.values}
alias = {"dgkhan": "deraghazikhan", "dikhan": "deraismailkhan", "rahimyarkhan": "rahimyarkhan",
         "nankanasahib": "nankanasahib", "tobateksingh": "tobateksingh", "mandibahauddin": "mandibahauddin",
         "kambarshahdadkot": "kambarshahdadkot", "qambarshahdadkot": "kambarshahdadkot",
         "shaheedbenazirabad": "shaheedbenazirabad", "nawabshah": "shaheedbenazirabad",
         "naushahroferoze": "naushahroferoze", "nausheroferoz": "naushahroferoze", "umerkot": "umerkot",
         "tandoallahyar": "tandoallahyar", "tandomuhammadkhan": "tandomuhammadkhan", "kachhi": "kachhi",
         "bolan": "kachhi", "kachhibolan": "kachhi", "killaabdullah": "killaabdullah", "qillaabdullah": "killaabdullah",
         "killasaifullah": "killasaifullah", "qillasaifullah": "killasaifullah", "lasbela": "lasbela",
         "kech": "kech", "kechturbat": "kech", "turbat": "kech", "sherani": "sherani", "chagai": "chagai",
         "jaffarabad": "jaffarabad", "jafarabad": "jaffarabad", "batagram": "batagram", "battagram": "batagram",
         "torghar": "torghar", "lowerdir": "lowerdir", "upperdir": "upperdir", "malakand": "malakand",
         "malakandpa": "malakand", "malakandprotectedarea": "malakand", "karachi": "karachi",
         "korangi": "karachieast", "naushahrofiroze": "naushahroferoze", "lehri": "sibi", "sohbatpur": "jaffarabad",
         "kachhibolan": "kachhi", "kechturbat": "kech", "bajauragency": "bajaur", "khyberagency": "khyber",
         "kurramagency": "kurram", "mohmandagency": "mohmand", "northwaziristanagency": "northwaziristan",
         "orakzaiagency": "orakzai", "southwaziristanagency": "southwaziristan"}


def name_to_disth(name):
    n = norm(name)
    n = alias.get(n, n)
    if n in dhn:
        return dhn[n]
    return (None, None)


frames = []
# 2006-07
d6, _ = read("PKBR53DT/PKBR53FL")
d6 = d6.merge(gps_district("PKGE51FL"), on="v001", how="left")
d6["survey"] = "PDHS 2006-07"
post("gps06_matched", "PDHS 2006-07 births with a GPS district (%)", f"{100*d6.dist_h.notna().mean():.1f}")
frames.append(d6)

# 2017-18
d7, lab7 = read("PKBR71DT/PKBR71FL")
sd7 = lab7.get("SDIST", {})
d7["sdist_name"] = d7.sdist.map(sd7)
m7 = d7.sdist_name.map(lambda x: name_to_disth(x))
d7["province"] = [a for a, b in m7]
d7["dist_h"] = [b for a, b in m7]
g7 = gps_district("PKGE71FL").rename(columns={"province": "prov_gps", "dist_h": "dist_gps"})
d7 = d7.merge(g7, on="v001", how="left")
both = d7.dropna(subset=["dist_h", "dist_gps"])
post("gps17_agree", "PDHS 2017-18: name and GPS district agree (% of births with both)", f"{100*(both.dist_h == both.dist_gps).mean():.1f}")
d7["dist_h"] = d7.dist_h.fillna(d7.dist_gps)
d7["province"] = d7.province.fillna(d7.prov_gps)
d7["survey"] = "PDHS 2017-18"
post("name17_matched", "PDHS 2017-18 births with a district (%)", f"{100*d7.dist_h.notna().mean():.1f}")
unm = sorted({str(x) for x, y in zip(d7.sdist_name, d7.dist_h) if pd.isna(y)})
print("2017-18 unmatched names:", unm)
frames.append(d7.drop(columns=["sdist_name", "prov_gps", "dist_gps"]))

# 2012-13: check whether codes follow the 2017-18 scheme
d2, _ = read("PKBR61DT/PKBR61FL")
s2 = d2.groupby("sdist").agg(el=("v119", lambda x: (x == 1).mean()), ur=("v025", lambda x: (x == 1).mean()), n=("v119", "size"))
s7 = d7.groupby("sdist").agg(el=("v119", lambda x: (x == 1).mean()), ur=("v025", lambda x: (x == 1).mean()))
c = s2.join(s7, lsuffix="12", rsuffix="17", how="inner")
r_el = c[["el12", "el17"]].corr().iloc[0, 1]
r_ur = c[["ur12", "ur17"]].corr().iloc[0, 1]
post("code12_common", "2012-13 district codes also present in 2017-18", str(len(c)))
post("code12_r_el", "Correlation of district electrification, 2012-13 vs 2017-18 codes", f"{r_el:.2f}")
post("code12_r_ur", "Correlation of district urban share, 2012-13 vs 2017-18 codes", f"{r_ur:.2f}")
use12 = r_el > 0.8 and r_ur > 0.8
post("code12_used", "2012-13 codes mapped with the 2017-18 labels (1 = yes)", str(int(use12)))
if use12:
    d2["sdist_name"] = d2.sdist.map(sd7)
    m2 = d2.sdist_name.map(lambda x: name_to_disth(x))
    d2["province"] = [a for a, b in m2]
    d2["dist_h"] = [b for a, b in m2]
    d2 = d2.drop(columns=["sdist_name"])
else:
    d2["province"] = d2.v024.map({1: "Punjab", 2: "Sindh", 3: "KP", 4: "Balochistan"})
    d2["dist_h"] = None
d2["survey"] = "PDHS 2012-13"
frames.append(d2)

b = pd.concat(frames, ignore_index=True)
b["mother_id"] = b.survey + "|" + b.caseid.astype(str)
b["birth_year"] = 1900 + (b.b3 - 1) // 12
b["birth_month"] = (b.b3 - 1) % 12 + 1
b["mbi"] = b.v008 - b.b3
b["died"] = (b.b5 == 0).astype(int)
b["neonatal"] = ((b.died == 1) & b.b6.between(100, 127)).astype(float)
b.loc[(b.died == 1) & b.b6.isna(), "neonatal"] = np.nan
b.loc[(b.died == 1) & (b.b6 >= 198) & (b.b6 < 200), "neonatal"] = np.nan
b.loc[(b.died == 1) & (b.b6 >= 998), "neonatal"] = np.nan
b.loc[b.mbi < 2, "neonatal"] = np.nan
b["infant"] = ((b.died == 1) & (b.b7 < 12)).astype(float)
b.loc[(b.died == 1) & b.b7.isna(), "infant"] = np.nan
b.loc[b.mbi < 13, "infant"] = np.nan
b["grid"] = (b.v119 == 1).astype(float)
b.loc[~b.v119.isin([0, 1]), "grid"] = np.nan
b["female"] = (b.b4 == 2).astype(int)
b["multiple"] = (b.b0 > 0).astype(int)
b["mage"] = (b.v012 - (b.v008 - b.b3) / 12).round()
b["urban"] = (b.v025 == 1).astype(int)
b["wt"] = b.v005 / 1e6

# Exposure (fiscal year July-June)
sf = pd.read_csv(f"{ROOT}/analysis/shortfall_annual.csv").set_index("fy_start").shortfall_share * 100


def sf_cmc(c):
    y, m = 1900 + (c - 1) // 12, (c - 1) % 12 + 1
    fy = y if m >= 7 else y - 1
    return sf.get(fy, np.nan)


cmcs = np.arange(b.b3.min() - 12, b.b3.max() + 13)
sfc = pd.Series([sf_cmc(c) for c in cmcs], index=cmcs)
b["sf_nn"] = [sfc.loc[c - 9:c].mean() if not sfc.loc[c - 9:c].isna().any() else np.nan for c in b.b3]
b["sf_inf"] = [sfc.loc[c - 9:c + 11].mean() if not sfc.loc[c - 9:c + 11].isna().any() else np.nan for c in b.b3]
b = b[b.birth_year.between(1997, 2018)].copy()
b["dist_key"] = b.province.astype(str) + "|" + b.dist_h.astype(str)
keep = ["survey", "mother_id", "v001", "v005", "wt", "v008", "province", "dist_h", "dist_key", "urban", "v190", "v106",
        "b3", "birth_year", "birth_month", "mbi", "bord", "female", "multiple", "mage", "grid", "neonatal", "infant",
        "sf_nn", "sf_inf"]
b = b[keep]
for c_ in ["survey", "mother_id", "province", "dist_h", "dist_key"]:
    b[c_] = b[c_].astype(str)
b.to_stata(f"{ROOT}/analysis/births_pdhs.dta", write_index=False, version=118)
for s_, g in b.groupby("survey"):
    post(f"n_{s_[-7:-3]}", f"Births 1997-2018, {s_}", f"{len(g):,}")
    post(f"grid_{s_[-7:-3]}", f"Share with electricity at interview (%), {s_}", f"{100*g.grid.mean():.1f}")
    post(f"nmr_{s_[-7:-3]}", f"Neonatal deaths per 1,000, {s_}", f"{1000*g.neonatal.mean():.1f}")
post("n_all", "PDHS births 1997-2018", f"{len(b):,}")
post("districts", "PDHS harmonized districts", str(b.dist_h[b.dist_h != "None"].nunique()))
with open(f"{ROOT}/output/numbers_pdhs_build.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "what", "value", "source"])
    w.writerows(nums)
for r in nums:
    print(r[0], r[2])
