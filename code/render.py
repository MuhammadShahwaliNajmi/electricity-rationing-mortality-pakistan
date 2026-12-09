"""render.py (v4, after the second blind review round)
Builds the manuscript from manuscript_template.md and the numbers registries, then converts it to .docx.
 1. Fills every {{key}} from Data_v2/output/numbers*.csv; fails on any unknown or duplicate key.
 2. Builds Tables 1-4 and Appendix Tables A.1-A.3 from registry values and pipeline CSVs.
 3. Numbers citations [@key] in order of first appearance (JHE style [n]); fails on unknown citations.
 4. Audits: no em dashes, no bold in body text, abstract <= 250 words, every numeric token in the text
    traces to the registry, the tables or a short explicit allow-list.
 5. Runs pandoc to produce manuscript.docx.
"""
import re, subprocess, sys, csv
from pathlib import Path

ROOT = Path("/Users/najmi/Desktop/Topics In Energy")
OUT = ROOT / "Data_v2" / "output"
PAPER = ROOT / "Paper_v2"
REGS = ["numbers.csv", "numbers_extra.csv", "numbers_means.csv", "numbers_revision.csv", "numbers_heat.csv",
        "numbers_pslm.csv", "numbers_hiel.csv", "numbers_disco.csv", "numbers_fig.csv",
        "numbers_round2a.csv", "numbers_round2b.csv", "numbers_round2c.csv", "numbers_round2d.csv",
        "numbers_round2e.csv", "numbers_round2f.csv", "numbers_series.csv", "numbers_heatpap.csv", "numbers_round2g.csv", "numbers_pdhs.csv", "numbers_pdhs_build.csv", "numbers_omission.csv", "numbers_round2h.csv", "numbers_round2h_hot.csv"]

num = {}
for f in REGS:
    with open(OUT / f, newline="") as fh:
        for r in csv.DictReader(fh):
            k = r["key"].strip()
            if k in num:
                sys.exit(f"Duplicate registry key {k} ({f})")
            num[k] = r["value"].strip()

def v(k):
    if k not in num:
        sys.exit(f"Registry key missing: {k}")
    return num[k]

table_numbers = []
def T(s):
    table_numbers.append(str(s))
    return str(s)
def f(x, d=1, scale=1.0):
    return f"{float(x) * scale:,.{d}f}"
def bs(key):
    return f"{v(key + '_b')} ({v(key + '_se')})"

# ---------- Table 1 ----------
_qd = list(csv.DictReader(open(OUT / "rev_quality_deaths.csv", newline="")))
share_late = {}
for _g in ["0", "1"]:
    _tot = sum(float(r["births"]) for r in _qd if r["grid"] == _g)
    _late = sum(float(r["births"]) for r in _qd if r["grid"] == _g and r["period3"] == "3")
    share_late[_g] = f"{100 * _late / _tot:.1f}"
g = {r["grid"]: r for r in csv.DictReader(open(OUT / "table1_by_grid.csv", newline=""))}
tab1 = f"""Table 1: Births in the analysis sample, by household grid connection at interview

| | Not grid-connected | Grid-connected |
|:--|--:|--:|
| Neonatal deaths per 1,000 births | {T(f(g['0']['neonatal'], 1, 1000))} | {T(f(g['1']['neonatal'], 1, 1000))} |
| Infant deaths per 1,000 births | {T(f(g['0']['infant'], 1, 1000))} | {T(f(g['1']['infant'], 1, 1000))} |
| Female (%) | {T(f(g['0']['female'], 1, 100))} | {T(f(g['1']['female'], 1, 100))} |
| Multiple birth (%) | {T(f(g['0']['multiple'], 1, 100))} | {T(f(g['1']['multiple'], 1, 100))} |
| Birth order | {T(f(g['0']['birth_order'], 2))} | {T(f(g['1']['birth_order'], 2))} |
| Mother's age at birth (years) | {T(f(g['0']['mage'], 1))} | {T(f(g['1']['mage'], 1))} |
| Wealth quintile at interview (1 = poorest) | {T(f(g['0']['poor'], 2))} | {T(f(g['1']['poor'], 2))} |
| Poorest wealth quintile (%) | {v('r2c_t1_q1_ng')} | {v('r2c_t1_q1_g')} |
| Urban (%) | {v('r2c_t1_urban_ng')} | {v('r2c_t1_urban_g')} |
| Punjab / Sindh (%) | {v('r2c_t1_Punjab_ng')} / {v('r2c_t1_Sindh_ng')} | {v('r2c_t1_Punjab_g')} / {v('r2c_t1_Sindh_g')} |
| Khyber Pakhtunkhwa / Balochistan (%) | {v('r2c_t1_KP_ng')} / {v('r2c_t1_Balochistan_ng')} | {v('r2c_t1_KP_g')} / {v('r2c_t1_Balochistan_g')} |
| Shortfall exposure, neonatal window (pp) | {T(f(g['0']['sf_nn_fy'], 1))} | {T(f(g['1']['sf_nn_fy'], 1))} |
| Births | {T(f(g['0']['n'], 0))} | {T(f(g['1']['n'], 0))} |

Notes: Births 1997-2018 in the neonatal analysis sample of the MICS6 full birth histories (Punjab 2017-18, Sindh 2018-19, Khyber Pakhtunkhwa 2019, Balochistan 2019-20). "Not grid-connected" combines off-grid households ({v('share_offgrid')}% of all births) and households without electricity ({v('share_noelec')}%). The table covers all {v('flow_nn')} births with known electricity status ({T(f(g['0']['n'], 0))} + {T(f(g['1']['n'], 0))}); mother fixed effects then drop mothers with one birth, leaving {v('main_nn_N')} births in Table 2, column 2. Mean shortfall exposure is higher for unconnected births because a larger share of them were born in 2008-2018 ({T(share_late['0'])}% against {T(share_late['1'])}% of connected births; Appendix Table A.3). Unweighted means.
"""

# ---------- Table 2 ----------
def r3(key, d=3):
    x = v(key)
    b0, s0 = float(x.split()[0]), float(x.split("(")[1].rstrip(")"))
    return T(f"{b0:.{d}f} ({s0:.{d}f})")
def b_(x):
    return x.split()[0]
def se_(x):
    return x.split("(")[1].rstrip(")")
tab2 = f"""Table 2: Grid connection at interview, the national shortfall and early-life mortality

| | (1) Neonatal | (2) Neonatal | (3) Neonatal | (4) Neonatal | (5) Infant | (6) Infant |
|:--|--:|--:|--:|--:|--:|--:|
| Grid x shortfall (per pp) | {v('bols_nn')} ({v('seols_nn')}) | {bs('main_nn')} | | | {bs('main_inf')} | |
| Crisis effect, per 1,000 (21.3 pp) | | {v('jump_nn')} | | | {v('jump_inf')} | |
| Grid x born 2008-2017, per 1,000 | | | {v('r2b_bin17')} | {v('r2b_bin0204')} | | {r3('r2e_inf_bin17')} |
| 95% CI of crisis effect | | [{v('jumplo_nn')}, {v('jumphi_nn')}] | [{v('r2b_bin17_lo')}, {v('r2b_bin17_hi')}] | | [{v('jumplo_inf')}, {v('jumphi_inf')}] | [{v('r2e_inf_bin17_lo')}, {v('r2e_inf_bin17_hi')}] |
| Pre-crisis comparison births | 1997-2004 | 1997-2004 | 1997-2004 | 2002-2004 | 1997-2004 | 1997-2004 |
| p-value, clustered by district | {v('pols_nn')} | {v('main_nn_p')} | {v('r2b_bin17_p')} | {v('r2b_bin0204_p')} | {v('main_inf_p')} | {v('r2e_inf_bin17_p')} |
| p-value, two-way clustered | | {v('tw_nn_p')} | | | | |
| p-value, wild cluster bootstrap | | {v('wcb_nn')} | | | {v('wcb_inf')} | |
| Minimum detectable crisis effect | | {v('mde_nn')} | {v('r2b_bin17_mde')} | {v('r2b_bin_mde')} | {v('mde_inf')} | {v('r2e_inf_bin17_mde')} |
| Mother fixed effects | No | Yes | Yes | Yes | Yes | Yes |
| District x birth-year fixed effects | Yes | Yes | Yes | Yes | Yes | Yes |
| Mean of outcome (per 1,000) | {v('mean_nn1000')} | {v('ymean_nn')} | {v('ymean_nn')} | {v('ymean_nn')} | {v('ymean_inf')} | {v('ymean_inf')} |
| Births used | {v('births_nn')} | {v('main_nn_N')} | {v('r2b_bin17_N')} | {v('r2b_bin0204_N')} | {v('main_inf_N')} | {v('r2e_inf_bin17_N')} |

Notes: Linear probability models; outcomes multiplied by 1,000. Shortfall: NTDC share of computed peak demand shed (pp), averaged over the 9 months before birth through the birth month (neonatal) or through month 11 of life (infant). Column 2 is the pre-specified specification; its crisis effect multiplies the coefficient by the 21.3 pp difference in mean exposure between births in 2008-2017 and 1997-2004. Columns 3, 4 and 6 compare births in 2008-2017 with the pre-crisis births shown and drop 2005-2007 and 2018. Column 1 includes a grid main effect ({v('bgrid_nn')}, SE {v('segrid_nn')}). All columns control for child sex, multiple birth, birth order, mother's age at birth and birth month. Standard errors clustered by district ({v('districts')} clusters) in parentheses; two-way clustering by district and 22 birth years; wild bootstrap with Rademacher weights and 999 replications on Frisch-Waugh-Lovell residuals. Minimum detectable effect: 80% power, 5% two-sided test, on the scale of the crisis effect. Column 1 compares different mothers and is not a sibling difference-in-differences. The infant window counts exposure after a death, which matters only in the 2005-2007 transition years that columns 3-6 drop.
"""

# ---------- Table 3 ----------
rows3 = [
 ("Main estimate (Table 2, column 2)", bs("main_nn"), v("main_nn_N")),
 ("A. Specification", "", ""),
 ("Year-month FE and grid x birth-month FE", bs("ym_nn"), v("ym_nn_N")),
 ("Grid-specific linear trend", bs("gtr_nn"), v("gtr_nn_N")),
 ("Grid x province linear trends", bs("gpt_nn"), v("gpt_nn_N")),
 ("District x urban x birth-year FE", bs("urb_nn"), v("urb_nn_N")),
 ("Grid x birth order and grid x maternal age FE", v("r2b_r_gbm"), v("r2b_r_gbm_N")),
 ("Wealth, education and urban x birth-year FE (common to both groups)", v("r2d_ctr_trends"), v("r2d_ctr_trends_N")),
 ("Survey weights", f"{v('r_weighted_nn')} ({v('rse_weighted_nn')})", v("rN_weighted_nn")),
 ("Grid x mother's education x birth-year FE (within-year variation only)", bs("edu_nn"), v("edu_nn_N")),
 ("Grid x wealth quintile x birth-year FE (within-year variation only)", v("r2b_r_gwy"), v("r2b_r_gwy_N")),
 ("B. Sample, recall and selection", "", ""),
 ("Births 2000-2018 only", bs("from2000_nn"), v("from2000_nn_N")),
 ("Births 2002-2018 only", bs("from2002_nn"), v("from2002_nn_N")),
 ("Births within 10 years of interview", v("r2b_r_10y"), v("r2b_r_10y_N")),
 ("Births within 15 years of interview", f"{v('r_recent15_nn')} ({v('rse_recent15_nn')})", v("rN_recent15_nn")),
 ("At least 12 months between birth and interview", v("r2d_r_cens12"), v("r2d_r_cens12_N")),
 ("Excluding imputed birth dates", f"{v('r_no_imputed_nn')} ({v('rse_no_imputed_nn')})", v("rN_no_imputed_nn")),
 ("Excluding Karachi and Lahore", v("r2b_r_nokl"), v("r2b_r_nokl_N")),
 ("Births after mother moved to current place (KP not asked)", f"{v('r_after_move_nn')} ({v('rse_after_move_nn')})", v("rN_after_move_nn")),
 ("Mothers whose first sample birth is before 2005", v("r2d_r_firstpre"), v("r2d_r_firstpre_N")),
 ("First two births of each mother", v("r2g_bo12"), v("r2g_bo12_N")),
 ("Birth orders 2-4", v("r2d_r_bo24"), v("r2d_r_bo24_N")),
 ("Identifying mothers, unweighted", v("r2d_msg_unw"), v("r2d_msg_unw_N")),
 ("Identifying mothers reweighted to all mothers", v("r2d_msg"), v("r2d_msg_N")),
 ("Poorest two wealth quintiles (overlap)", v("r2d_q12"), v("r2d_q12_N")),
 ("Dropping each mother's last birth (conditions on later fertility)", bs("nolast_nn"), v("nolast_nn_N")),
 ("C. Exposure and outcome measurement", "", ""),
 ("Treatment scaled by p(connected at birth)", v("r2d_pconn"), v("r2d_pconn_N")),
 ("Window: 6 months before birth to birth month", v("r2b_r_w6"), v("r2b_r_w6_N")),
 ("Window: 12 months before birth to birth month", v("r2b_r_w12"), v("r2b_r_w12_N")),
 ("Window: birth month and next month", v("r2d_r_wb1"), v("r2d_r_wb1_N")),
 ("NTDC monthly series (births from 2000; seasonal variation)", f"{v('r_monthly_nn')} ({v('rse_monthly_nn')})", v("rN_monthly_nn")),
 ("Energy gap, domestic kWh per consumer (per pp)", v("r2e_en_b"), v("r2e_en_N")),
 ("Neonatal death 0-30 days", bs("nn30"), v("nn30_N")),
 ("Early neonatal death 0-6 days", bs("enn"), v("enn_N")),
 ("D. Comparison group and placebos", "", ""),
 ("Grid vs no electricity (off-grid excluded)", bs("noof_nn"), v("noof_nn_N")),
 ("Off-grid vs no electricity x shortfall (placebo)", f"{v('plb_nn')} ({v('plse_nn')})", v("plN_nn")),
 ("Placebo break in 2001, births 1997-2005 (per 1,000)", bs("fake_nn"), v("fake_nn_N")),
 ("E. By province", "", ""),
] + [(f"{p} only", bs(f"prov_{p}"), v(f"prov_{p}_N")) for p in ["Punjab", "Sindh", "KP", "Balochistan"]] \
  + [(f"Leaving out {p}", bs(f"loo_{p}"), v(f"loo_{p}_N")) for p in ["Punjab", "Sindh", "KP", "Balochistan"]]
tab3 = "Table 4: Robustness, measurement and placebo checks (neonatal deaths per 1,000)\n\n| Specification | Coefficient (SE) | Births |\n|:--|--:|--:|\n" + \
    "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows3) + """

Notes: Each row is equation (1) with mother and district x birth-year fixed effects unless stated; coefficients are per percentage point of shortfall except the placebo-break row (Grid x born 2001-2005, per 1,000 births). Rows marked "within-year variation only" absorb all between-year variation in exposure and identify the coefficient from the month-to-month pattern of the fiscal-year series inside a calendar year. Identifying mothers have births in both 1997-2004 and 2008-2017; the reweighting follows Miller, Shenhav and Grosz (inverse probability of being an identifying mother given grid status, wealth quintile, education, urban residence, district and age at interview). p(connected at birth) uses the PSLM district electrification path. Standard errors clustered by district.
"""

# ---------- Table 4: single-break inference ----------
tab4 = f"""Table 3: Inference for a single national break (neonatal deaths per 1,000)

| Test | Result |
|:--|--:|
| A. Timing | |
| Crisis bins 2008-16 relative to 2003-05, average (95% CI) | {v('r2a_hd_all_est')} [{v('r2a_hd_all_lo')}, {v('r2a_hd_all_hi')}] |
| Binary contrast with 2002-04 as pre-period | {v('r2b_bin0204')} |
| Break-date scan: placebo breaks 1999-2017 with abs(t) at least that of 2008 | {v('r2b_brk_rank')} of {v('r2b_brk_n')} |
| Break-date randomization p-value | {v('r2b_brk_p')} |
| Linear dose restriction, minimum-distance J (20 df); p | {v('r2b_md_J')}; {v('r2b_md_Jp')} |
| Crisis step added to the linear dose (per 1,000); p | {v('r2a_lin_all_step')}; {v('r2a_lin_all_p')} |
| B. Pre-trends | |
| Binned pre-trend test p (yearly) | {v('es_pre_nn1000')} ({v('esy_pre_nn1000')}) |
| Bias in crisis average from a linear trend detected with 50% / 80% power | {v('r2c_pw_all_50_bias')} / {v('r2c_pw_all_80_bias')} |
| Rambachan-Roth, relative magnitudes, Mbar = 0.5: 95% set | [{v('r2a_hd_all_rm3_lb')}, {v('r2a_hd_all_rm3_ub')}] |
| Rambachan-Roth, relative magnitudes, Mbar = 1: 95% set | [{v('r2a_hd_all_rm4_lb')}, {v('r2a_hd_all_rm4_ub')}] |
| Rambachan-Roth, smoothness, M = 0 (linear extrapolation): 95% set | [{v('r2a_hd_all_sd2_lb')}, {v('r2a_hd_all_sd2_ub')}] |
| C. Other inference for the per-point coefficient | |
| Two-way clustered p (district, birth year) | {v('tw_nn_p')} |
| Wild cluster bootstrap p | {v('wcb_nn')} |
| Randomization p, grid status permuted across mothers within district ({v('r2a_ri_reps')} draws) | {v('r2a_ri_all_p')} |

Notes: Event study with mother and district x birth-year fixed effects and bins 1997-99, 2000-02, 2003-05 (base), 2006-07, 2008-10, 2011-13, 2014-16, 2017-18. Rambachan-Roth sets for the average of the 2008-10, 2011-13 and 2014-16 coefficients (conditional least-favourable and fixed-length confidence intervals, HonestDiD). Power of the pre-trend test against a linear differential trend, treating the two pre-period coefficients as independent. The break-date scan re-estimates the binary contrast Grid x 1[birth year at least k] on the full sample for each k.
"""

# ---------- Table 5: heterogeneity ----------
rows5 = [
 ("A. Pre-specified", "", ""),
 ("Grid x shortfall x poorest two quintiles", f"{v('h_poor_nn')} ({v('hse_poor_nn')})", v("r2b_het_poor_int_N")),
 ("  Effect among poorest two quintiles", v("r2b_het_poor_eff"), v("r2b_het_poor_int_N")),
 ("  Effect among richer three quintiles", f"{v('hm_poor_nn')} ({v('hmse_poor_nn')})", v("r2b_het_poor_int_N")),
 ("Grid x shortfall x hot birth month", f"{v('h_hot_birth_nn')} ({v('hse_hot_birth_nn')})", v("r2h_hot_N")),
 ("B. Exploratory", "", ""),
 ("Grid x shortfall x pre-crisis refrigerator ownership (per SD)", v("r2d_app_fridge04"), v("r2d_app_fridge04_N")),
 ("Grid x shortfall x pre-crisis fan or cooler ownership (per SD)", v("r2d_app_fan04"), v("r2d_app_fan04_N")),
 ("Urban households", v("r2b_r_urban"), v("r2b_r_urban_N")),
 ("Rural households", v("r2b_r_rural"), v("r2b_r_rural_N")),
 ("C. Districts >= 90% electrified in 2004-05 (suggested in review)", "", ""),
 ("Main specification", bs("hi_nn"), v("hi_nn_N")),
 ("Districts below 90% (or without data)", v("r2b_lo_main"), v("r2b_lo_main_N")),
 ("Difference, >= 90% minus others", v("r2b_hi_diff"), v("r2b_hi_diff_N")),
 ("With grid-specific linear trend", v("r2b_hi_trend"), v("r2b_hi_trend_N")),
 ("Placebo break in 2001 (per 1,000)", v("hi_fake"), ""),
 ("Binary contrast, 1997-2004 pre-period (per 1,000)", v("r2b_hi_bin"), v("r2b_hi_bin_N")),
 ("Binary contrast, 2002-04 pre-period (per 1,000)", v("r2b_hi_bin0204"), v("r2b_hi_bin0204_N")),
 ("Off-grid households dropped", v("r2d_hi_nooff"), v("r2d_hi_nooff_N")),
 ("Khyber Pakhtunkhwa dropped", v("r2d_hi_nokp"), v("r2d_hi_nokp_N")),
 ("Infant mortality", f"{v('hi_inf_b')} ({v('hi_inf_se')})", ""),
]
tab5 = "Table 5: Heterogeneity (neonatal deaths per 1,000, per percentage point of shortfall unless stated)\n\n| Specification | Coefficient (SE) | Births |\n|:--|--:|--:|\n" + \
    "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows5) + f"""

Notes: Panel A tests are from the research design document. Wealth is measured at interview. Appliance ownership: share of electrified households owning the item in the PSLM 2004-05 district round, standardized across districts. Panel C: wild bootstrap p of the main specification {v('hi_wcb')} (Rademacher) and {v('r2d_hi_webb')} (Webb), 40 clusters, 9,999 replications; crisis step beyond the linear dose {v('r2a_lin_hi_step')}; within-district permutation p {v('r2a_ri_hi_p')}; Holm-adjusted p across six heterogeneity splits (this split, urban, four provinces) {v('r2c_mt_hi_holm')}; unconnected identifying mothers {v('r2c_idm_hi_ng')}. Standard errors clustered by district.
"""

# ---------- Table 6: secondary outcomes ----------
tab6 = f"""Table A.1: Secondary outcomes (exploratory)

| Outcome | Coefficient (SE) | With grid x province trends | Districts >= 90% electrified: without trends; with trends | Mean | Observations |
|:--|--:|--:|--:|--:|--:|
| Panel A. MICS children under 5: electricity x shortfall over first 1,000 days | | | | | |
| Height-for-age z-score | {v('ch_haz_b')} ({v('ch_haz_se')}) | | | {v('ch_haz_mean')} | {v('ch_haz_N')} |
| Stunted (HAZ < -2) | {v('ch_stunted_b')} ({v('ch_stunted_se')}) | | | {v('ch_stunted_mean')} | {v('ch_stunted_N')} |
| Weight-for-height z-score | {v('ch_whz_b')} ({v('ch_whz_se')}) | | | {v('ch_whz_mean')} | {v('ch_whz_N')} |
| Diarrhoea, last 2 weeks | {v('ch_diarrhoea_b')} ({v('ch_diarrhoea_se')}) | | | {v('ch_diarrhoea_mean')} | {v('ch_diarrhoea_N')} |
| Panel B. PSLM households: grid x shortfall (3-year mean) | | | | | |
| BCG vaccination | {v('m_bcg_b')} ({v('m_bcg_se')}) | {v('p_bcg_trend')} | {v('r2f_bcg_hi')}; {v('r2f_bcg_hitr')} | {v('p_bcg_mean')} | {v('pslm_n_children')} |
| Measles vaccination | {v('m_measles_b')} ({v('m_measles_se')}) | {v('p_measles_trend')} | {v('r2f_measles_hi')}; {v('r2f_measles_hitr')} | {v('p_measles_mean')} | |
| Diarrhoea, last 30 days | {v('m_diarr_b')} ({v('m_diarr_se')}) | {v('p_diarr_trend')} | {v('r2f_diarr_hi')}; {v('r2f_diarr_hitr')} | {v('p_diarr_mean')} | |
| Prenatal care, last birth | {v('m_prenatal_b')} ({v('m_prenatal_se')}) | {v('p_prenatal_trend')} | {v('r2f_prenatal_hi')}; {v('r2f_prenatal_hitr')} | {v('p_prenatal_mean')} | {v('pslm_n_women')} |
| Facility delivery, last birth | {v('m_facility_b')} ({v('m_facility_se')}) | {v('p_facility_trend')} | {v('r2f_facility_hi')}; {v('r2f_facility_hitr')} | {v('p_facility_mean')} | |
| Doctor or nurse at delivery | {v('m_skilled_b')} ({v('m_skilled_se')}) | {v('p_skilled_trend')} | {v('r2f_skilled_hi')}; {v('r2f_skilled_hitr')} | {v('p_skilled_mean')} | |

Notes: Panel A: nine MICS rounds 2010-2020; district x survey x birth-year, electricity x survey and age-in-months x survey fixed effects; electricity from any source because MICS4 and MICS5 do not separate grid from off-grid; Balochistan 2010 anthropometry excluded (about 31% of measured children fail WHO plausibility flags). Panel B: seven PSLM district rounds 2004-05 to 2019-20, a repeated cross-section; the fourth column reports the estimate in districts at least 90% electrified in 2004-05 without grid x province trends, then with them; district x round and grid x province fixed effects; measles and diarrhoea from 2006-07; observations are records in the file. Standard errors clustered by district.
"""

# ---------- Table 7: deaths ----------
tab7 = f"""Table 6: Implied neonatal deaths and their value

| | Pre-specified point estimate | Upper 95% bound | Minimum detectable effect |
|:--|--:|--:|--:|
| Crisis effect, per 1,000 births | {v('jump_nn')} | {v('jumphi_nn')} | {v('mde_nn')} |
| Share of neonatal deaths in connected households (%) | {v('r2c_w_pt_share')} | {v('r2c_w_ub_share')} | {v('r2c_w_mde_share')} |
| Neonatal deaths per year | {v('r2c_w_pt_deaths')} | {v('r2c_w_ub_deaths')} | {v('r2c_w_mde_deaths')} |
| Value, VSL = 160 x income per head (billion int. $) | {v('r2c_w_pt_v160')} | {v('r2c_w_ub_v160')} | {v('r2c_w_mde_v160')} |
| Value, VSL = 100 x income per head | {v('r2c_w_pt_v100')} | {v('r2c_w_ub_v100')} | {v('r2c_w_mde_v100')} |
| Value, US VSL, income elasticity 1.5 | {v('r2c_w_pt_vus')} | {v('r2c_w_ub_vus')} | {v('r2c_w_mde_vus')} |

Notes: Deaths per year = effect per 1,000 x {v('r2c_w_births')} million births (Pakistan, 2015) x {v('share_grid')}% of births in grid-connected households. Values use the three default rules of Robinson, Hammitt and O'Keeffe (2019) with gross national income per head of {v('r2c_w_gni')} international dollars (2015, PPP) and, for the third rule, a US value of $9.4 million and US income per head of $57,900 (2015). Values are per year, undiscounted, and treat a neonatal death like any other death. Shares divide by the MICS neonatal mortality rate of connected households, which understates true mortality (Section 4.1), so they overstate the share of all neonatal deaths.
"""


# ---------- Table 8: PDHS replication ----------
rows8 = [
 ("Pooled, grid x shortfall (per pp)", v("pd_pool"), v("pd_pool_N")),
 ("Pooled, crisis effect (21.3 pp), per 1,000 [95% CI]", f"{v('pd_pool_jump')} [{v('pd_pool_jump_lo')}, {v('pd_pool_jump_hi')}]", ""),
 ("Pooled, binary 2008-2017 vs 1997-2004 (per 1,000)", v("pd_pool_bin"), v("pd_pool_bin_N")),
 ("Pooled, survey weights", v("pd_pool_w"), v("pd_pool_w_N")),
 ("Pooled, infant mortality (per pp)", v("pd_pool_inf"), v("pd_pool_inf_N")),
 ("PDHS 2006-07 only", v("pd_s2006"), v("pd_s2006_N")),
 ("PDHS 2012-13 only (province x birth-year FE)", v("pd_s2012"), v("pd_s2012_N")),
 ("PDHS 2017-18 only", v("pd_s2017"), v("pd_s2017_N")),
 ("PDHS 2006-07: placebo break in 2001, births 1997-2004 (per 1,000)", v("pd_s06_fake"), v("pd_s06_fake_N")),
 ("PDHS 2006-07: births 2005-07 vs 1997-2004 (per 1,000)", v("pd_s06_onset"), v("pd_s06_onset_N")),
 ("PDHS 2012-13: births 2008-12 vs 1997-2004 (per 1,000)", v("pd_s12_bin"), v("pd_s12_bin_N")),
 ("PDHS 2012-13: births 2008-12 vs 2002-04 (per 1,000)", v("pd_s12_bin0204"), v("pd_s12_bin0204_N")),
 ("Pooled event study: pre-trend p; crisis bins vs 2003-05 [95% CI]", f"{v('pd_es_pre_p')}; {v('pd_es_crisis')}", ""),
]
tab8 = "Table 5: Replication in the Pakistan Demographic and Health Surveys (neonatal deaths per 1,000)\n\n| Specification | Coefficient (SE) | Births |\n|:--|--:|--:|\n" + \
    "\n".join(f"| {a} | {b} | {c} |" for a, b, c in rows8) + f"""

Notes: PDHS 2006-07, 2012-13 and 2017-18 births recodes, four provinces, births 1997-2018; neonatal mean {v('pd_mean_nn')} per 1,000. Electricity at interview from any source. Mother fixed effects and district x birth-year fixed effects (2006-07 districts from GPS clusters, 2017-18 from district names) or province x birth-year fixed effects (2012-13). Same controls, exposure windows and censoring as Table 2. Standard errors clustered by district (by survey cluster for 2012-13).
"""

# ---------- Appendix tables ----------
taba1 = f"""Table A.2: District night-time lights, pre-crisis grid dependence and distribution-company losses

| | Coefficient (SE) | p |
|:--|--:|--:|
| ln(sum of lights) on pre-crisis grid share x shortfall | {v('nl_ln_b')} ({v('nl_ln_se')}) | |
| Lit share on pre-crisis grid share x shortfall | {v('nl_lit_b')} ({v('nl_lit_se')}) | {v('nl_lit_p')} |
| Pre-2006 trend: grid share x year (ln lights) | {v('nl_pretrend_b')} | {v('nl_pretrend_p')} |
| Lit share on shortfall x high-loss company (Design A validation) | {v('val_lit_share_b')} ({v('val_lit_share_se')}) | {v('val_lit_share_p')} |
| ln(sum of lights) on shortfall x high-loss company | {v('val_ln_lights_b')} ({v('val_ln_lights_se')}) | {v('val_ln_lights_p')} |

Notes: {v('nl_D')} districts, 1997-2019 ({v('nl_N')} district-years). District and province x year fixed effects. Harmonized DMSP-VIIRS lights. Standard errors clustered by district. Because lights neither respond to the shortfall nor follow parallel pre-trends, the planned use of lights as a measure of delivered supply was dropped.
"""
q = list(csv.DictReader(open(OUT / "rev_quality_by_survival.csv", newline="")))
qd = {(r["grid"], r["period3"]): r for r in csv.DictReader(open(OUT / "rev_quality_deaths.csv", newline=""))}
per = {"1": "1997-2004", "2": "2005-2007", "3": "2008-2018"}
lines = []
for gg in ["0", "1"]:
    for p in ["1", "2", "3"]:
        al = [r for r in q if r["grid"] == gg and r["period3"] == p and r["died"] == "0"][0]
        de = [r for r in q if r["grid"] == gg and r["period3"] == p and r["died"] == "1"][0]
        d = qd[(gg, p)]
        lines.append(f"| {'Grid' if gg == '1' else 'Not grid'} | {per[p]} | {T(f(al['female'], 1, 100))} | {T(f(de['female'], 1, 100))} | "
                     f"{T(f(de['dob_imputed'], 1, 100))} | {T(f(d['day0'], 1, 100))} | {T(f(d['enn_share'], 1, 100))} | {T(f(d['births'], 0))} |")
taba2 = ("Table A.3: Birth-history data quality by grid status and period\n\n"
         "| Household | Birth years | Female, survivors (%) | Female, died (%) | Imputed birth date, died (%) | Day-0 share of neonatal deaths (%) | Early-neonatal share of neonatal deaths (%) | Births |\n"
         "|:--|:--|--:|--:|--:|--:|--:|--:|\n" + "\n".join(lines) + "\n\nNotes: Neonatal analysis sample. Early neonatal: deaths at 0-6 days.\n")
es = list(csv.DictReader(open(OUT / "eventstudy_binned_nn1000.csv", newline="")))
lab = {"1": "1997-99", "2": "2000-02", "3": "2003-05 (base)", "4": "2006-07", "5": "2008-10", "6": "2011-13", "7": "2014-16", "8": "2017-18"}
eslines = []
inv = {"1997-99": "1", "2000-02": "2", "2003-05": "3", "2006-07": "4", "2008-10": "5", "2011-13": "6", "2014-16": "7", "2017-18": "8"}
for r in es:
    k = inv.get(r["period"], r["period"])
    key = {"1": "hi_es1", "2": "hi_es2", "4": "hi_es4", "5": "hi_es5", "6": "hi_es6", "7": "hi_es7", "8": "hi_es8"}.get(k)
    se = "" if r["se"] in ("", ".") else f" ({T(f(r['se'], 1))})"
    eslines.append(f"| {lab[k]} | {T(f(r['b'], 1))}{se} | {v(key) if key else '0.0'} | {v('r2c_bin' + k + '_n')} | {v('r2c_bin' + k + '_n_ng')} | {v('r2c_bin' + k + '_nhi_ng')} |")
taba3 = ("Table A.4: Event-study coefficients, neonatal deaths per 1,000 (grid minus not grid, relative to 2003-05)\n\n"
         "| Birth period | All districts | Districts >= 90% electrified | Births | Unconnected births | Unconnected births, >= 90% districts |\n|:--|--:|--:|--:|--:|--:|\n" + "\n".join(eslines) +
         f"\n\nNotes: Mother and district x birth-year fixed effects; standard errors clustered by district in parentheses. Pre-trend tests: p = {v('es_pre_nn1000')} (all) and {v('hi_pre_p')} (>= 90%). Joint test of the 2008-16 bins in the >= 90% districts: p = {v('hi_post_p')}.\n")

plan = [
 ("Design document", "Neonatal and infant mortality, equation (1), national fiscal-year series", "Reported", "Table 2"),
 ("Design document", "Event study; test that coefficients track the shortfall", "Reported; dose restriction rejected", "Figure 2, Table 3"),
 ("Design document", "Larger effects for poorer households", "Reported; opposite sign (p < 0.05)", "Table 5"),
 ("Design document", "Larger effects when the birth month is hot", "Reported", "Table 5; Section 6.5"),
 ("Design document", "Connected x wealth quintile x year controls", "Reported (within-year variation only); common wealth, education and urban paths added", "Table 4"),
 ("Design document", "Connected x urban x year controls", "Reported as district x urban x year", "Table 4"),
 ("Design document", "Births within 10 years of interview", "Reported (15 years also shown)", "Table 4"),
 ("Design document", "Restrict to mothers whose earliest birth predates the crisis", "Reported", "Table 4"),
 ("Design document", "Selective fertility", "Reported: spacing, probability of a further birth within 24 and 36 months, and last-birth check", "Section 6.6"),
 ("Design document", "Sex ratio as a placebo outcome", "Reported as balance by survival status", "Section 6.6"),
 ("Design document", "Dropping Karachi and Lahore", "Reported", "Table 4"),
 ("Design document", "Exposure windows of 6, 9 and 12 months", "Reported", "Table 4"),
 ("Design document", "12-month censoring of neonatal outcomes", "Reported; main uses 2 months", "Table 4"),
 ("Design document", "Romano-Wolf adjustment across outcomes", f"Replaced by Holm across the two primary outcomes (adjusted p = {v('r2c_holm_prim_nn')} and {v('r2c_holm_prim_inf')})", "Deviation"),
 ("Design document", "Night-time lights as delivered supply, instrumented", "Dropped: lights do not respond to the shortfall", "Table A.2"),
 ("Design document", "Welfare number", "Reported", "Table 6"),
 ("Design document", "District-exposure design for anthropometry and immunization", "Replaced by child-level and PSLM designs", "Table A.1"),
 ("Design document", "ERA5 temperature; full basic immunization", "NASA POWER; BCG and measles", "Deviation"),
 ("Design A plan", "Validation, triple interaction, wild bootstrap and all listed checks", "Reported", "Table A.6"),
 ("Design B plan", "Triple interaction, Karachi exclusion, no-electricity placebo, Holm", "Reported; specification corrected", "Section 6.5, Table A.6"),
 ("Added in review", "Binary contrast; 2002-04 pre-period; break-date scan; Rambachan-Roth; randomization inference", "Reported", "Tables 2 and 3"),
 ("Added in review", "Two-way clustering; year-month FE; trends; province estimates; reweighting; connection probability; energy series", "Reported", "Table 4"),
 ("Added in review", ">= 90% electrified districts and thresholds; urban; appliances", "Reported as exploratory", "Table 5, Table A.7"),
]
taba4 = ("Table A.5: Planned and reported analyses\n\n| Source | Analysis | Status | Where |\n|:--|:--|:--|:--|\n" +
         "\n".join(f"| {a} | {b} | {c} | {d} |" for a, b, c, d in plan) + "\n\nNotes: The design document was written before estimation but not externally registered; the two extension plans were hashed and time-stamped before estimation.\n")

taba5 = f"""Table A.6: Items in the two pre-analysis plans

| Item | Neonatal | Infant |
|:--|--:|--:|
| Design A: validation, lit share on shortfall x high-loss (p) | {v('val_lit_share_b')} ({v('val_lit_share_p')}) | |
| Design A: validation, year FE only (p) | {v('val_lit_share_yfe_b')} ({v('val_lit_share_yfe_p')}) | |
| Design A: validation event-study pre-trend p | {v('val_es_pre_p')} | |
| Design A: triple interaction b2 (SE) | {v('dA_nn1000_b2')} ({v('dA_nn1000_se2')}) | {v('dA_inf1000_b2')} ({v('dA_inf1000_se2')}) |
| Design A: company-level wild bootstrap p | {v('dA_nn1000_wcb')} | {v('dA_inf1000_wcb')} |
| Design A: continuous loss rate | {v('dA_cont_nn1000')} | {v('dA_cont_inf1000')} |
| Design A: with grid x province trends | {v('dA_ptrend_nn1000')} | {v('dA_ptrend_inf1000')} |
| Design A: excluding TESCO and flagged districts | {v('dA_notesco_nn1000')} | {v('dA_notesco_inf1000')} |
| Design A: off-grid placebo | {v('dA_plac_nn1000')} | {v('dA_plac_inf1000')} |
| Design A: balance p (female; multiple) | {v('dA_bal_female_p')}; {v('dA_bal_multiple_p')} | |
| Design A: event-study pre-trend p | {v('dA_es_pre')} | |
| Design B, plan specification: c3 (SE) | {v('hp_c3')} | |
| Design B, plan specification: Karachi excluded | {v('hp_kar')} | |
| Design B, plan specification: no-electricity placebo | {v('hp_noel')} | |
| Design B, corrected: c3 (SE) | {v('heat40_c3')} ({v('heat40_se')}) | |
| Design B, corrected: Karachi excluded | {v('r2e_hb_nokar')} | |
| Design B, corrected: no-electricity placebo | {v('r2e_hb_noel')} | |
| Design B, corrected: 38 C threshold | {v('heat38_c3')} ({v('heat38_se')}) | |
| Holm-adjusted p, Designs A and B | {v('holm_min')} | |
| Exploratory: days above district 95th percentile of Tmax | {v('r2e_hb_p95d')} | |
| Exploratory: days above district 95th percentile of wet-bulb temperature | {v('r2e_hb_wb95d')} | |
| Exploratory: days >= 40 C in the 270 days before birth | {v('r2e_hb_preg40d')} | |

Notes: Design A interacts grid x shortfall with an indicator for distribution companies with losses of at least 20% in 2016-17. Design B interacts grid x monthly shortfall with hot days in the 30 days from birth. Coefficients in deaths per 1,000; standard errors clustered by district in parentheses.
"""

thr = [50, 55, 60, 65, 70, 75, 80, 85, 90, 95]
taba6 = ("Table A.7: Estimates by pre-crisis electrification threshold (neonatal deaths per 1,000, per percentage point)\n\n"
         "| Districts with 2004-05 grid lighting at least | Coefficient (SE) | p |\n|:--|--:|--:|\n" +
         "\n".join(f"| {c}% | {v(f'r2d_thr{c}')} | {v(f'r2d_thr{c}_p')} |" for c in thr) +
         "\n\nNotes: Equation (1) estimated on districts at or above each threshold. Standard errors clustered by district.\n")


# ---------- Table A.8: closest studies ----------
closest = [
 ("Burlando (2014a)", "Zanzibar, 2008", "Month-long blackout", "Birth weight", "Before-after by exposure intensity", "Lower birth weight"),
 ("Burlando (2014b)", "Zanzibar, 2008", "Month-long blackout", "Births", "Village comparison", "More births nine months later"),
 ("Chen et al. (2019)", "Gujarat, India", "Near-continuous village supply", "Vaccination, antenatal care", "Difference-in-differences", "Higher service use"),
 ("Koroglu et al. (2019)", "Maharashtra, India", "Outage frequency and duration", "Institutional delivery", "Survey linked to utility outage data", "Lower service use"),
 ("Apenteng et al. (2018)", "Ghana", "Outages at facilities", "In-facility mortality", "Facility panel", "Higher mortality"),
 ("Gehringer et al. (2018)", "Cape Town, South Africa", "Load-shedding days", "Paediatric admissions", "Time series", "Higher admissions"),
 ("Sargsyan and Turdaliev (2024)", "Kyrgyz Republic", "Frequent outages", "Child anthropometry", "Panel with matching", "Worse growth"),
 ("Anderson and Bell (2012)", "New York, 2003", "City-wide blackout", "All-cause mortality", "Time series", "Higher mortality"),
 ("This paper", "Pakistan, 1997-2018", "Decade of national rationing", "Neonatal and infant mortality", "Sibling difference-in-differences", "No detectable effect; bound"),
]
taba8 = ("Table A.8: Closest studies of electricity reliability and early-life health\n\n"
         "| Study | Setting | Exposure | Outcome | Design | Finding |\n|:--|:--|:--|:--|:--|:--|\n" +
         "\n".join("| " + " | ".join(r) + " |" for r in closest) +
         "\n\nNotes: Studies of supply interruptions and health identified in the literature search; full references in the reference list.\n")

fig1 = "![Figure 1: Load shed at peak as a share of computed peak demand, NTDC system: fiscal-year annual peaks (black) and monthly series (grey), 1996-97 to 2023-24. Source: NTDC Power System Statistics 2024, Tables 1.9, 3.1 and 3.2.](../Data_v2/output/figures/fig1_shortfall.png){width=95%}"
fig2 = ("![Figure 2a: Event study by birth year, neonatal mortality. Grid-connected minus not grid-connected births relative to 2004, the last year before the shortfall began to rise, with mother and district x birth-year fixed effects and 95% confidence intervals; dotted lines mark the 2005-07 transition.](../Data_v2/output/figures/eventstudy_yearly_nn1000_clean.png){width=95%}\n\n"
        "![Figure 2b: Binned event study, neonatal mortality, relative to 2003-05.](../Data_v2/output/figures/eventstudy_binned_nn1000_clean.png){width=95%}\n\n"
        "![Figure 2c: Binned event study, infant mortality, relative to 2003-05.](../Data_v2/output/figures/eventstudy_binned_inf1000_clean.png){width=95%}")

bib = {
 "burgess2020": "R. Burgess, M. Greenstone, N. Ryan, A. Sudarshan, The consequences of treating electricity as a right, J. Econ. Perspect. 34 (1) (2020) 145-169. https://doi.org/10.1257/jep.34.1.145",
 "greenstone2024": "M. Greenstone, The economics of the global energy challenge, AEA Pap. Proc. 114 (2024) 1-30. https://doi.org/10.1257/pandp.20241000",
 "wolfram2012": "C. Wolfram, O. Shelef, P. Gertler, How will energy demand develop in the developing world?, J. Econ. Perspect. 26 (1) (2012) 119-138. https://doi.org/10.1257/jep.26.1.119",
 "dinkelman2011": "T. Dinkelman, The effects of rural electrification on employment: New evidence from South Africa, Am. Econ. Rev. 101 (7) (2011) 3078-3108. https://doi.org/10.1257/aer.101.7.3078",
 "lipscomb2013": "M. Lipscomb, A.M. Mobarak, T. Barham, Development effects of electrification: Evidence from the topographic placement of hydropower plants in Brazil, Am. Econ. J. Appl. Econ. 5 (2) (2013) 200-231. https://doi.org/10.1257/app.5.2.200",
 "lee2020": "K. Lee, E. Miguel, C. Wolfram, Experimental evidence on the economics of rural electrification, J. Polit. Econ. 128 (4) (2020) 1523-1565. https://doi.org/10.1086/705417",
 "burlig2024": "F. Burlig, L. Preonas, Out of the darkness and into the light? Development effects of rural electrification, J. Polit. Econ. 132 (9) (2024) 2937-2971. https://doi.org/10.1086/730204",
 "lewis2020": "J. Lewis, E. Severnini, Short- and long-run impacts of rural electrification: Evidence from the historical rollout of the U.S. power grid, J. Dev. Econ. 143 (2020) 102412. https://doi.org/10.1016/j.jdeveco.2019.102412",
 "chakravorty2014": "U. Chakravorty, M. Pelli, B. Ural Marchand, Does the quality of electricity matter? Evidence from rural India, J. Econ. Behav. Organ. 107 (2014) 228-247. https://doi.org/10.1016/j.jebo.2014.04.011",
 "allcott2016": "H. Allcott, A. Collard-Wexler, S.D. O'Connell, How do electricity shortages affect industry? Evidence from India, Am. Econ. Rev. 106 (3) (2016) 587-624. https://doi.org/10.1257/aer.20140389",
 "fishervanden2015": "K. Fisher-Vanden, E.T. Mansur, Q. Wang, Electricity shortages and firm productivity: Evidence from China's industrial firms, J. Dev. Econ. 114 (2015) 172-188. https://doi.org/10.1016/j.jdeveco.2015.01.002",
 "alby2013": "P. Alby, J.-J. Dethier, S. Straub, Firms operating under electricity constraints in developing countries, World Bank Econ. Rev. 27 (1) (2013) 109-132. https://doi.org/10.1093/wber/lhs018",
 "steinbuks2010": "J. Steinbuks, V. Foster, When do firms generate? Evidence on in-house electricity supply in Africa, Energy Econ. 32 (3) (2010) 505-514. https://doi.org/10.1016/j.eneco.2009.10.012",
 "hardy2021": "M. Hardy, J. McCasland, Lights off, lights on: The effects of electricity shortages on small firms, World Bank Econ. Rev. 35 (1) (2021) 19-33. https://doi.org/10.1093/wber/lhz028",
 "grainger2019": "C. Grainger, F. Zhang, Electricity shortages and manufacturing productivity in Pakistan, Energy Policy 132 (2019) 1000-1008. https://doi.org/10.1016/j.enpol.2019.05.040",
 "chen2019": "Y.J. Chen, N. Chindarkar, Y. Xiao, Effect of reliable electricity on health facilities, health information, and child and maternal health services utilization: Evidence from rural Gujarat, India, J. Health Popul. Nutr. 38 (2019) 7. https://doi.org/10.1186/s41043-019-0164-6",
 "fujii2018": "T. Fujii, A.S. Shonchoy, S. Xu, Impact of electrification on children's nutritional status in rural Bangladesh, World Dev. 102 (2018) 315-330. https://doi.org/10.1016/j.worlddev.2017.07.016",
 "barron2017": "M. Barron, M. Torero, Household electrification and indoor air pollution, J. Environ. Econ. Manag. 86 (2017) 81-92. https://doi.org/10.1016/j.jeem.2017.07.007",
 "geruso2018": "M. Geruso, D. Spears, Heat, humidity, and infant mortality in the developing world, NBER Working Paper 24870, National Bureau of Economic Research, Cambridge, MA, 2018.",
 "banerjee2020": "R. Banerjee, R. Maharaj, Heat, infant mortality, and adaptation: Evidence from India, J. Dev. Econ. 143 (2020) 102378. https://doi.org/10.1016/j.jdeveco.2019.102378",
 "barreca2016": "A. Barreca, K. Clay, O. Deschenes, M. Greenstone, J.S. Shapiro, Adapting to climate change: The remarkable decline in the US temperature-mortality relationship over the twentieth century, J. Polit. Econ. 124 (1) (2016) 105-159. https://doi.org/10.1086/684582",
 "anderson2012": "G.B. Anderson, M.L. Bell, Lights out: Impact of the August 2003 power outage on mortality in New York, NY, Epidemiology 23 (2) (2012) 189-193. https://doi.org/10.1097/EDE.0b013e318245c61c",
 "gibson2021": "J. Gibson, S. Olivia, G. Boe-Gibson, C. Li, Which night lights data should we use in economics, and where?, J. Dev. Econ. 149 (2021) 102602. https://doi.org/10.1016/j.jdeveco.2020.102602",
 "ntdc2024": "National Transmission and Despatch Company, Power System Statistics 2024, 49th ed., NTDC, Lahore, 2024. https://ntdc.gov.pk/planning-power (accessed 8 December 2026).",
 "ntdc2021": "National Transmission and Despatch Company, Power System Statistics, 45th ed., NTDC, Lahore, March 2021. https://ntdc.gov.pk/planning-power (accessed 8 December 2026).",
 "mics": "[dataset] UNICEF, Bureaus of Statistics of Punjab, Sindh, Khyber Pakhtunkhwa and Balochistan, Multiple Indicator Cluster Surveys: Punjab 2017-18, Sindh 2018-19, Khyber Pakhtunkhwa 2019, Balochistan 2019-20, and earlier provincial rounds 2010-2017, UNICEF MICS. https://mics.unicef.org (accessed 8 December 2026).",
 "sbos2021": "Sindh Bureau of Statistics, UNICEF, MICS Sindh 2018-19 statistical snapshot: Child mortality, Sindh Bureau of Statistics, Karachi, 2021. https://sbos.sindh.gov.pk (accessed 8 December 2026).",
 "pdhs2019": "National Institute of Population Studies, ICF, Pakistan Demographic and Health Survey 2017-18, NIPS and ICF, Islamabad and Rockville, MD, 2019.",
 "pslm": "[dataset] Pakistan Bureau of Statistics, Pakistan Social and Living Standards Measurement Survey, district rounds 2004-05 to 2019-20. https://www.pbs.gov.pk/pslm-3/ (accessed 8 December 2026).",
 "li2020": "X. Li, Y. Zhou, M. Zhao, X. Zhao, A harmonized global nighttime light dataset 1992-2018, Sci. Data 7 (2020) 168. https://doi.org/10.1038/s41597-020-0510-y",
 "nasapower": "[dataset] NASA Langley Research Center, Prediction Of Worldwide Energy Resources (POWER) Project, Daily API v2.10.5, parameter T2M_MAX (MERRA-2 based). https://power.larc.nasa.gov (accessed 8 December 2026).",
 "ocha": "[dataset] World Food Programme, UN OCHA, Pakistan subnational administrative boundaries, Humanitarian Data Exchange. https://data.humdata.org/dataset/cod-ab-pak (accessed 8 December 2026).",
 "gpss2020": "P. Goldsmith-Pinkham, I. Sorkin, H. Swift, Bartik instruments: What, when, why, and how, Am. Econ. Rev. 110 (8) (2020) 2586-2624. https://doi.org/10.1257/aer.20181047",
 "rambachan2023": "A. Rambachan, J. Roth, A more credible approach to parallel trends, Rev. Econ. Stud. 90 (5) (2023) 2555-2591. https://doi.org/10.1093/restud/rdad018",
 "cgm2008": "A.C. Cameron, J.B. Gelbach, D.L. Miller, Bootstrap-based improvements for inference with clustered errors, Rev. Econ. Stat. 90 (3) (2008) 414-427. https://doi.org/10.1162/rest.90.3.414",
 "roodman2019": "D. Roodman, M.O. Nielsen, J.G. MacKinnon, M.D. Webb, Fast and wild: Bootstrap inference in Stata using boottest, Stata J. 19 (1) (2019) 4-60. https://doi.org/10.1177/1536867X19830877",
 "correia2016": "S. Correia, Linear models with high-dimensional fixed effects: An efficient and feasible estimator, Working paper, 2016.",
 "solon2015": "G. Solon, S.J. Haider, J.M. Wooldridge, What are we weighting for?, J. Hum. Resour. 50 (2) (2015) 301-316. https://doi.org/10.3368/jhr.50.2.301",
 "cgs2024": "B. Callaway, A. Goodman-Bacon, P.H.C. Sant'Anna, Difference-in-differences with a continuous treatment, NBER Working Paper 32117, National Bureau of Economic Research, Cambridge, MA, 2024. https://doi.org/10.3386/w32117",
 "roth2022": "J. Roth, Pretest with caution: Event-study estimates after testing for parallel trends, Am. Econ. Rev. Insights 4 (3) (2022) 305-322. https://doi.org/10.1257/aeri.20210236",
 "robinson2019": "L.A. Robinson, J.K. Hammitt, L. O'Keeffe, Valuing mortality risk reductions in global benefit-cost analysis, J. Benefit-Cost Anal. 10 (S1) (2019) 15-50. https://doi.org/10.1017/bca.2018.26",
 "unwpp2024": "[dataset] United Nations, Department of Economic and Social Affairs, Population Division, World Population Prospects 2024. https://population.un.org/wpp/ (accessed 8 December 2026).",
 "wdi2026": "[dataset] World Bank, World Development Indicators, GNI per capita, PPP (current international $), NY.GNP.PCAP.PP.CD. https://data.worldbank.org (accessed 8 December 2026).",
 "nepra2024": "National Electric Power Regulatory Authority, Order in the matter of show cause notice issued to Peshawar Electric Supply Company regarding load-shedding on the basis of AT&C losses, NEPRA, Islamabad, 3 April 2024. https://nepra.org.pk (accessed 8 December 2026).",
 "repo": "[dataset] M.S. Najmi, M.H. Haroon, Replication package: Electricity rationing and early-life mortality in Pakistan, GitHub, 2026. https://github.com/MuhammadShahwaliNajmi/electricity-rationing-mortality-pakistan",
 "abadie2020": "A. Abadie, Statistical nonsignificance in empirical economics, Am. Econ. Rev. Insights 2 (2) (2020) 193-208. https://doi.org/10.1257/aeri.20190252",
 "ahmad2025": "H.F. Ahmad, A. Ali, R. Meeks, Z. Wang, J. Younas, Down to the wire: Leveraging technology to improve electric utility cost recovery, Am. Econ. J. Appl. Econ. 17 (4) (2025) 60-99. https://doi.org/10.1257/app.20230468",
 "bacon2019": "R. Bacon, Learning from power sector reform: The case of Pakistan, Policy Research Working Paper 8842, World Bank, Washington, DC, 2019. https://doi.org/10.1596/1813-9450-8842",
 "baird2011": "S. Baird, J. Friedman, N. Schady, Aggregate income shocks and infant mortality in the developing world, Rev. Econ. Stat. 93 (3) (2011) 847-856. https://doi.org/10.1162/REST_a_00084",
 "bhalotra2010": "S. Bhalotra, Fatal fluctuations? Cyclicality in infant mortality in India, J. Dev. Econ. 93 (1) (2010) 7-19. https://doi.org/10.1016/j.jdeveco.2009.03.006",
 "burlando2014a": "A. Burlando, Transitory shocks and birth weights: Evidence from a blackout in Zanzibar, J. Dev. Econ. 108 (2014) 154-168. https://doi.org/10.1016/j.jdeveco.2014.01.012",
 "burlando2014b": "A. Burlando, Power outages, power externalities, and baby booms, Demography 51 (4) (2014) 1477-1500. https://doi.org/10.1007/s13524-014-0316-7",
 "casey2020": "J.A. Casey, M. Fukurai, D. Hernandez, S. Balsari, M.V. Kiang, Power outages and community health: A narrative review, Curr. Environ. Health Rep. 7 (4) (2020) 371-383. https://doi.org/10.1007/s40572-020-00295-0",
 "irwin2020": "B.R. Irwin, K. Hoxha, K.A. Grepin, Conceptualising the effect of access to electricity on health in low- and middle-income countries: A systematic review, Glob. Public Health 15 (3) (2020) 452-473. https://doi.org/10.1080/17441692.2019.1695873",
 "koroglu2019": "M. Koroglu, B.R. Irwin, K.A. Grepin, Effect of power outages on the use of maternal health services: Evidence from Maharashtra, India, BMJ Glob. Health 4 (3) (2019) e001372. https://doi.org/10.1136/bmjgh-2018-001372",
 "apenteng2018": "B.A. Apenteng, S.T. Opoku, D. Ansong, E.A. Akowuah, E. Afriyie-Gyawu, The effect of power outages on in-facility mortality in healthcare facilities: Evidence from Ghana, Glob. Public Health 13 (5) (2018) 545-555. https://doi.org/10.1080/17441692.2016.1217031",
 "gehringer2018": "C. Gehringer, H. Rode, M. Schomaker, The effect of electrical load shedding on pediatric hospital admissions in South Africa, Epidemiology 29 (6) (2018) 841-847. https://doi.org/10.1097/EDE.0000000000000905",
 "sargsyan2024": "Y. Sargsyan, S. Turdaliev, Powering up child growth: The impact of electricity outages on children's anthropometric outcomes in the Kyrgyz Republic, East. Eur. Econ. 62 (4) (2024) 450-478. https://doi.org/10.1080/00128775.2023.2291382",
 "kazmi2019": "H. Kazmi, F. Mehmood, Z. Tao, Z. Riaz, J. Driesen, Electricity load-shedding in Pakistan: Unintended consequences, opportunities and policy recommendations, Energy Policy 128 (2019) 411-417. https://doi.org/10.1016/j.enpol.2019.01.017",
 "arshad2017": "N. Arshad, U. Ali, An analysis of the effects of residential uninterruptible power supply systems on Pakistan's power sector, Energy Sustain. Dev. 36 (2017) 16-21. https://doi.org/10.1016/j.esd.2016.09.004",
 "jamil2023": "F. Jamil, T. Islam, Outage-induced power backup choice in Pakistan, Util. Policy 82 (2023) 101589. https://doi.org/10.1016/j.jup.2023.101589",
 "pasha2013": "H.A. Pasha, W. Saleem, The impact and cost of power load shedding to domestic consumers, Pak. Dev. Rev. 52 (4) (2013) 355-373. https://doi.org/10.30541/v52i4ipp.355-373",
 "schady2010": "N. Schady, M.-F. Smitz, Aggregate economic shocks and infant mortality: New evidence for middle-income countries, Econ. Lett. 108 (2) (2010) 145-148. https://doi.org/10.1016/j.econlet.2010.03.017",
 "lewis2018": "J. Lewis, Infant health, women's fertility, and rural electrification in the United States, 1930-1960, J. Econ. Hist. 78 (1) (2018) 118-154. https://doi.org/10.1017/S0022050718000050",
 "roth2023": "J. Roth, P.H.C. Sant'Anna, A. Bilinski, J. Poe, What's trending in difference-in-differences? A synthesis of the recent econometrics literature, J. Econom. 235 (2) (2023) 2218-2244. https://doi.org/10.1016/j.jeconom.2023.03.008",
 "sharma2024": "S.P. Sharma, S. Desai, D. Barik, O.P. Sharma, Gone and forgotten? Predictors of birth history omissions in India, Demogr. Res. 50 (2024) 929-966. https://doi.org/10.4054/DemRes.2024.50.32",
 "helleringer2020": "S. Helleringer, L. Liu, Y. Chu, A. Rodrigues, A.B. Fisker, Biases in survey estimates of neonatal mortality: Results from a validation study in urban areas of Guinea-Bissau, Demography 57 (5) (2020) 1705-1726. https://doi.org/10.1007/s13524-020-00911-6",
 "lmw2020": "K. Lee, E. Miguel, C. Wolfram, Does household electrification supercharge economic development?, J. Econ. Perspect. 34 (1) (2020) 122-144. https://doi.org/10.1257/jep.34.1.122",
 "khanna2024": "S. Khanna, K. Rowe, The long-run value of electricity reliability in India, Resour. Energy Econ. 77 (2024) 101425. https://doi.org/10.1016/j.reseneeco.2024.101425",
 "dipoppa2024": "G. Dipoppa, S. Gulzar, Bureaucrat incentives reduce crop burning and child mortality in South Asia, Nature 634 (8036) (2024) 1125-1131. https://doi.org/10.1038/s41586-024-08046-z",
 "samad2016": "H.A. Samad, F. Zhang, Benefits of electrification and the role of reliability: Evidence from India, Policy Research Working Paper 7889, World Bank, Washington, DC, 2016. https://doi.org/10.1596/1813-9450-7889",
 "bhj2022": "K. Borusyak, P. Hull, X. Jaravel, Quasi-experimental shift-share research designs, Rev. Econ. Stud. 89 (1) (2022) 181-213. https://doi.org/10.1093/restud/rdab030",
 "miller2023": "D.L. Miller, N. Shenhav, M. Grosz, Selection into identification in fixed effects models, with application to Head Start, J. Hum. Resour. 58 (5) (2023) 1523-1566. https://doi.org/10.3368/jhr.58.5.0520-10930R1",
}

def render():
    s = (PAPER / "manuscript_template.md").read_text()
    for a, b in [("[TABLE 1]", tab1), ("[TABLE 2]", tab2), ("[TABLE ROB]", tab3), ("[TABLE INF]", tab4), ("[TABLE HET]", tab5),
                 ("[TABLE 7]", tab7), ("[FIGURE 1]", fig1), ("[FIGURE 2]", fig2)]:
        s = s.replace(a, b)
    # {{key}} inserts the registry value; {{key|d}} rounds it to d decimals for display only
    def fill(m):
        val = v(m.group(1))
        spec = m.group(2)
        if spec:
            kind, d = (spec[0], int(spec[1])) if spec[0] in "bs" else ("n", int(spec))
            if kind == "b":
                x = val.split()[0]
            elif kind == "s":
                x = val.split("(")[1].split(")")[0]
            else:
                x = val
            val = f"{float(x.replace(',', '')):.{d}f}"
            table_numbers.append(val)
        return val
    s = re.sub(r"\{\{([a-z0-9_A-Z]+)(?:\|([bs]?\d))?\}\}", fill, s)
    order = []
    def cite(m):
        out = []
        for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
            if k not in bib:
                sys.exit(f"Unknown citation {k}")
            if k not in order:
                order.append(k)
            out.append(str(order.index(k) + 1))
        return "[" + ",".join(out) + "]"
    s = re.sub(r"\[(@[^\]]+)\]", cite, s)
    refs = "\n\n".join(f"[{i+1}] {bib[k]}" for i, k in enumerate(order))
    s = s + "\n" + refs + "\n\n# Appendix A\n\n" + "\n".join([tab6, taba1, taba2, taba3, taba4, taba5, taba6, taba8])
    return s, sorted(set(bib) - set(order))

def audit(s, unused):
    rep = []
    body = s.split("# References")[0]
    rep.append(f"em dashes: {s.count(chr(8212))}")
    bold = re.findall(r"\*\*[^*]+\*\*", body)
    rep.append(f"bold in body: {len(bold)}")
    nw = len(s.split("# Abstract")[1].split("Keywords:")[0].split())
    rep.append(f"abstract words: {nw}")
    pool = set()
    for x in list(num.values()) + table_numbers:
        pool.update(re.findall(r"-?\d[\d,]*\.?\d*", x))
    pool = {p.lstrip("-") for p in pool}
    text = re.sub(r"\(\.\./Data_v2[^)]*\)|https?://\S+|\{width=\d+%\}", "", body)
    text = re.sub(r"\[\d+(,\d+)*\]", "", text)
    text = re.sub(r"^#+ [\d.]+ ", "# ", text, flags=re.M)
    text = re.sub(r"Section \d+(\.\d+)?|Table [A\d]+(\.\d+)?|Tables? [\d.]+(, [\d.]+)*( and [\d.]+)?|Figure \d+[ab]?|equation \(\d\)|\(\d\)", "", text)
    text = re.sub(r"\b(19|20)\d\d-(\d\d|\d{4})\b", "", text)
    text = re.sub(r"\b[A-Z]\d\d\b", "", text)
    toks = re.findall(r"\d[\d,]*\.?\d*", text)
    allow = {str(y) for y in range(1990, 2031)} | {str(i) for i in range(0, 13)} | {
        "15", "20", "24", "28", "30", "31", "38", "39", "42", "49", "45", "40", "54792", "1,000", "100", "100,000",
        "156", "1000", "999", "80", "85", "90", "95", "5", "0.13", "0.18", "2.10.5", "1-2", "13", "256",
        "0.24", "21.3", "22", "160", "1.5", "50", "54", "55", "0.5", "2.80", "9.4", "57,900", "270", "29", "32117", "0.07", "0.09", "0.12", "9,999", "26020306", "0.001", "60", "65", "24", "36", "1997-2002"}
    orphans = sorted({t.rstrip(".,") for t in toks} - pool - allow)
    rep.append(f"orphan numeric tokens: {orphans}")
    rep.append(f"unused bibliography entries: {unused}")
    return rep, nw, bold, orphans

s, unused = render()
rep, nw, bold, orphans = audit(s, unused)
(PAPER / "manuscript.md").write_text(s)
(PAPER / "audit_report.txt").write_text("\n".join(rep) + "\n")
print("\n".join(rep))
if s.count(chr(8212)) or bold or nw > 250:
    sys.exit("AUDIT FAILED")
subprocess.run(["pandoc", "manuscript.md", "-o", "manuscript.docx", "--resource-path", str(PAPER)], cwd=PAPER, check=True)
print("wrote", PAPER / "manuscript.docx")
