* 44_pdhs_analysis.do
* Independent replication in the Pakistan DHS 2006-07, 2012-13 and 2017-18 (births_pdhs.dta from
* 43_pdhs_build.py). Electricity at interview is v119 ("household has electricity"; grid and off-grid are not
* separated). Fixed effects: mother, and district x birth year where the district is known (2006-07 by GPS,
* 2017-18 by name) or province x birth year for 2012-13 (district codes not identifiable).
* (1) pooled replication of equation (1) and the binary contrast; (2) each survey separately;
* (3) PDHS 2006-07 as a short-recall pre-period test: placebo break in 2001 among births 1997-2004 recalled at
*     most 10 years later, and the onset (births 2005-07, shortfall 6-19%) against 1997-2004;
* (4) PDHS 2012-13: crisis births recalled within 5 years against 1997-2004;
* (5) pooled event study (bins as in the MICS analysis).
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_pdhs_tmp.dta", replace
capture program drop pb
program define pb
    args H key what v
    post `H' ("pd_`key'") ("`what'") ("`=string(_b[`v'], "%6.3f")' (`=string(_se[`v'], "%5.3f")')") ("44")
    post `H' ("pd_`key'_p") ("p") ("`=string(2*ttail(e(df_r), abs(_b[`v']/_se[`v'])), "%5.3f")'") ("44")
    post `H' ("pd_`key'_N") ("N") ("`=string(e(N), "%9.0fc")'") ("44")
    post `H' ("pd_`key'_lo") ("CI low") ("`=string(_b[`v'] - invttail(e(df_r), .025)*_se[`v'], "%6.2f")'") ("44")
    post `H' ("pd_`key'_hi") ("CI high") ("`=string(_b[`v'] + invttail(e(df_r), .025)*_se[`v'], "%6.2f")'") ("44")
end

use "$ROOT/analysis/births_pdhs.dta", clear
keep if inlist(province, "Punjab", "Sindh", "KP", "Balochistan")
drop if survey != "PDHS 2012-13" & dist_h == "None"
gen reg = cond(survey == "PDHS 2012-13", "P|" + province, dist_key)
gen clu = cond(survey == "PDHS 2012-13", survey + "|" + string(v001), dist_key)
egen reg_id = group(reg)
egen clu_id = group(clu)
egen mid = group(mother_id)
gen nn1000 = 1000 * neonatal
gen inf1000 = 1000 * infant
gen grid_sf = grid * sf_nn
gen grid_sfi = grid * sf_inf
gen bo = min(bord, 7)
gen mageb = min(max(floor((mage - 15) / 5), 0), 6)
local X "female multiple i.bo i.mageb i.birth_month"
local FE "absorb(mid reg_id#birth_year) vce(cluster clu_id)"
gen s_nn = !missing(nn1000, grid, sf_nn)
gen s_inf = !missing(inf1000, grid, sf_inf)
gen gc = grid * (birth_year >= 2008) if inrange(birth_year, 1997, 2004) | inrange(birth_year, 2008, 2017)

quietly count if s_nn
post `H' ("pd_N_nn") ("PDHS neonatal sample, four provinces") ("`=string(r(N), "%9.0fc")'") ("44")
quietly summarize nn1000 if s_nn
post `H' ("pd_mean_nn") ("Mean neonatal per 1,000") ("`=string(r(mean), "%4.1f")'") ("44")
quietly summarize grid if s_nn
post `H' ("pd_grid") ("Share with electricity (%)") ("`=string(100*r(mean), "%4.1f")'") ("44")

* (1) Pooled
reghdfe nn1000 grid_sf `X' if s_nn, `FE'
pb `H' pool "Pooled PDHS: grid x shortfall, neonatal" grid_sf
lincom 21.3 * grid_sf
post `H' ("pd_pool_jump") ("Crisis effect (21.3 pp)") ("`=string(r(estimate), "%4.1f")'") ("44")
post `H' ("pd_pool_jump_lo") ("CI low") ("`=string(r(lb), "%4.1f")'") ("44")
post `H' ("pd_pool_jump_hi") ("CI high") ("`=string(r(ub), "%4.1f")'") ("44")
reghdfe nn1000 gc `X' if s_nn, `FE'
pb `H' pool_bin "Pooled PDHS: binary 2008-2017 vs 1997-2004, neonatal" gc
reghdfe inf1000 grid_sfi `X' if s_inf, `FE'
pb `H' pool_inf "Pooled PDHS: grid x shortfall, infant" grid_sfi
reghdfe nn1000 grid_sf `X' [aw = wt] if s_nn, `FE'
pb `H' pool_w "Pooled PDHS, survey weights" grid_sf

* (2) By survey
foreach s in 2006 2012 2017 {
    local lab = cond(`s' == 2006, "PDHS 2006-07", cond(`s' == 2012, "PDHS 2012-13", "PDHS 2017-18"))
    reghdfe nn1000 grid_sf `X' if s_nn & survey == "`lab'", `FE'
    pb `H' s`s' "`lab': grid x shortfall" grid_sf
}

* (3) PDHS 2006-07: short-recall pre-period tests
gen fake01 = grid * (birth_year >= 2001) if inrange(birth_year, 1997, 2004)
reghdfe nn1000 fake01 `X' if s_nn & survey == "PDHS 2006-07", `FE'
pb `H' s06_fake "PDHS 2006-07: placebo break 2001, births 1997-2004 (per 1,000)" fake01
gen onset = grid * inrange(birth_year, 2005, 2007) if inrange(birth_year, 1997, 2007)
reghdfe nn1000 onset `X' if s_nn & survey == "PDHS 2006-07", `FE'
pb `H' s06_onset "PDHS 2006-07: births 2005-07 vs 1997-2004 (per 1,000)" onset

* (4) PDHS 2012-13: crisis births within 5 years of interview
reghdfe nn1000 gc `X' if s_nn & survey == "PDHS 2012-13", `FE'
pb `H' s12_bin "PDHS 2012-13: binary 2008-2012 vs 1997-2004 (per 1,000)" gc
gen gc0204 = grid * (birth_year >= 2008) if inrange(birth_year, 2002, 2004) | inrange(birth_year, 2008, 2017)
reghdfe nn1000 gc0204 `X' if s_nn & survey == "PDHS 2012-13", `FE'
pb `H' s12_bin0204 "PDHS 2012-13: binary vs 2002-04 (per 1,000)" gc0204

* (5) Pooled event study
recode birth_year (1997/1999 = 1) (2000/2002 = 2) (2003/2005 = 3) (2006/2007 = 4) (2008/2010 = 5) ///
                  (2011/2013 = 6) (2014/2016 = 7) (2017/2018 = 8) (else = .), gen(period)
forvalues k = 1/8 {
    gen gp`k' = grid * (period == `k')
}
reghdfe nn1000 gp1 gp2 gp4 gp5 gp6 gp7 gp8 `X' if s_nn, `FE'
test gp1 gp2
post `H' ("pd_es_pre_p") ("Pooled event study: pre-trend p") ("`=string(r(p), "%5.3f")'") ("44")
foreach k in 1 2 4 5 6 7 8 {
    post `H' ("pd_es`k'") ("Event coefficient period `k'") ("`=string(_b[gp`k'], "%5.1f")' (`=string(_se[gp`k'], "%4.1f")')") ("44")
}
lincom (gp5 + gp6 + gp7) / 3
post `H' ("pd_es_crisis") ("Crisis bins average relative to 2003-05") ("`=string(r(estimate), "%4.1f")' [`=string(r(lb), "%4.1f")', `=string(r(ub), "%4.1f")']") ("44")
postclose `H'
use "$ROOT/output/numbers_pdhs_tmp.dta", clear
export delimited "$ROOT/output/numbers_pdhs.csv", replace
list key value, clean noobs
