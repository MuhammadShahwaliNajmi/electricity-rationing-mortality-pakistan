"""06_exposure_pslm.py
Pre-crisis district grid dependence from PSLM district rounds 2004-05 and 2006-07 (PBS public microdata).
Exposure = weighted share of households whose main source of lighting is electricity (sgq08).
PSLM districts follow the boundaries of the time; each harmonized district (dist_h) inherits the
value of its PSLM "parent" district. Parent links for districts created after 2004 follow the
district-creation history; links marked verify=1 are not certain and are dropped in a robustness check.
Outputs: Data_v2/analysis/exposure_pslm_district.csv (dist_h level, with parent and verify flag)
"""
import pandas as pd, pyreadstat, re
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"

def share(path_g, wpath, wkey):
    g, _ = pyreadstat.read_dta(path_g, apply_value_formats=True)
    w, _ = pyreadstat.read_dta(wpath)
    g = g.merge(w[[wkey, "weights"]], on=wkey, how="left")
    g["elec"] = (g["sgq08"].astype(str).str.strip() == "electricity").astype(float)
    g.loc[g["sgq08"].isna(), "elec"] = float("nan")
    g["district"] = g["district"].astype(str).str.strip()
    g["province"] = g["province"].astype(str).str.strip()
    out = g.dropna(subset=["elec", "weights"]).groupby(["province", "district"]).apply(
        lambda x: pd.Series({"elec_share": (x.elec * x.weights).sum() / x.weights.sum(), "n_hh": len(x)}))
    return out.reset_index()

e04 = share(f"{ROOT}/raw/PSLM/2004_05/sec g.dta", f"{ROOT}/raw/PSLM/2004_05/weight file.dta", "psu")
e06 = share(f"{ROOT}/raw/PSLM/2006_07/section g.dta", f"{ROOT}/raw/PSLM/2006_07/hhweights.dta", "hhcode")

# PSLM spelling -> harmonized parent name (dist_h of the parent district)
spell = {"abbotabad": "Abbottabad", "batgram": "Batagram", "bonair": "Buner", "charsada": "Charsadda",
         "d.g.khan": "Dera Ghazi Khan", "d.i.khan": "Dera Ismail Khan", "dera bughti": "Dera Bugti",
         "hafiza abad": "Hafizabad", "jaferabad": "Jaffarabad", "jehlam": "Jhelum", "kark": "Karak",
         "ketch/turbat": "Kech", "lasbilla": "Lasbela", "leiah": "Layyah", "lorali": "Loralai",
         "mirpur kha": "Mirpur Khas", "musa khel": "Musakhel", "nawab shah": "Shaheed Benazirabad",
         "nehero feroz": "Naushahro Feroze", "peshin": "Pishin", "punjgur": "Panjgur",
         "qilla abdullah": "Killa Abdullah", "qillah siafullah": "Killa Saifullah", "r.y.khan": "Rahim Yar Khan",
         "rahimyar khan": "Rahim Yar Khan", "sarghodha": "Sargodha", "sheilupura": "Sheikhupura",
         "sibbi": "Sibi", "t.t.singhl": "Toba Tek Singh", "thaeparkar": "Tharparkar", "chaghi": "Chagai",
         "bolan /karachi": "Kachhi", "district of karachi": "Karachi", "karachi": "Karachi", "lower dir": "Lower Dir",
         "upper dir": "Upper Dir", "mandi bahauddin": "Mandi Bahauddin", "lakki marwat": "Lakki Marwat"}
for d in (e04, e06):
    d["parent"] = [spell.get(x, x.title()) for x in d.district]

# dist_h -> parent (only where the district was created from another after 2004, or Karachi)
parent = {"Chiniot": ("Jhang", 0), "Nankana Sahib": ("Sheikhupura", 0),
          "Karachi Central": ("Karachi", 0), "Karachi East": ("Karachi", 0), "Karachi Malir": ("Karachi", 0),
          "Karachi South": ("Karachi", 0), "Karachi West": ("Karachi", 0),
          "Kashmore": ("Jacobabad", 0), "Kambar Shahdad Kot": ("Larkana", 0), "Jamshoro": ("Dadu", 0),
          "Matiari": ("Hyderabad", 0), "Tando Allahyar": ("Hyderabad", 0), "Tando Muhammad Khan": ("Hyderabad", 0),
          "Sujawal": ("Thatta", 0), "Umer Kot": ("Mirpur Khas", 1),
          "Tor Ghar": ("Mansehra", 0), "Nushki": ("Chagai", 1), "Washuk": ("Kharan", 0), "Sherani": ("Zhob", 0),
          "Harnai": ("Sibi", 0), "Kohlu": ("Kohlu", 1)}
dh = pd.read_csv(f"{ROOT}/crosswalk/mics_to_disth.csv")[["province", "dist_h"]].drop_duplicates()
dh["parent"] = [parent.get(d, (d, 0))[0] for d in dh.dist_h]
dh["verify"] = [parent.get(d, (d, 0))[1] for d in dh.dist_h]
out = dh.merge(e04[["parent", "elec_share", "n_hh"]].rename(columns={"elec_share": "elec04", "n_hh": "n04"}), on="parent", how="left") \
        .merge(e06[["parent", "elec_share", "n_hh"]].rename(columns={"elec_share": "elec06", "n_hh": "n06"}), on="parent", how="left")
out.to_csv(f"{ROOT}/analysis/exposure_pslm_district.csv", index=False)

print("PSLM parents 2004-05:", e04.parent.nunique(), "| 2006-07:", e06.parent.nunique())
miss = out[out.elec04.isna() & out.elec06.isna()]
print("dist_h with no pre-crisis exposure:", len(miss), miss[["province", "dist_h"]].values.tolist())
print("correlation elec04 vs elec06:", round(out[["elec04", "elec06"]].corr().iloc[0, 1], 3))
print(out.groupby("province")[["elec04", "elec06"]].describe().round(2).T.to_string())
print("verify-flagged links:", out[out.verify == 1][["dist_h", "parent", "elec04", "elec06"]].values.tolist())
