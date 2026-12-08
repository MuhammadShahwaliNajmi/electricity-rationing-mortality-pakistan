"""12_pslm_mechanisms.py
Household-level repeated cross-sections from seven PSLM district rounds (2004-05 to 2019-20) for the
mechanism tests. Outputs:
  analysis/pslm_children.csv : children under 5 - BCG (card or recall), measles (from 2006-07), diarrhoea
                               (last 30 days; last 15 days in 2019-20), grid lighting of the household.
  analysis/pslm_women.csv    : women with a birth in the last 3 years - prenatal care, facility delivery
                               (government or private hospital/clinic), skilled attendant (doctor or nurse;
                               LHV and midwife codes are not comparable across rounds), grid lighting of the household.
Coding notes: yes-card and yes-recall both count as vaccinated; "polio campaign" and don't-know codes are
missing; 2019-20 grid = "electricity" (solar is coded separately and counted as not grid).
Children never immunised (ever-immunised = no) are coded 0 for each vaccine.
Doctor/nurse codes: 1-2 up to 2008-09, 5 and 8 from 2010-11.
"""
import pandas as pd, numpy as np, pyreadstat, re
P = "/Users/najmi/Desktop/Topics In Energy/Topics Cleaned Data/Topics Data/"
R = "/Users/najmi/Desktop/Topics In Energy/Data_v2/raw/PSLM/"
OUT = "/Users/najmi/Desktop/Topics In Energy/Data_v2/analysis/"

rounds = {
 # fy_end: (housing file, lighting var, child file, {bcg, measles, diarr}, women file, {birth3, prenatal, place, attendant}, skilled codes)
 2005: (R+"2004_05/sec g.dta", "sgq08", R+"2004_05/sec i.dta", {"ever": "siq03", "bcg": "siq05a"},
        R+"2004_05/sec j.dta", {"birth3": "sjq01", "prenatal": "sjq02", "place": "sjq06", "att": "sjq07"}, [1, 2]),
 2007: (R+"2006_07/section g.dta", "sgq08", R+"2006_07/section h.dta", {"ever": "shq03", "bcg": "shq5_1", "measles": "shq5_11", "diarr": "shq06"},
        R+"2006_07/section i.dta", {"birth3": "siq01", "prenatal": "siq02", "place": "siq06", "att": "siq07"}, [1, 2]),
 2009: (P+"PSLM 2008-09/Data 0809/Stata/section_g.dta", "sgq08", P+"PSLM 2008-09/Data 0809/Stata/section_h.dta",
        {"ever": "shq03", "bcg": "shq5_1", "measles": "shq5_11", "diarr": "shq06"},
        P+"PSLM 2008-09/Data 0809/Stata/section_i.dta", {"birth3": "siq01", "prenatal": "siq02", "place": "siq08", "att": "siq09"}, [1, 2]),
 2011: (P+"PSLM201011_CWIQ_STATA/Sec G_dis.dta", "sgq08", P+"PSLM201011_CWIQ_STATA/section_h.dta",
        {"ever": "shq03", "bcg": "shq51", "measles": "shq511", "diarr": "shq06"},
        P+"PSLM201011_CWIQ_STATA/section_I.dta", {"birth3": "siq01", "prenatal": "siq02", "place": "siq08", "att": "siq09"}, [5, 8]),
 2013: (P+"PSLM 2012-2013/pslm 2012-13/data in stata 12-13/sec_g.dta", "sgq08", P+"PSLM 2012-2013/pslm 2012-13/data in stata 12-13/sec_h.dta",
        {"ever": "shq03", "bcg": "shq051", "measles": "shq511", "diarr": "shq06"},
        P+"PSLM 2012-2013/pslm 2012-13/data in stata 12-13/sec_i.dta", {"birth3": "siq01", "prenatal": "siq02", "place": "siq08", "att": "siq09"}, [5, 8]),
 2015: (P+"PSLM201415_ stata_CWIQ/Data in stata/sec_g.dta", "sgq08", P+"PSLM201415_ stata_CWIQ/Data in stata/sec_h.dta",
        {"ever": "shq03", "bcg": "shq6a", "measles": "shq6k", "diarr": "shq07"},
        P+"PSLM201415_ stata_CWIQ/Data in stata/sec_i.dta", {"birth3": "siq01", "prenatal": "siq02", "place": "siq08", "att": "siq09"}, [5, 8]),
 2020: (P+"PSLM2019/secf1.dta", "sf1q10", P+"PSLM2019/seci.dta", {"ever": "siaq03", "bcg": "siaq5a", "measles": "siaq5m", "diarr": "siaq06"},
        P+"PSLM2019/secj.dta", {"birth3": "sjaq01", "prenatal": "sjaq2a", "place": "sjaq09", "att": "sjaq10"}, [5, 8]),
}

def read(path, cols):
    _, m = pyreadstat.read_dta(path, metadataonly=True)
    keep = [c for c in cols if c in m.column_names]
    d, m = pyreadstat.read_dta(path, usecols=keep)
    return d, m

def place_names(path):
    d, m = pyreadstat.read_dta(path, usecols=["hhcode", "province", "district"], apply_value_formats=True)
    d["province"] = d.province.astype(str).str.strip().str.lower()
    d["district"] = d.district.astype(str).str.strip().str.lower()
    return d.drop_duplicates("hhcode")

kids, women = [], []
for fy, (hfile, lvar, cfile, cmap, wfile, wmap, skilled) in rounds.items():
    h, _ = read(hfile, ["hhcode", lvar])
    h["grid"] = np.where(h[lvar].isna(), np.nan, (h[lvar] == 1).astype(float))
    # Revision: alternative definition counting solar lighting (2019-20 code 2) as electricity, so the
    # 2019-20 round is comparable with earlier rounds, which have no separate solar code.
    alt = [1, 2] if fy == 2020 else [1]
    h["elec_alt"] = np.where(h[lvar].isna(), np.nan, h[lvar].isin(alt).astype(float))
    h = h[["hhcode", "grid", "elec_alt"]].drop_duplicates("hhcode")
    loc = place_names(hfile if fy != 2005 else R+"2004_05/sec g.dta")

    c, _ = read(cfile, ["hhcode"] + list(cmap.values()))
    out = c[["hhcode"]].copy()
    for k, v in cmap.items():
        x = c[v]
        if k == "ever":
            continue
        if k == "diarr":
            out[k] = np.where(x == 1, 1.0, np.where(x == 2, 0.0, np.nan))
        else:
            out[k] = np.where(x.isin([1, 2]), 1.0, np.where(x == 3, 0.0, np.nan))
    if "ever" in cmap:
        never = c[cmap["ever"]] == 2
        for k in ("bcg", "measles"):
            if k in out:
                out.loc[never, k] = 0.0
    out["fy"] = fy
    kids.append(out.merge(h, on="hhcode", how="left").merge(loc, on="hhcode", how="left"))

    w, _ = read(wfile, ["hhcode"] + list(wmap.values()))
    w = w[w[wmap["birth3"]] == 1].copy()
    o = w[["hhcode"]].copy()
    o["prenatal"] = np.where(w[wmap["prenatal"]] == 1, 1.0, np.where(w[wmap["prenatal"]] == 2, 0.0, np.nan))
    o["facility"] = np.where(w[wmap["place"]].isin([2, 3]), 1.0, np.where(w[wmap["place"]].isin([1, 4]), 0.0, np.nan))
    o["skilled"] = np.where(w[wmap["att"]].isin(skilled), 1.0, np.where(w[wmap["att"]].notna(), 0.0, np.nan))
    o["fy"] = fy
    women.append(o.merge(h, on="hhcode", how="left").merge(loc, on="hhcode", how="left"))

kids = pd.concat(kids, ignore_index=True)
women = pd.concat(women, ignore_index=True)

# Round-level exposure: mean NTDC shortfall share (pp) over the three fiscal years ending with the survey year
sf = pd.read_csv(OUT + "shortfall_annual.csv")
sf["fy_end"] = sf.fy_start + 1
sfm = {fy: 100 * sf[sf.fy_end.between(fy - 2, fy)].shortfall_share.mean() for fy in rounds}
for d in (kids, women):
    d["sf3"] = d.fy.map(sfm)
    d["prov_dist"] = d.province + "|" + d.district

kids.to_csv(OUT + "pslm_children.csv", index=False)
women.to_csv(OUT + "pslm_women.csv", index=False)
print("shortfall (pp, 3-year mean) by round:", {k: round(v, 1) for k, v in sfm.items()})
print("children:", len(kids), "| women with recent birth:", len(women))
print(kids.groupby("fy")[["bcg", "measles", "diarr", "grid"]].mean().round(3).to_string())
print(women.groupby("fy")[["prenatal", "facility", "skilled", "grid"]].mean().round(3).to_string())
print("missing location:", kids.district.isna().sum(), women.district.isna().sum())
