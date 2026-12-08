"""34_round2_derived.py
Second review round: quantities derived from the data and the registries.
1. Worst-case attenuation from misclassified connection timing (R4 M5, R6 M1, R7 C2).
   pi_d = max(0, 1 - elec_pre_d / grid_share_d): share of households grid-connected at interview in district d
   that cannot have been connected before the crisis. With nondifferential misclassification and no
   unconnected household connected at birth, plim b = (1 - pi) * beta, so the largest possible ratio of the
   corrected to the observed coefficient is 1 / (1 - pi_bar).
2. Identifying mothers: births in both 1997-2004 and 2008-2017 (R4 M6, R7 M3).
3. Multiple testing across the heterogeneity splits (R6 M5, R7 C1): Holm and Benjamini-Hochberg.
4. Welfare translation of the crisis contrast (R5 M5, R7 M6): implied neonatal deaths per year among births
   in grid-connected households and their value under the three default VSL rules of Robinson, Hammitt and
   O'Keeffe (2019): 160 x GNI per capita, 100 x GNI per capita, and a US VSL of $9.4 million (2015) with
   US GNI per capita $57,900 and income elasticity 1.5. Inputs: 6.67 million births in Pakistan in 2015
   (UN World Population Prospects 2024), GNI per capita PPP $4,410 in 2015 (World Bank WDI).
"""
import csv
import math
import pandas as pd
from statistics import NormalDist

ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
out = []


def post(k, what, v):
    out.append(("r2c_" + k, what, v, "34_round2_derived.py"))


def reg(name):
    d = {}
    with open(f"{ROOT}/output/{name}") as f:
        for r in csv.DictReader(f):
            d[r["key"]] = r["value"]
    return d


b = pd.read_stata(f"{ROOT}/analysis/births_analysis.dta",
                  columns=["mother_id", "province", "dist_h", "grid", "birth_year", "sample_nn", "neonatal"],
                  convert_categoricals=False)
b = b[b.sample_nn == 1]
ex = pd.read_csv(f"{ROOT}/analysis/exposure_pslm_district.csv")
ex["elec_pre"] = ex.elec04.fillna(ex.elec06)
b = b.merge(ex[["province", "dist_h", "elec_pre"]], on=["province", "dist_h"], how="left")
b["hi"] = (b.elec_pre >= 0.90).astype(int)

# 1 Attenuation
g = b.dropna(subset=["elec_pre"]).groupby(["province", "dist_h"]).agg(
    gs=("grid", "mean"), ep=("elec_pre", "first"), nb=("grid", "size"), ng=("grid", "sum"), hi=("hi", "first"))
g["pi"] = (1 - g.ep / g.gs).clip(lower=0)
for lab, sub in [("all", g), ("hi", g[g.hi == 1]), ("lo", g[g.hi == 0])]:
    pibar = (sub.pi * sub.ng).sum() / sub.ng.sum()
    post(f"att_{lab}_pi", f"Births-weighted share of grid births possibly unconnected pre-crisis, {lab}", f"{100*pibar:.1f}")
    post(f"att_{lab}_lambda", f"Worst-case attenuation factor, {lab}", f"{1-pibar:.3f}")
    post(f"att_{lab}_ratio", f"Largest correction ratio, {lab}", f"{1/(1-pibar):.2f}")
rv = reg("numbers_revision.csv")
lam = 1 - (g.pi * g.ng).sum() / g.ng.sum()
post("att_main_corr", "Main coefficient divided by worst-case attenuation factor", f"{float(rv['main_nn_b'])/lam:.3f}")
hiel = reg("numbers_hiel.csv")
post("att_ratio_obs", "Observed ratio, >= 90% subsample over main", f"{float(hiel['hi_nn_b'])/float(rv['main_nn_b']):.1f}")
lo_b = float(reg("numbers_round2b.csv")["r2b_lo_main"].split()[0])
post("att_ratio_hilo", "Observed ratio, >= 90% subsample over other districts", f"{float(hiel['hi_nn_b'])/lo_b:.1f}")

# 2 Identifying mothers
b["pre"] = b.birth_year.between(1997, 2004)
b["cri"] = b.birth_year.between(2008, 2017)
m = b.groupby("mother_id").agg(pre=("pre", "max"), cri=("cri", "max"), grid=("grid", "first"), hi=("hi", "first"))
idm = m[m.pre & m.cri]
for lab, sub in [("all", idm), ("hi", idm[idm.hi == 1])]:
    post(f"idm_{lab}_g", f"Identifying connected mothers, {lab}", f"{int((sub.grid == 1).sum()):,}")
    post(f"idm_{lab}_ng", f"Identifying unconnected mothers, {lab}", f"{int((sub.grid == 0).sum()):,}")
ids = set(idm[(idm.hi == 1) & (idm.grid == 0)].index)
dd = b[b.mother_id.isin(ids) & (b.pre | b.cri)]
post("idm_hi_ng_deaths", "Neonatal deaths among births of unconnected identifying mothers, >= 90% districts",
     f"{int(dd.neonatal.sum())}")

# 2b Characteristics of identifying mothers against all mothers (R4 M9a)
bm = pd.read_stata(f"{ROOT}/analysis/births_analysis.dta",
                   columns=["mother_id", "grid", "area", "windex5", "welevel", "mother_age_birth", "months_before_interview",
                            "birth_year", "sample_nn"], convert_categoricals=False)
bm = bm[bm.sample_nn == 1]
bm["age_int"] = bm.mother_age_birth + bm.months_before_interview / 12
mm = bm.groupby("mother_id").agg(grid=("grid", "first"), urban=("area", lambda x: (x == 1).mean()),
                                 q1=("windex5", lambda x: (x == 1).mean()), edu=("welevel", lambda x: x.between(1, 8).mean()),
                                 age=("age_int", "max"))
mm["idm"] = mm.index.isin(idm.index)
for gv, gl in [(0, "ng"), (1, "g")]:
    for grp, gname in [(True, "id"), (False, "all")]:
        x = mm[(mm.grid == gv) & (mm.idm if grp else True)]
        post(f"mch_{gname}_{gl}_age", f"Mean age at interview, {gname}, grid={gv}", f"{x.age.mean():.1f}")
        post(f"mch_{gname}_{gl}_q1", f"Poorest quintile (%), {gname}, grid={gv}", f"{100*x.q1.mean():.1f}")
        post(f"mch_{gname}_{gl}_urban", f"Urban (%), {gname}, grid={gv}", f"{100*x.urban.mean():.1f}")
        post(f"mch_{gname}_{gl}_edu", f"Any schooling (%), {gname}, grid={gv}", f"{100*x.edu.mean():.1f}")

# 2c Minimum detectable effects of the extensions, per 1,000 (R5 M7)
dsc = reg("numbers_disco.csv")
post("mde_dA", "MDE Design A triple interaction at the 21.3 pp crisis jump, per 1,000", f"{2.80*21.3*float(dsc['dA_nn1000_se2']):.1f}")
ht = reg("numbers_heat.csv")
post("mde_dB", "MDE Design B, 10 hot days at a 20 pp shortfall, per 1,000", f"{2.80*200*float(ht['heat40_se']):.1f}")

# 3 Multiple testing over heterogeneity splits (two-sided normal p from b/se)
# p-values as reported (t-based, district clusters)
ps = {"90%": float(hiel["hi_nn_p"]), "urban": float(rv["urban_nn_p"])}
for p in ["Punjab", "Sindh", "KP", "Balochistan"]:
    ps[p] = float(rv[f"prov_{p}_p"])
k = len(ps)
order = sorted(ps, key=ps.get)
holm, run = {}, 0
for i, key in enumerate(order):
    run = max(run, min(1, (k - i) * ps[key]))
    holm[key] = run
bh, prev = {}, 1
for i, key in reversed(list(enumerate(order))):
    prev = min(prev, ps[key] * k / (i + 1))
    bh[key] = prev
post("mt_k", "Number of heterogeneity splits", str(k))
post("mt_hi_holm", "Holm-adjusted p, >= 90% split", f"{holm['90%']:.2f}")
post("mt_hi_bh", "BH-adjusted p, >= 90% split", f"{bh['90%']:.2f}")
post("mt_any", "Probability of at least one p < 0.05 among k independent null splits", f"{1-0.95**k:.2f}")

# 3b Holm across the two pre-specified primary outcomes (neonatal, infant), replacing Romano-Wolf
pn, pi_ = float(rv["main_nn_p"]), float(rv["main_inf_p"])
h1 = min(1, 2 * min(pn, pi_)); h2 = max(h1, max(pn, pi_))
post("holm_prim_nn", "Holm-adjusted p, neonatal", f"{h1 if pn <= pi_ else h2:.2f}")
post("holm_prim_inf", "Holm-adjusted p, infant", f"{h1 if pi_ < pn else h2:.2f}")

# 4 Welfare
births, gnip, share = 6.67e6, 4410.0, float(reg("numbers.csv")["share_grid"]) / 100
r2 = reg("numbers_round2b.csv")
# Pre-specified estimand: per-pp coefficient times the 21.3 pp exposure difference (registry jump_nn)
base = reg("numbers.csv")
pt, hi_, mde = float(base["jump_nn"]), float(base["jumphi_nn"]), float(base["mde_nn"])
vsl = {"v160": 160 * gnip, "v100": 100 * gnip, "vus": 9.4e6 * (gnip / 57900) ** 1.5}
for lab, eff in [("pt", pt), ("ub", hi_), ("mde", mde)]:
    deaths = eff / 1000 * births * share
    post(f"w_{lab}_deaths", f"Implied neonatal deaths per year, {lab} (nearest thousand)", f"{round(deaths, -3):,.0f}")
    post(f"w_{lab}_share", f"Share of neonatal deaths among connected births, {lab} (%)", f"{100*eff/31.7:.0f}")
    for vk, vv in vsl.items():
        post(f"w_{lab}_{vk}", f"Value, USD billion PPP per year, {lab}, {vk}", f"{deaths*vv/1e9:.1f}")
for vk, vv in vsl.items():
    post(f"vsl_{vk}", f"VSL {vk}, thousand int. $", f"{vv/1e3:,.0f}")
post("w_births", "Births per year, Pakistan 2015 (million)", "6.67")
post("w_gni", "GNI per capita PPP 2015", "4,410")
with open(f"{ROOT}/output/numbers_round2c.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "what", "value", "source"])
    w.writerows(out)
for r in out:
    print(r[0], r[2])

# 5 Power of the binned pre-trend test against a linear differential trend (R4 M4, R6 M3).
# Pre bins 1997-99 and 2000-02 are 6 and 3 years before the 2003-05 base (bin centres); crisis bins
# 2008-10, 2011-13, 2014-16 are 5, 8 and 11 years after. Under a trend of d per year the pre coefficients
# are -6d and -3d and the bias in the crisis average is 8d. Test: Wald chi2(2), coefficients treated as
# independent (their covariance is not stored), 5% level; power by simulation (200,000 draws, fixed seed).
import numpy as np
es = {r["period"]: r for r in csv.DictReader(open(f"{ROOT}/output/eventstudy_binned_nn1000.csv"))}
rng = np.random.default_rng(20261209)
for lab, s1, s2 in [("all", float(es["1997-99"]["se"]), float(es["2000-02"]["se"])),
                    ("hi", float(reg("numbers_hiel.csv")["hi_es1"].split("(")[1].rstrip(")")),
                     float(reg("numbers_hiel.csv")["hi_es2"].split("(")[1].rstrip(")")))]:
    z = rng.standard_normal((200000, 2))
    crit = 5.991464547107979
    def power(d):
        w = ((-6 * d + s1 * z[:, 0]) / s1) ** 2 + ((-3 * d + s2 * z[:, 1]) / s2) ** 2
        return (w > crit).mean()
    for target in (0.5, 0.8):
        lo, hi = 0.0, 20.0
        for _ in range(60):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if power(mid) < target else (lo, mid)
        post(f"pw_{lab}_{int(target*100)}_d", f"Trend per year detected with {int(target*100)}% power, {lab}", f"{hi:.2f}")
        post(f"pw_{lab}_{int(target*100)}_bias", f"Implied bias in crisis average, {lab}", f"{8*hi:.1f}")
    post(f"pw_{lab}_trend_at_effect", f"Power against a trend that produces the crisis-average estimate, {lab}",
         f"{power(abs(float(reg('numbers_round2a.csv')[f'r2a_hd_{lab}_est'])) / 8):.2f}")
# 6 Comparison-group composition (R5 m7) and births per event-study bin (R4 m10)
t = pd.read_stata(f"{ROOT}/analysis/births_analysis.dta",
                  columns=["province", "dist_h", "grid", "area", "windex5", "birth_year", "sample_nn"],
                  convert_categoricals=False)
t = t[t.sample_nn == 1].merge(ex[["province", "dist_h", "elec_pre"]], on=["province", "dist_h"], how="left")
for gv, gl in [(0, "ng"), (1, "g")]:
    x = t[t.grid == gv]
    post(f"t1_urban_{gl}", f"Urban share (%), grid={gv}", f"{100*(x.area == 1).mean():.1f}")
    post(f"t1_q1_{gl}", f"Poorest quintile share (%), grid={gv}", f"{100*(x.windex5 == 1).mean():.1f}")
    for pv in ["Punjab", "Sindh", "KP", "Balochistan"]:
        post(f"t1_{pv}_{gl}", f"{pv} share (%), grid={gv}", f"{100*(x.province == pv).mean():.1f}")
bins = [(1997, 1999), (2000, 2002), (2003, 2005), (2006, 2007), (2008, 2010), (2011, 2013), (2014, 2016), (2017, 2018)]
for i, (a0, a1) in enumerate(bins, 1):
    x = t[t.birth_year.between(a0, a1)]
    post(f"bin{i}_n", f"Births in bin {a0}-{a1}", f"{len(x):,}")
    post(f"bin{i}_n_ng", f"Unconnected births in bin {a0}-{a1}", f"{int((x.grid == 0).sum()):,}")
    xh = x[x.elec_pre >= 0.9]
    post(f"bin{i}_nhi_ng", f"Unconnected births in bin, >= 90% districts", f"{int((xh.grid == 0).sum()):,}")

with open(f"{ROOT}/output/numbers_round2c.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "what", "value", "source"])
    w.writerows(out)
for r in out[-10:]:
    print(r[0], r[2])
