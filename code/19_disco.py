"""19_disco.py
Maps each harmonized district to its distribution company (DISCO) and attaches 2016-17 distribution losses
(NTDC Power System Statistics 45th edition, Table 3.10). Output: Data_v2/analysis/disco_district.csv
Service areas: Punjab companies by district; PESCO = settled KP districts; TESCO = former FATA districts;
QESCO = Balochistan; SEPCO = Sukkur, Larkana and Dadu circles (Sukkur, Ghotki, Khairpur, Shikarpur, Larkana,
Kambar Shahdad Kot, Jacobabad, Kashmore, Dadu, Naushahro Feroze); HESCO = rest of Sindh outside Karachi;
Karachi districts = K-Electric (excluded from the DISCO design). Flagged (verify = 1): Jamshoro and
Shaheed Benazirabad (sources disagree on SEPCO vs HESCO), Lasbela (Hub area partly served by K-Electric).
"""
import re, pandas as pd
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"

# 2016-17 losses (%), parsed from the PSS 45th edition text
txt = open(f"{ROOT}/raw/ntdc/Power_System_Statistics_45th_Edition.txt").read().splitlines()
i = max(k for k, l in enumerate(txt) if "DISCO-Wise Units Purchased & Sold" in l)
loss = {}
for l in txt[i:i + 30]:
    m = re.match(r"\s*(LESCO|GEPCO|FESCO|IESCO|MEPCO|PESCO|TESCO|HESCO|SESCO|QESCO)\s+([\d,]+)\s+([\d,]+)\s+([\d.]+)", l)
    if m:
        loss["SEPCO" if m.group(1) == "SESCO" else m.group(1)] = float(m.group(4))
assert len(loss) == 10, loss

punjab = {
 "LESCO": ["Lahore", "Kasur", "Okara", "Sheikhupura", "Nankana Sahib"],
 "GEPCO": ["Gujranwala", "Sialkot", "Narowal", "Gujrat", "Hafizabad", "Mandi Bahauddin"],
 "FESCO": ["Faisalabad", "Jhang", "Chiniot", "Toba Tek Singh", "Sargodha", "Khushab", "Mianwali", "Bhakkar"],
 "IESCO": ["Rawalpindi", "Attock", "Chakwal", "Jhelum"],
 "MEPCO": ["Multan", "Khanewal", "Lodhran", "Vehari", "Sahiwal", "Pakpattan", "Bahawalpur", "Bahawalnagar",
           "Rahim Yar Khan", "Dera Ghazi Khan", "Rajanpur", "Layyah", "Muzaffargarh"],
}
sepco = ["Sukkur", "Ghotki", "Khairpur", "Shikarpur", "Larkana", "Kambar Shahdad Kot", "Jacobabad", "Kashmore",
         "Dadu", "Naushahro Feroze"]
tribal = ["Bajaur", "Khyber", "Kurram", "Mohmand", "North Waziristan", "Orakzai", "South Waziristan"]
flag = {"Jamshoro", "Shaheed Benazirabad", "Lasbela"}

d = pd.read_csv(f"{ROOT}/crosswalk/mics_to_disth.csv")[["province", "dist_h"]].drop_duplicates()
def disco(p, x):
    if p == "Punjab":
        for c, l in punjab.items():
            if x in l:
                return c
        return None
    if p == "KP":
        return "TESCO" if x in tribal else "PESCO"
    if p == "Balochistan":
        return "QESCO"
    if p == "Sindh":
        if x.startswith("Karachi"):
            return "KE"
        return "SEPCO" if x in sepco else "HESCO"
d["disco"] = [disco(p, x) for p, x in zip(d.province, d.dist_h)]
d["loss1617"] = d.disco.map(loss)
d["highloss"] = (d.loss1617 >= 20).astype(float)
d.loc[d.disco == "KE", "highloss"] = float("nan")
d["verify"] = d.dist_h.isin(flag).astype(int)
d.to_csv(f"{ROOT}/analysis/disco_district.csv", index=False)
print("losses 2016-17:", loss)
print("unmapped:", d[d.disco.isna()].values.tolist())
print(d.groupby(["disco"]).agg(n=("dist_h", "size"), loss=("loss1617", "first"), high=("highloss", "first")).to_string())
