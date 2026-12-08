* 17_estimation_means.do
* Mean outcome in the estimation sample of the main specification (singleton mothers dropped by reghdfe),
* the denominator used for every "% of the mean" in the text. Writes output/numbers_means.csv.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000  = 1000 * neonatal
gen inf1000 = 1000 * infant
gen grid_sf_nn  = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_means_tmp.dta", replace
foreach o in nn inf {
    local y = cond("`o'" == "nn", "nn1000", "inf1000")
    local s = cond("`o'" == "nn", "sample_nn", "sample_inf")
    quietly reghdfe `y' grid_sf_`o' `X' if `s', absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
    quietly summarize `y' if e(sample)
    post `H' ("ymean_`o'") ("Mean `y' in main estimation sample") ("`=string(r(mean), "%5.1f")'") ("17_estimation_means.do")
}
postclose `H'
use "$ROOT/output/numbers_means_tmp.dta", clear
export delimited "$ROOT/output/numbers_means.csv", replace
list, clean noobs
