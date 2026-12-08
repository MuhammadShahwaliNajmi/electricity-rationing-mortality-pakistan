* 42_round2_last.do
* Verification round (R8 on R7 M3): first two births only, which limits replacement-fertility feedback
* from an earlier death to a later birth.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000 = 1000 * neonatal
gen grid_sf_nn = grid * sf_nn_fy
reghdfe nn1000 grid_sf_nn female multiple i.mage_bin i.birth_month if sample_nn & birth_order <= 2, absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
clear
set obs 3
gen str40 key = ""
gen str80 what = ""
gen str40 value = ""
gen str20 source = "42"
replace key = "r2g_bo12" in 1
replace value = string(_b[grid_sf_nn], "%5.3f") + " (" + string(_se[grid_sf_nn], "%5.3f") + ")" in 1
replace key = "r2g_bo12_p" in 2
replace value = string(2*ttail(e(df_r), abs(_b[grid_sf_nn]/_se[grid_sf_nn])), "%5.3f") in 2
replace key = "r2g_bo12_N" in 3
replace value = string(e(N), "%9.0fc") in 3
export delimited "$ROOT/output/numbers_round2g.csv", replace
list
