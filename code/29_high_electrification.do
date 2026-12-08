* 29_high_electrification.do
* Follow-up to the reviewer-requested misclassification check (R2 M2a, R3 M5): in districts with >= 90%
* grid lighting in PSLM 2004-05 (2006-07 if missing), connection at interview is a good proxy for
* connection at birth. 25_revision.do found b = 0.677 (p = 0.037) there. Before interpreting it, apply the
* same diagnostics as the main estimate. This subsample was not pre-registered; it is reported as one of
* the review checks, with a Holm/Romano-Wolf caveat in the text.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_hiel_tmp.dta", replace
use "$ROOT/analysis/births_analysis.dta", clear
preserve
import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre
tempfile ex
save `ex'
restore
merge m:1 province dist_h using `ex', keep(match master) nogen
gen hi = elec_pre >= .90 & !missing(elec_pre)
gen nn1000 = 1000 * neonatal
gen inf1000 = 1000 * infant
gen grid_sf_nn = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"
egen td = tag(disth_id) if hi & sample_nn
count if td
post `H' ("hi_districts") ("Districts >= 90% electrified") ("`r(N)'") ("29")
quietly summarize grid if hi & sample_nn
post `H' ("hi_gridshare") ("Grid share of births in those districts (%)") ("`=string(100*r(mean), "%4.1f")'") ("29")
tab province if hi & sample_nn

* Main, infant, two-way clustering, wild bootstrap (FWL), crisis jump
reghdfe nn1000 grid_sf_nn `X' if sample_nn & hi, `FE'
local b = _b[grid_sf_nn]
local se = _se[grid_sf_nn]
post `H' ("hi_nn_b") ("Neonatal b") ("`=string(`b', "%5.3f")'") ("29")
post `H' ("hi_nn_se") ("SE") ("`=string(`se', "%5.3f")'") ("29")
post `H' ("hi_nn_p") ("p") ("`=string(2*ttail(e(df_r), abs(`b'/`se')), "%5.3f")'") ("29")
post `H' ("hi_nn_N") ("N") ("`=string(e(N), "%9.0fc")'") ("29")
lincom 21.3 * grid_sf_nn
post `H' ("hi_jump") ("Crisis jump (21.3 pp)") ("`=string(r(estimate), "%4.1f")'") ("29")
post `H' ("hi_jump_lo") ("CI low") ("`=string(r(lb), "%4.1f")'") ("29")
post `H' ("hi_jump_hi") ("CI high") ("`=string(r(ub), "%4.1f")'") ("29")
quietly summarize nn1000 if e(sample)
post `H' ("hi_mean") ("Mean neonatal per 1,000") ("`=string(r(mean), "%4.1f")'") ("29")
gen es = e(sample)
quietly reghdfe nn1000 `X' if es, absorb(mother_id disth_id#birth_year) resid(ry)
quietly reghdfe grid_sf_nn `X' if es, absorb(mother_id disth_id#birth_year) resid(rx)
quietly regress ry rx, noconstant vce(cluster disth_id)
boottest rx, reps(9999) seed(20261208) nograph
post `H' ("hi_wcb") ("Wild cluster bootstrap p") ("`=string(r(p), "%5.3f")'") ("29")
reghdfe nn1000 grid_sf_nn `X' if sample_nn & hi, absorb(mother_id disth_id#birth_year) vce(cluster disth_id birth_year)
post `H' ("hi_tw_p") ("Two-way clustered p") ("`=string(2*ttail(e(df_r), abs(_b[grid_sf_nn]/_se[grid_sf_nn])), "%5.3f")'") ("29")
reghdfe inf1000 grid_sf_inf `X' if sample_inf & hi, `FE'
post `H' ("hi_inf_b") ("Infant b") ("`=string(_b[grid_sf_inf], "%5.3f")'") ("29")
post `H' ("hi_inf_se") ("Infant SE") ("`=string(_se[grid_sf_inf], "%5.3f")'") ("29")
post `H' ("hi_inf_p") ("Infant p") ("`=string(2*ttail(e(df_r), abs(_b[grid_sf_inf]/_se[grid_sf_inf])), "%5.3f")'") ("29")

* Event study (base 2003-05) and placebo break
recode birth_year (1997/1999 = 1) (2000/2002 = 2) (2003/2005 = 3) (2006/2007 = 4) (2008/2010 = 5) ///
                  (2011/2013 = 6) (2014/2016 = 7) (2017/2018 = 8) (else = .), gen(period)
forvalues k = 1/8 {
    gen gp`k' = grid * (period == `k')
}
reghdfe nn1000 gp1 gp2 gp4 gp5 gp6 gp7 gp8 `X' if sample_nn & hi, `FE'
test gp1 gp2
post `H' ("hi_pre_p") ("Event study pre-trend p") ("`=string(r(p), "%5.3f")'") ("29")
test gp5 gp6 gp7
post `H' ("hi_post_p") ("Event study crisis bins joint p") ("`=string(r(p), "%5.3f")'") ("29")
foreach k in 1 2 4 5 6 7 8 {
    post `H' ("hi_es`k'") ("Event coefficient period `k'") ("`=string(_b[gp`k'], "%5.1f")' (`=string(_se[gp`k'], "%4.1f")')") ("29")
}
gen fake = grid * (birth_year >= 2001) if inrange(birth_year, 1997, 2005)
reghdfe nn1000 fake `X' if sample_nn & hi & inrange(birth_year, 1997, 2005), `FE'
post `H' ("hi_fake") ("Placebo break 2001") ("`=string(_b[fake], "%4.1f")' (`=string(_se[fake], "%4.1f")')") ("29")
* Same subsample, later pre-period
reghdfe nn1000 grid_sf_nn `X' if sample_nn & hi & birth_year >= 2002, `FE'
post `H' ("hi_from2002") ("Births 2002-2018") ("`=string(_b[grid_sf_nn], "%5.3f")' (`=string(_se[grid_sf_nn], "%5.3f")')") ("29")
* Balance in the subsample
reghdfe female grid_sf_nn if sample_nn & hi, `FE'
post `H' ("hi_bal_female") ("Balance female") ("`=string(_b[grid_sf_nn], "%7.5f")' (`=string(_se[grid_sf_nn], "%7.5f")')") ("29")
* Thresholds 85% and 95%
foreach c in 85 95 {
    reghdfe nn1000 grid_sf_nn `X' if sample_nn & elec_pre >= `c'/100 & !missing(elec_pre), `FE'
    post `H' ("hi`c'") ("Threshold `c'%") ("`=string(_b[grid_sf_nn], "%5.3f")' (`=string(_se[grid_sf_nn], "%5.3f")')") ("29")
}
postclose `H'
use "$ROOT/output/numbers_hiel_tmp.dta", clear
export delimited "$ROOT/output/numbers_hiel.csv", replace
list key value, clean noobs
