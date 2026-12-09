* 48_hot_birth_N.do
* Sample size of the pre-specified hot-birth-month heterogeneity regression in 15_numbers.do (Table 5, panel A).
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000 = 1000 * neonatal
gen t = grid * sf_nn_fy
gen ht = hot_birth * t
gen hs = hot_birth * sf_nn_fy
gen hg = hot_birth * grid
reghdfe nn1000 t ht hs hg female multiple i.bord i.mage_bin i.birth_month if sample_nn, absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
clear
set obs 1
gen str40 key = "r2h_hot_N"
gen str60 what = "N, hot-birth-month heterogeneity"
gen str40 value = string(e(N), "%9.0fc")
gen str20 source = "48"
export delimited "$ROOT/output/numbers_round2h_hot.csv", replace
list
