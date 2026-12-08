* 09_district_lights.do
* Validation ("first stage" in spirit): did the national shortfall reduce delivered electricity more
* in districts that depended more on the grid before the crisis?
*   ln(lights_dt) = beta (Elec04_d x Shortfall_t) + district FE + year FE (+ province x year FE) + e
* Lights: harmonized DMSP-VIIRS sum of DN over the district (126 districts, 1997-2019).
* Elec04: share of households lit by electricity, PSLM 2004-05 (2006-07 where 2004-05 is missing).
* Shortfall_t: calendar-year mean of the NTDC monthly shortfall share, in pp; 1997-1998 use fiscal-year values.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"

import delimited "$ROOT/analysis/shortfall_annual.csv", clear
gen year = fy_start + 1
keep year shortfall_share
rename shortfall_share sf_fy
tempfile a
save `a'
import delimited "$ROOT/analysis/shortfall_monthly.csv", clear
collapse (mean) sf_mo = shortfall_share, by(year)
merge 1:1 year using `a', nogen
gen sf = 100 * cond(!missing(sf_mo), sf_mo, sf_fy)
keep year sf
tempfile sf
save `sf'

import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre verify
tempfile ex
save `ex'

import delimited "$ROOT/analysis/nightlights_district_year.csv", clear varnames(1)
merge m:1 year using `sf', keep(match) nogen
merge m:1 province dist_h using `ex', keep(match master) nogen
keep if inrange(year, 1997, 2019)
egen d = group(province dist_h)
egen p = group(province)
gen ln_lights = ln(ntl_sum + 1)
gen viirs = year >= 2014
gen ex_sf = elec_pre * sf
label var ex_sf "Pre-crisis grid share x shortfall (pp)"

eststo clear
eststo l1: reghdfe ln_lights ex_sf, absorb(d year) vce(cluster d)
eststo l2: reghdfe ln_lights ex_sf, absorb(d p#year) vce(cluster d)
eststo l3: reghdfe ln_lights ex_sf if !inrange(year, 2014, 2016), absorb(d p#year) vce(cluster d)
eststo l4: reghdfe lit_share ex_sf, absorb(d p#year) vce(cluster d)
esttab l1 l2 l3 l4, keep(ex_sf) b(4) se(4) stats(N N_clust) mtitles("ln lights" "ln lights, prov-yr" "drop 2014-16" "lit share")
esttab l1 l2 l3 l4 using "$ROOT/output/tables/table_lights.tex", replace booktabs keep(ex_sf) b(4) se(4) ///
    star(* 0.10 ** 0.05 *** 0.01) stats(N N_clust, labels("District-years" "Districts") fmt(0 0)) ///
    mtitles("ln lights" "ln lights" "excl. 2014-16" "Lit share")

* Event study: Elec_pre x year, base 2004, province x year FE
reghdfe ln_lights ib2004.year#c.elec_pre, absorb(d p#year) vce(cluster d)
preserve
clear
set obs 23
gen year = 1996 + _n
gen b = .
gen se = .
forvalues t = 1997/2019 {
    if `t' != 2004 {
        replace b  = _b[`t'.year#c.elec_pre]  if year == `t'
        replace se = _se[`t'.year#c.elec_pre] if year == `t'
    }
    else replace b = 0 if year == `t'
}
export delimited "$ROOT/output/eventstudy_lights.csv", replace
list, clean noobs
restore
