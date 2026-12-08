* 27_heat_revised.do
* Design B corrected after review (R1 M9/M11, R2 M9): window starts at the recorded birth date (15th of the
* month only when the day is unknown, as pre-registered); district x birth year-month FE absorb the national
* monthly shortfall and local seasonality; grid x calendar-month FE absorb grid-specific seasonality.
* Primary coefficient c3 = Grid x SF1m x HotDays. Also Holm adjustment across Design A (b2) and B (c3).
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_heat_tmp.dta", replace

import delimited "$ROOT/analysis/heat_district_date.csv", clear varnames(1)
rename date_stata dob_date
tempfile hd
save `hd'
import delimited "$ROOT/analysis/heat_district_cmc.csv", clear varnames(1)
keep province dist_h dob_cmc sf1m
tempfile sfm
save `sfm'
use "$ROOT/analysis/births_analysis.dta", clear
gen bday = cond(inrange(BH4D, 1, 31), BH4D, 15)
gen dob_date = mdy(birth_month, bday, birth_year)
replace dob_date = mdy(birth_month, 15, birth_year) if missing(dob_date)
merge m:1 province dist_h dob_date using `hd', keep(match master) nogen
merge m:1 province dist_h dob_cmc using `sfm', keep(match master) nogen
gen nn1000 = 1000 * neonatal
local X "female multiple i.bord i.mage_bin"
gen s = sample_nn & birth_year >= 2000 & !missing(sf1m, hot40d)
foreach thr in 40 38 {
    capture drop g_sf g_h g_sf_h sf_h
    gen g_sf   = grid * sf1m
    gen g_h    = grid * hot`thr'd
    gen g_sf_h = grid * sf1m * hot`thr'd
    gen sf_h   = sf1m * hot`thr'd
    reghdfe nn1000 g_sf g_h g_sf_h sf_h hot`thr'd `X' if s, absorb(mother_id disth_id#dob_cmc grid#birth_month) vce(cluster disth_id)
    local c3 = _b[g_sf_h]
    local se = _se[g_sf_h]
    local p = 2 * ttail(e(df_r), abs(`c3'/`se'))
    post `H' ("heat`thr'_c3") ("Design B revised c3, threshold `thr'C") ("`=string(`c3', "%7.4f")'") ("27_heat_revised.do")
    post `H' ("heat`thr'_se") ("SE") ("`=string(`se', "%7.4f")'") ("27_heat_revised.do")
    post `H' ("heat`thr'_p") ("p") ("`=string(`p', "%5.3f")'") ("27_heat_revised.do")
    post `H' ("heat`thr'_N") ("N") ("`=string(e(N), "%12.0fc")'") ("27_heat_revised.do")
    * Interpretable contrast: 10 hot days x 20 pp shortfall (deaths per 1,000)
    lincom 200 * g_sf_h
    post `H' ("heat`thr'_10x20") ("Effect of 10 hot days at 20 pp shortfall") ("`=string(r(estimate), "%4.1f")'") ("27_heat_revised.do")
    post `H' ("heat`thr'_10x20lo") ("CI low") ("`=string(r(lb), "%4.1f")'") ("27_heat_revised.do")
    post `H' ("heat`thr'_10x20hi") ("CI high") ("`=string(r(ub), "%4.1f")'") ("27_heat_revised.do")
    if `thr' == 40 local p40 = `p'
}
quietly summarize hot40d if s
post `H' ("heat_mean") ("Mean hot days (40C) in first 30 days") ("`=string(r(mean), "%4.2f")'") ("27_heat_revised.do")
post `H' ("heat_sd") ("SD hot days") ("`=string(r(sd), "%4.2f")'") ("27_heat_revised.do")
* Holm across the two pre-registered primary tests: Design A b2 (cluster p from the registry written by
* 30_parse_disco_logs.py) and Design B c3. (Second review round: an earlier version hard-coded 0.796.)
preserve
import delimited "$ROOT/output/numbers_disco.csv", clear varnames(1) stringcols(_all)
keep if key == "dA_nn1000_p2"
local pA = real(value[1])
restore
local pmin = min(`pA', `p40')
local pmax = max(`pA', `p40')
post `H' ("holm_min") ("Holm-adjusted p, smaller test") ("`=string(min(1, 2*`pmin'), "%5.3f")'") ("27_heat_revised.do")
post `H' ("holm_max") ("Holm-adjusted p, larger test") ("`=string(max(min(1, 2*`pmin'), `pmax'), "%5.3f")'") ("27_heat_revised.do")
postclose `H'
use "$ROOT/output/numbers_heat_tmp.dta", clear
export delimited "$ROOT/output/numbers_heat.csv", replace
list key value, clean noobs
