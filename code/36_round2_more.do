* 36_round2_more.do
* Second review round, remaining requests:
*  threshold curve for the high-electrification split (R4 M6b, R7 C1); subsample without off-grid controls,
*  without KP, Webb-weight bootstrap (R7 M2, R5 M4, R4 M3c); grid vs no electricity binary contrast and the
*  ordering none < off-grid < grid (R5 m4, R7 M2); Miller-Shenhav-Grosz reweighting of identifying mothers
*  (R4 M9, R7 M3); wealth-overlap sample (R5 M2b); wealth, education and urban by birth-year trends that are
*  common to grid and non-grid households (R4 M2c, R5 M2a); pre-crisis appliance stock as an intensity
*  modifier (R5 M6a, exploratory); treatment scaled by the probability of connection at birth (R4 M5b,
*  R5 M3a, R7 C2); neonatal window birth month and next month (R4 m3); 12-month censoring (R4 m5); birth
*  orders 2-4 (R4 M9c); mothers whose first birth predates 2005 (design document, threat 2); yearly event
*  study figure (R4 M1b).
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_round2d_tmp.dta", replace
capture program drop pb
program define pb
    args H key what v
    post `H' ("`key'") ("`what'") ("`=string(_b[`v'], "%6.3f")' (`=string(_se[`v'], "%5.3f")')") ("36")
    post `H' ("`key'_p") ("p") ("`=string(2*ttail(e(df_r), abs(_b[`v']/_se[`v'])), "%5.3f")'") ("36")
    post `H' ("`key'_N") ("N") ("`=string(e(N), "%9.0fc")'") ("36")
end

import delimited "$ROOT/analysis/shortfall_annual.csv", clear
keep fy_start shortfall_share
expand 12
bysort fy_start: gen m = _n
gen cmc = (fy_start - 1900) * 12 + 6 + m
gen sfm = 100 * shortfall_share
keep cmc sfm
tempfile mon
save `mon'
import delimited "$ROOT/analysis/elec_path_district_year.csv", clear varnames(1)
tempfile path
save `path'
import delimited "$ROOT/analysis/appliances_district.csv", clear varnames(1)
keep province dist_h fridge04 fan04
tempfile app
save `app'
import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre
tempfile ex
save `ex'

use "$ROOT/analysis/births_analysis.dta", clear
merge m:1 province dist_h using `ex', keep(match master) nogen
merge m:1 province dist_h using `app', keep(match master) nogen
gen hi = elec_pre >= .90 & !missing(elec_pre)
gen nn1000 = 1000 * neonatal
gen grid_sf_nn = grid * sf_nn_fy
gen gc17 = grid * (birth_year >= 2008) if inrange(birth_year, 1997, 2004) | inrange(birth_year, 2008, 2017)
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"

* Threshold curve
foreach c in 50 55 60 65 70 75 80 85 90 95 {
    quietly reghdfe nn1000 grid_sf_nn `X' if sample_nn & elec_pre >= `c'/100 & !missing(elec_pre), `FE'
    post `H' ("thr`c'") ("Threshold `c'%") ("`=string(_b[grid_sf_nn], "%5.3f")' (`=string(_se[grid_sf_nn], "%5.3f")')") ("36")
    post `H' ("thr`c'_p") ("p") ("`=string(2*ttail(e(df_r), abs(_b[grid_sf_nn]/_se[grid_sf_nn])), "%5.3f")'") ("36")
}

* Subsample variants
reghdfe nn1000 grid_sf_nn `X' if sample_nn & hi & offgrid != 1, `FE'
pb `H' hi_nooff "Subsample, off-grid households dropped" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & hi & province != "KP", `FE'
pb `H' hi_nokp "Subsample without KP" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & hi, absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
gen es = e(sample)
quietly reghdfe nn1000 `X' if es, absorb(mother_id disth_id#birth_year) resid(ry)
quietly reghdfe grid_sf_nn `X' if es, absorb(mother_id disth_id#birth_year) resid(rx)
quietly regress ry rx, noconstant vce(cluster disth_id)
boottest rx, reps(9999) seed(20261209) weight(webb) nograph
post `H' ("hi_webb") ("Wild bootstrap p, Webb weights, 40 clusters") ("`=string(r(p), "%5.3f")'") ("36")
drop es ry rx

* Grid vs no electricity, binary
reghdfe nn1000 gc17 `X' if sample_nn & offgrid != 1, `FE'
pb `H' none_bin "Grid vs no electricity, binary" gc17
post `H' ("none_bin_lo") ("CI low") ("`=string(_b[gc17] - invttail(e(df_r), .025)*_se[gc17], "%5.1f")'") ("36")
post `H' ("none_bin_hi") ("CI high") ("`=string(_b[gc17] + invttail(e(df_r), .025)*_se[gc17], "%5.1f")'") ("36")
gen off_sf_nn = offgrid * sf_nn_fy
reghdfe nn1000 grid_sf_nn off_sf_nn `X' if sample_nn, `FE'
pb `H' ord_grid "Ordering model: grid x shortfall (base no electricity)" grid_sf_nn
pb `H' ord_off "Ordering model: off-grid x shortfall" off_sf_nn
test grid_sf_nn = off_sf_nn
post `H' ("ord_eq_p") ("p, grid = off-grid") ("`=string(r(p), "%5.3f")'") ("36")

* Miller-Shenhav-Grosz reweighting: identifying mothers reweighted to all mothers in the sample
bysort mother_id: egen m_pre = max(inrange(birth_year, 1997, 2004) & sample_nn)
bysort mother_id: egen m_cri = max(inrange(birth_year, 2008, 2017) & sample_nn)
gen idm = m_pre & m_cri
bysort mother_id: gen m1 = _n == 1
bysort mother_id: egen mage_int = max(mother_age_birth + months_before_interview / 12)
logit idm i.grid i.windex5 i.welevel i.area i.disth_id c.mage_int##c.mage_int if m1 & sample_nn
predict pid if m1, pr
bysort mother_id (m1): replace pid = pid[_N]
gen wmsg = 1 / pid if idm
quietly summarize pid if m1 & sample_nn
reghdfe nn1000 grid_sf_nn `X' [aw = wmsg] if sample_nn & idm, `FE'
pb `H' msg "Identifying mothers reweighted to all mothers (MSG)" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & idm, `FE'
pb `H' msg_unw "Identifying mothers, unweighted" grid_sf_nn

* Wealth overlap, and non-grid-specific trends by wealth, education and area
reghdfe nn1000 grid_sf_nn `X' if sample_nn & windex5 <= 2, `FE'
pb `H' q12 "Poorest two quintiles only" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year windex5#birth_year welevel#birth_year area#birth_year) vce(cluster disth_id)
pb `H' ctr_trends "Wealth, education and urban x birth-year FE" grid_sf_nn
reghdfe nn1000 gc17 `X' if sample_nn, absorb(mother_id disth_id#birth_year windex5#birth_year welevel#birth_year area#birth_year) vce(cluster disth_id)
pb `H' ctr_trends_bin "Same, binary contrast" gc17

* Appliance stock modifier (standardized across districts)
foreach a in fridge04 fan04 {
    quietly summarize `a' if sample_nn
    gen z_`a' = (`a' - r(mean)) / r(sd)
    gen gsz_`a' = grid_sf_nn * z_`a'
    gen sz_`a' = sf_nn_fy * z_`a'
    reghdfe nn1000 grid_sf_nn gsz_`a' sz_`a' `X' if sample_nn, `FE'
    pb `H' app_`a' "Grid x shortfall x standardized `a'" gsz_`a'
}

* Probability of connection at birth
gen int_year = 1900 + floor((WDOI - 1) / 12)
gen year = birth_year
merge m:1 province dist_h year using `path', keep(match master) nogen keepusing(elec)
rename elec e_birth
replace year = min(int_year, 2020)
merge m:1 province dist_h year using `path', keep(match master) nogen keepusing(elec)
rename elec e_int
drop year
gen pconn = cond(grid == 1, min(1, e_birth / e_int), 0) if !missing(e_birth, e_int) & e_int > 0
quietly summarize pconn if grid == 1 & sample_nn & birth_year >= 2008
post `H' ("pconn_mean") ("Mean p(connected at birth), grid births 2008-2017") ("`=string(r(mean), "%5.3f")'") ("36")
quietly summarize pconn if grid == 1 & sample_nn & birth_year < 2005
post `H' ("pconn_mean_pre") ("Mean p(connected at birth), grid births 1997-2004") ("`=string(r(mean), "%5.3f")'") ("36")
gen pc_sf_nn = pconn * sf_nn_fy
reghdfe nn1000 pc_sf_nn `X' if sample_nn, `FE'
pb `H' pconn "Treatment scaled by p(connected at birth)" pc_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & !missing(pconn), `FE'
pb `H' pconn_base "Main specification, same sample" grid_sf_nn

* Window: birth month and next month
gen double acc = 0
forvalues k = 0/1 {
    gen cmc = dob_cmc + `k'
    merge m:1 cmc using `mon', keep(master match) nogen
    replace acc = acc + sfm
    drop cmc sfm
}
gen grid_sf_b1 = grid * acc / 2
reghdfe nn1000 grid_sf_b1 `X' if sample_nn, `FE'
pb `H' r_wb1 "Window: birth month and next month" grid_sf_b1

* 12-month censoring, birth orders 2-4, mothers with first birth before 2005
reghdfe nn1000 grid_sf_nn `X' if sample_nn & months_before_interview >= 12, `FE'
pb `H' r_cens12 "At least 12 months between birth and interview" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & inrange(birth_order, 2, 4), `FE'
pb `H' r_bo24 "Birth orders 2-4" grid_sf_nn
bysort mother_id: egen first_by = min(birth_year)
reghdfe nn1000 grid_sf_nn `X' if sample_nn & first_by < 2005, `FE'
pb `H' r_firstpre "Mothers whose first birth in the sample is before 2005" grid_sf_nn
postclose `H'

* Yearly event-study figure from 13_eventstudy.do output
import delimited "$ROOT/output/eventstudy_yearly_nn1000.csv", clear
gen lo = b - 1.96 * se
gen hi = b + 1.96 * se
twoway (rcap lo hi year, lcolor(gs8)) (scatter b year, mcolor(black) msymbol(O)), ///
    yline(0, lpattern(dash) lcolor(gs10)) xline(2004.5 2007.5, lpattern(dot) lcolor(gs10)) ///
    xlabel(1997(2)2018, labsize(small)) xtitle("Birth year") ytitle("Neonatal deaths per 1,000 births") ///
    legend(off) graphregion(color(white)) plotregion(color(white))
graph export "$ROOT/output/figures/eventstudy_yearly_nn1000.png", replace width(2400)
graph export "$ROOT/output/figures/eventstudy_yearly_nn1000.pdf", replace

use "$ROOT/output/numbers_round2d_tmp.dta", clear
replace key = "r2d_" + key
export delimited "$ROOT/output/numbers_round2d.csv", replace
list key value, clean noobs
