"""41_parse_heat_pap.py
Second review round (R7 M7): the heat addendum's own specification (24_heat_births.do: window from the
15th of the birth month, district x year and district x month FE) is reported next to the corrected one.
Parses 24_heat_births.log into output/numbers_heatpap.csv.
"""
import csv, re
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
log = open(f"{ROOT}/code/24_heat_births.log").read()
m = re.search(r"HEAT \| thr 40 \| c3 = +(-?[\d.]+) \(([\d.]+)\) p = ([\d.]+)", log)
k = re.search(r"HEAT CHECK excl Karachi \| c3 = +(-?[\d.]+) \(([\d.]+)\)", log)
n = re.search(r"HEAT CHECK no-electricity SF x Hot = +(-?[\d.]+) \(([\d.]+)\)", log)
rows = [("hp_c3", "PAP specification c3 (40 C)", f"{m.group(1)} ({m.group(2)})"), ("hp_p", "p", m.group(3)),
        ("hp_kar", "PAP specification, Karachi excluded", f"{k.group(1)} ({k.group(2)})"),
        ("hp_noel", "PAP specification, no-electricity placebo", f"{n.group(1)} ({n.group(2)})")]
with open(f"{ROOT}/output/numbers_heatpap.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "what", "value", "source"])
    for r in rows:
        w.writerow(list(r) + ["24_heat_births.log via 41_parse_heat_pap.py"])
        print(r)
