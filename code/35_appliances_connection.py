"""35_appliances_connection.py
Second review round (R5 M3, M6a; R4 M5b; R7 C2).
1. Pre-crisis appliance stock: weighted share of electrified households in PSLM 2004-05 owning a refrigerator
   (f11i) and owning a fan or air cooler (f11b, f11j), by harmonized district (dist_h).
2. District electrification path: weighted share of PSLM households (child records) with electric lighting by
   district and survey year, seven rounds 2004-05 to 2019-20, interpolated linearly by calendar year and held
   at the first/last round outside that range. Used for p(connected at birth | connected at interview)
   = min(1, e_{d,t} / e_{d,interview}).
Mapping from PSLM spellings to dist_h reuses the dictionaries in 06_exposure_pslm.py.
Outputs: analysis/appliances_district.csv, analysis/elec_path_district_year.csv
"""
import re
import numpy as np
import pandas as pd
import pyreadstat

ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
src = open(f"{ROOT}/code/06_exposure_pslm.py").read()
ns = {}
exec(re.search(r"spell = \{.*?\}\n", src, re.S).group(0), ns)
exec(re.search(r"parent = \{.*?\}\n", src, re.S).group(0), ns)
spell, parent = ns["spell"], ns["parent"]
dh = pd.read_csv(f"{ROOT}/crosswalk/mics_to_disth.csv")[["province", "dist_h"]].drop_duplicates()
dh["parent"] = [parent.get(d, (d, 0))[0] for d in dh.dist_h]

# 1 Appliances
f, _ = pyreadstat.read_dta(f"{ROOT}/raw/PSLM/2004_05/sec f.dta", apply_value_formats=True)
g, _ = pyreadstat.read_dta(f"{ROOT}/raw/PSLM/2004_05/sec g.dta", apply_value_formats=True)
w, _ = pyreadstat.read_dta(f"{ROOT}/raw/PSLM/2004_05/weight file.dta")
f = f.drop(columns=["district"]).merge(g[["hhcode", "sgq08", "district"]], on="hhcode", how="left").merge(w[["psu", "weights"]], on="psu", how="left")
f = f[f.sgq08.astype(str).str.strip() == "electricity"].copy()
yes = lambda c: (f[c].astype(str).str.strip() == "yes").astype(float)
f["fridge"] = yes("f11i")
f["fan"] = ((yes("f11b") + yes("f11j")) > 0).astype(float)
f["parent"] = [spell.get(x, x.title()) for x in f.district.astype(str).str.strip()]
a = f.dropna(subset=["weights"]).groupby("parent").apply(lambda x: pd.Series({
    "fridge04": (x.fridge * x.weights).sum() / x.weights.sum(),
    "fan04": (x.fan * x.weights).sum() / x.weights.sum(), "n_elec04": len(x)})).reset_index()
app = dh.merge(a, on="parent", how="left")
app.to_csv(f"{ROOT}/analysis/appliances_district.csv", index=False)
print("appliances: districts with data", app.fridge04.notna().sum(), "of", len(app))
print(app[["fridge04", "fan04"]].describe().round(3))

# 2 Electrification path
c = pd.read_csv(f"{ROOT}/analysis/pslm_children.csv", usecols=["hhcode", "fy", "grid", "district"])
c = c.dropna(subset=["grid"])
# Later PSLM rounds use other spellings and report districts created after 2004 separately; map each to the
# 2004 parent so that the path is defined on the same units as the pre-crisis exposure.
later = {"Bolan/ Kachhi": "Kachhi", "Bolan/Kacchi": "Kachhi", "Bolan/Kachhi": "Kachhi", "Kachhi/ Bolan": "Kachhi",
         "Chagi": "Chagai", "Duki": "Loralai", "Gawadar": "Gwadar", "Harnai": "Sibi", "Jafarabad": "Jaffarabad",
         "Kech/Turbat": "Kech", "Keych/Turbat": "Kech", "Lasbella": "Lasbela", "Nasirabad/ Tamboo": "Nasirabad",
         "Nauski": "Chagai", "Nushki": "Chagai", "Pashin": "Pishin", "Qilla Saifullah": "Killa Saifullah",
         "Qillah Saifuallh": "Killa Saifullah", "Qillah Abdullah": "Killa Abdullah", "Shaheed Sikandar Abad": "Kalat",
         "Sheani": "Zhob", "Sheerani": "Zhob", "Sherani": "Zhob", "Sohbatpur": "Jaffarabad", "Washuk": "Kharan",
         "Bunair": "Buner", "D. I. Khan": "Dera Ismail Khan", "Manshera": "Mansehra", "Tor Garh": "Mansehra",
         "Tor Ghar": "Mansehra", "Torgarh": "Mansehra", "Nowsehra": "Nowshera", "Bhakar": "Bhakkar",
         "Bhakhar": "Bhakkar", "Bhawanagar": "Bahawalnagar", "Chiniot": "Jhang", "D. G. Khan": "Dera Ghazi Khan",
         "D.G Khan": "Dera Ghazi Khan", "Hafaizabad": "Hafizabad", "Jehlum": "Jhelum", "Lodhrean": "Lodhran",
         "M Ianwali": "Mianwali", "Mandi Bahuddin": "Mandi Bahauddin", "Muzaffar Garh": "Muzaffargarh",
         "Nankana Sahib": "Sheikhupura", "Pakpatan": "Pakpattan", "Rahimyar Khan'": "Rahim Yar Khan",
         "Sheikupura": "Sheikhupura", "T.T Singh": "Toba Tek Singh", "T.T. Singh": "Toba Tek Singh",
         "T.T.Singh": "Toba Tek Singh", "\u00c4ttock": "Attock", "Baddin": "Badin", "Jaccobabad": "Jacobabad",
         "Jamshoro": "Dadu", "Karachi Central": "Karachi", "Karachi East": "Karachi", "Karachi Malir": "Karachi",
         "Karachi South": "Karachi", "Karachi West": "Karachi", "Korangi": "Karachi", "Kashmore": "Jacobabad",
         "Maitari": "Hyderabad", "Matiari": "Hyderabad", "Mitiari": "Hyderabad", "Mir Pur Khas": "Mirpur Khas",
         "Nawabsha": "Shaheed Benazirabad", "Nawabshah": "Shaheed Benazirabad",
         "Shaheed Banazir Abad": "Shaheed Benazirabad", "Shaheed Benazir Abad": "Shaheed Benazirabad",
         "Nowshero Feroze": "Naushahro Feroze", "Shahdadkot": "Larkana", "Shiokarpur": "Shikarpur",
         "Sujawal": "Thatta", "Tando Allah Yar": "Hyderabad", "Tando Mohammad Khan": "Hyderabad",
         "Tando Mohd Khan": "Hyderabad", "Tando Muda Khan": "Hyderabad", "Tando Muhammad Khan": "Hyderabad",
         "Umer Kot": "Mirpur Khas", "\u00dcmer Kot": "Mirpur Khas"}
c["parent"] = [spell.get(str(x).strip(), str(x).strip().title()) for x in c.district]
c["parent"] = [later.get(x, x) for x in c.parent]
print("unmatched later-round spellings:", sorted(set(c.parent) - set(dh.parent)))
p = c.groupby(["parent", "fy"]).grid.mean().reset_index()
years = np.arange(1997, 2021)
rows = []
for par, sub in p.groupby("parent"):
    sub = sub.sort_values("fy")
    e = np.interp(years, sub.fy.values, sub.grid.values)
    rows += [(par, y, v) for y, v in zip(years, e)]
path = pd.DataFrame(rows, columns=["parent", "year", "elec"])
path = dh.merge(path, on="parent", how="inner")[["province", "dist_h", "year", "elec"]]
path.to_csv(f"{ROOT}/analysis/elec_path_district_year.csv", index=False)
print("path: districts", path.dist_h.nunique(), "rounds per parent", p.groupby("parent").size().describe().round(1).to_dict())
print(p.fy.value_counts().sort_index().to_dict())

# 3 PSLM district key -> pre-crisis electrification of the 2004 parent district (R5 M8: PSLM mechanisms in
# districts where the composition of connected households is stable)
ex = pd.read_csv(f"{ROOT}/analysis/exposure_pslm_district.csv")
ex["elec_pre"] = ex.elec04.fillna(ex.elec06)
pe = ex.groupby("parent").elec_pre.first()
keys = []
for f in ["children", "women"]:
    k = pd.read_csv(f"{ROOT}/analysis/pslm_{f}.csv", usecols=["prov_dist", "district"]).drop_duplicates()
    keys.append(k)
k = pd.concat(keys).drop_duplicates("prov_dist")
k["parent"] = [later.get(x, x) for x in (spell.get(str(d).strip(), str(d).strip().title()) for d in k.district)]
k["elec_pre"] = k.parent.map(pe)
k[["prov_dist", "elec_pre"]].to_csv(f"{ROOT}/analysis/pslm_dist_elecpre.csv", index=False)
print("PSLM keys with pre-crisis electrification:", k.elec_pre.notna().sum(), "of", len(k))
