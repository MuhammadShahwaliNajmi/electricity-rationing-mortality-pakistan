"""30_parse_disco_logs.py
Moves Design A numbers from the Stata logs of 20_disco_validation.do and 21_disco_births.do into the
registry (output/numbers_disco.csv), so the manuscript quotes them from pipeline output.
"""
import re, csv
C = "/Users/najmi/Desktop/Topics In Energy/Data_v2/code/"
O = "/Users/najmi/Desktop/Topics In Energy/Data_v2/output/numbers_disco.csv"

def lines(f):
    raw = open(C + f).read().split("\n")
    out, cur = [], ""
    for l in raw:
        if l.startswith("> "):
            cur += l[2:]
        else:
            if cur:
                out.append(cur)
            cur = l
    out.append(cur)
    return out

rows = []
def add(k, w, v):
    rows.append({"key": k, "what": w, "value": v, "source": "30_parse_disco_logs.py"})

for l in lines("20_disco_validation.log"):
    m = re.match(r"VALID \| (\w+) \| HighLoss: b = +(\S+) se = +(\S+) p = +(\S+)", l)
    if m:
        add(f"val_{m.group(1)}_b", f"Validation {m.group(1)} on SF x HighLoss", m.group(2))
        add(f"val_{m.group(1)}_se", "SE", m.group(3))
        add(f"val_{m.group(1)}_p", "p", m.group(4))
    m = re.match(r"VALID \| (\w+) \| HighLoss, year FE only: b = +(\S+) se = +(\S+) p = +(\S+)", l)
    if m:
        add(f"val_{m.group(1)}_yfe_b", f"Validation {m.group(1)}, year FE only", m.group(2))
        add(f"val_{m.group(1)}_yfe_p", "p", m.group(4))
    m = re.match(r"VALID ES lit_share pre-trend p = +(\S+)", l)
    if m:
        add("val_es_pre_p", "Validation event study pre-trend p", m.group(1))

for l in lines("21_disco_births.log"):
    m = re.match(r"PRIMARY \| (\w+) \| b1 = +(\S+) \((\S+)\) \| b2 = +(\S+) \((\S+)\) p = +(\S+) \| N = +(\d+)", l)
    if m:
        o = m.group(1)
        add(f"dA_{o}_b2", f"Design A b2 {o}", m.group(4)); add(f"dA_{o}_se2", "SE", m.group(5))
        add(f"dA_{o}_p2", "p", m.group(6)); add(f"dA_{o}_N", "N", f"{int(m.group(7)):,}")
    m = re.match(r"PRIMARY \| (\w+) \| DISCO wild bootstrap p = +(\S+)", l)
    if m:
        add(f"dA_{m.group(1)}_wcb", "DISCO-level wild bootstrap p", m.group(2))
    m = re.match(r"CHECK event study \| nn1000 \| pre-trend p = +(\S+)", l)
    if m:
        add("dA_es_pre", "Design A event study pre-trend p", m.group(1))
    m = re.match(r"CHECK balance \| (\w+) \| b2 = +(\S+) \( *(\S+)\) p = +(\S+)", l)
    if m:
        add(f"dA_bal_{m.group(1)}_p", f"Design A balance {m.group(1)} p", m.group(4))
    m = re.match(r"CHECK (excl TESCO\+flagged|prov trends|continuous loss|placebo offgrid) \| (\w+) \| b2? = +(\S+) \((\S+)\)", l)
    if m:
        k = {"excl TESCO+flagged": "notesco", "prov trends": "ptrend", "continuous loss": "cont", "placebo offgrid": "plac"}[m.group(1)]
        add(f"dA_{k}_{m.group(2)}", f"Design A {m.group(1)} {m.group(2)}", f"{m.group(3)} ({m.group(4)})")

with open(O, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["key", "what", "value", "source"]); w.writeheader(); w.writerows(rows)
print(len(rows), "rows"); [print(r["key"], r["value"]) for r in rows]
