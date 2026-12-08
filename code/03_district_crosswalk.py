"""03_district_crosswalk.py
Maps every MICS district spelling (all nine rounds) to a harmonized district (dist_h) defined at
stable, pre-split boundaries, and maps each dist_h to the OCHA/WFP admin3 polygons it contains.
Outputs: Data_v2/crosswalk/mics_to_disth.csv, Data_v2/crosswalk/disth_to_adm3.csv
Splits merged back into the parent district: Karachi Korangi -> Karachi East; Sohbatpur and
Usta Mohammad -> Jaffarabad; Lehri -> Sibi; Quetta towns -> Quetta; Hub -> Lasbela; Surab -> Kalat;
Duki -> Loralai; Chaman -> Killa Abdullah; Murree -> Rawalpindi; Chitral, Kohistan and
South Waziristan sub-districts -> parent."""
import pandas as pd, geopandas as gpd, sys
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"

# MICS spelling -> harmonized district (only names that differ from the harmonized name are listed)
alias = {
 "Punjab": {"B. Nagar": "Bahawalnagar", "Dg Khan": "Dera Ghazi Khan", "M. Bahaudin": "Mandi Bahauddin",
            "M. Garh": "Muzaffargarh", "N. Sahib": "Nankana Sahib", "Ry Khan": "Rahim Yar Khan",
            "Tt Singh": "Toba Tek Singh"},
 "Sindh": {"Karachi Korangi": "Karachi East", "Shahdad Kot": "Kambar Shahdad Kot",
           "Tando Muhmmad Khan": "Tando Muhammad Khan"},
 "KP": {"Abbotabad": "Abbottabad", "Bajor": "Bajaur", "D. I. Khan": "Dera Ismail Khan", "Hari Pur": "Haripur",
        "Kuram": "Kurram", "Laki Marwat": "Lakki Marwat", "Malakand Protected Area": "Malakand",
        "Mohmind": "Mohmand", "Nowshehra": "Nowshera", "Torghar": "Tor Ghar"},
 "Balochistan": {"Chaghi": "Chagai", "Gawader": "Gwadar", "Jafarabad": "Jaffarabad", "Sohbatpur": "Jaffarabad",
                 "Kachhi (Bolan)": "Kachhi", "Bolan": "Kachhi", "Kech (Turbat)": "Kech",
                 "Qilla Abdullah": "Killa Abdullah", "Qilla Saifullah": "Killa Saifullah", "Lehri": "Sibi",
                 "Musakhail": "Musakhel", "Naseerabad": "Nasirabad", "Noshki": "Nushki", "Panjgoor": "Panjgur",
                 "Quetta Chilton Town": "Quetta", "Quetta Zarghoon Town": "Quetta", "Sheerani": "Sherani",
                 "Sibbi": "Sibi"},
}
# harmonized district -> OCHA admin3 names (only where they differ from dist_h)
to_adm3 = {
 "Punjab": {"Rawalpindi": ["Rawalpindi", "Murree"]},
 "Sindh": {"Karachi Central": ["Central Karachi"], "Karachi East": ["East Karachi", "Korangi Karachi"],
           "Karachi Malir": ["Malir Karachi"], "Karachi South": ["South Karachi"], "Karachi West": ["West Karachi"],
           "Shaheed Benazirabad": ["Shaheed Benazir Abad"]},
 "KP": {"Chitral": ["Chitral Lower", "Chitral Upper"], "Dera Ismail Khan": ["D. I. Khan"],
        "Kohistan": ["Kohistan Lower", "Kohistan Upper", "Kolai Palas Kohistan"], "Lower Dir": ["Dir Lower"],
        "Upper Dir": ["Dir Upper"], "South Waziristan": ["South Waziristan Lower", "South Waziristan Upper"]},
 "Balochistan": {"Jaffarabad": ["Jaffarabad", "Sohbatpur", "Usta Mohammad"], "Lasbela": ["Lasbela", "Hub"],
                 "Kalat": ["Kalat", "Surab"], "Loralai": ["Loralai", "Duki"],
                 "Killa Abdullah": ["Killa Abdullah", "Chaman"]},
}
adm1 = {"Punjab": "Punjab", "Sindh": "Sindh", "KP": "Khyber Pakhtunkhwa", "Balochistan": "Balochistan"}

names = pd.concat([pd.read_stata(f"{ROOT}/analysis/{f}", columns=["province", "district_name"])
                   for f in ["children_mics.dta", "births_mics6.dta"]]).drop_duplicates()
names["dist_h"] = [alias.get(p, {}).get(d, d) for p, d in zip(names.province, names.district_name)]
names.sort_values(["province", "dist_h", "district_name"]).to_csv(f"{ROOT}/crosswalk/mics_to_disth.csv", index=False)

a3 = gpd.read_file(f"{ROOT}/raw/boundaries/shp/pak_admin3.shp")[["adm1_name", "adm3_name", "adm3_pcode"]]
rows, bad = [], []
for (p, d) in names[["province", "dist_h"]].drop_duplicates().itertuples(index=False):
    for n in to_adm3.get(p, {}).get(d, [d]):
        hit = a3[(a3.adm1_name == adm1[p]) & (a3.adm3_name == n)]
        if len(hit) != 1:
            bad.append((p, d, n))
        for r in hit.itertuples():
            rows.append((p, d, r.adm3_name, r.adm3_pcode))
xw = pd.DataFrame(rows, columns=["province", "dist_h", "adm3_name", "adm3_pcode"])
xw.to_csv(f"{ROOT}/crosswalk/disth_to_adm3.csv", index=False)

# Checks: every MICS name mapped; every dist_h has a polygon; no admin3 polygon used twice;
# list admin3 polygons in the four provinces that no dist_h uses.
print("MICS names:", len(names), "| harmonized districts:", names.dist_h.nunique(),
      "| by province:", names.drop_duplicates(["province", "dist_h"]).province.value_counts().to_dict())
print("Unmatched dist_h -> adm3:", bad)
print("adm3 used twice:", xw.adm3_pcode[xw.adm3_pcode.duplicated()].tolist())
used = set(xw.adm3_pcode)
left = a3[a3.adm1_name.isin(adm1.values()) & ~a3.adm3_pcode.isin(used)]
print("adm3 in the four provinces not in any MICS district:", left.adm3_name.tolist())
sys.exit(1 if bad else 0)
