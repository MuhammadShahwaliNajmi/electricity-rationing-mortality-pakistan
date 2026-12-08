* 39_energy_heat.do
* Second review round.
* (a) Energy-based exposure (R5 M1b): Grid x energy gap (domestic kWh per consumer relative to 1999-2006),
*     averaged over the neonatal window, fiscal-year values assigned to months as in the main series.
* (b) Design B checks required by the heat addendum, applied to the revised specification (R7 M7):
*     Karachi excluded; no-electricity households (shortfall x hot days should be zero).
* (c) Exploratory heat exposures (R5 M7): days above the district's 95th percentile of Tmax; days above the
*     district's 95th percentile of wet-bulb temperature; days >= 40 C in the 270 days before birth.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_round2e_tmp.dta", replace
capture program drop pb
program define pb
    args H key what v
    post `H' ("`key'") ("`what'") ("`=string(_b[`v'], "%7.4f")' (`=string(_se[`v'], "%6.4f")')") ("39")
    post `H' ("`key'_p") ("p") ("`=string(2*ttail(e(df_r), abs(_b[`v']/_se[`v'])), "%5.3f")'") ("39")
end

import delimited "$ROOT/analysis/energy_gap_annual.csv", clear
expand 12
bysort fy_start: gen m = _n
gen cmc = (fy_start - 1900) * 12 + 6 + m
keep cmc energy_gap
tempfile eg
save `eg'
import delimited "$ROOT/analysis/heat_district_date.csv", clear varnames(1)
rename date_stata dob_date
tempfile hd
save `hd'
import delimited "$ROOT/analysis/heat_district_date_extra.csv", clear varnames(1)
rename date_stata dob_date
tempfile hx
save `hx'
import delimited "$ROOT/analysis/heat_district_cmc.csv", clear varnames(1)
keep province dist_h dob_cmc sf1m
tempfile sfm
save `sfm'

use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000 = 1000 * neonatal
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"

* Infant binary contrast, 2008-2017 vs 1997-2004 (2018 dropped, as for neonatal in 33)
gen inf1000 = 1000 * infant
gen gc17 = grid * (birth_year >= 2008) if inrange(birth_year, 1997, 2004) | inrange(birth_year, 2008, 2017)
reghdfe inf1000 gc17 `X' if sample_inf, `FE'
pb `H' inf_bin17 "Infant: grid x born 2008-2017" gc17
post `H' ("inf_bin17_lo") ("CI low") ("`=string(_b[gc17] - invttail(e(df_r), .025)*_se[gc17], "%5.1f")'") ("39")
post `H' ("inf_bin17_hi") ("CI high") ("`=string(_b[gc17] + invttail(e(df_r), .025)*_se[gc17], "%5.1f")'") ("39")
post `H' ("inf_bin17_N") ("N") ("`=string(e(N), "%9.0fc")'") ("39")
post `H' ("inf_bin17_mde") ("MDE (2.80 x SE)") ("`=string(2.80*_se[gc17], "%4.1f")'") ("39")

* (a) Energy gap
gen double acc = 0
forvalues k = 0/9 {
    gen cmc = dob_cmc - `k'
    merge m:1 cmc using `eg', keep(master match) nogen
    replace acc = acc + energy_gap
    drop cmc energy_gap
}
gen grid_eg = grid * acc / 10
reghdfe nn1000 grid_eg `X' if sample_nn, `FE'
pb `H' en_b "Grid x energy gap (per pp)" grid_eg
post `H' ("en_N") ("N") ("`=string(e(N), "%9.0fc")'") ("39")
quietly summarize acc if sample_nn & inrange(birth_year, 2008, 2017)
local c = r(mean)
quietly summarize acc if sample_nn & inrange(birth_year, 1997, 2004)
local p0 = r(mean)
post `H' ("en_diff") ("Mean energy-gap exposure, 2008-17 minus 1997-2004 (pp)") ("`=string((`c' - `p0') / 10, "%4.1f")'") ("39")
drop acc

* (b), (c) Heat
gen bday = cond(inrange(BH4D, 1, 31), BH4D, 15)
gen dob_date = mdy(birth_month, bday, birth_year)
replace dob_date = mdy(birth_month, 15, birth_year) if missing(dob_date)
merge m:1 province dist_h dob_date using `hd', keep(match master) nogen
merge m:1 province dist_h dob_date using `hx', keep(match master) nogen
merge m:1 province dist_h dob_cmc using `sfm', keep(match master) nogen
local XH "female multiple i.bord i.mage_bin"
local FEH "absorb(mother_id disth_id#dob_cmc grid#birth_month) vce(cluster disth_id)"
gen s = sample_nn & birth_year >= 2000 & !missing(sf1m, hot40d)
gen g_sf = grid * sf1m
foreach h in hot40d p95d wb95d preg40d {
    capture drop g_h g_sf_h sf_h
    gen g_h    = grid * `h'
    gen g_sf_h = grid * sf1m * `h'
    gen sf_h   = sf1m * `h'
    if "`h'" == "hot40d" {
        reghdfe nn1000 g_sf g_h g_sf_h sf_h `h' `XH' if s & karachi != 1, `FEH'
        pb `H' hb_nokar "Design B revised, Karachi excluded" g_sf_h
        reghdfe nn1000 sf_h `h' `XH' if s & noelec == 1, absorb(mother_id disth_id#dob_cmc) vce(cluster disth_id)
        pb `H' hb_noel "Design B placebo: no-electricity households, shortfall x hot days" sf_h
    }
    else {
        reghdfe nn1000 g_sf g_h g_sf_h sf_h `h' `XH' if s, `FEH'
        pb `H' hb_`h' "Design B with `h'" g_sf_h
        quietly summarize `h' if e(sample)
        local sd = r(sd)
        post `H' ("hb_`h'_mean") ("Mean `h'") ("`=string(r(mean), "%5.2f")'") ("39")
        lincom 20 * `sd' * g_sf_h
        post `H' ("hb_`h'_eff") ("Effect of 1 SD of `h' at 20 pp shortfall") ("`=string(r(estimate), "%4.1f")' [`=string(r(lb), "%4.1f")', `=string(r(ub), "%4.1f")']") ("39")
    }
}
postclose `H'
use "$ROOT/output/numbers_round2e_tmp.dta", clear
replace key = "r2e_" + key
export delimited "$ROOT/output/numbers_round2e.csv", replace
list key value, clean noobs
