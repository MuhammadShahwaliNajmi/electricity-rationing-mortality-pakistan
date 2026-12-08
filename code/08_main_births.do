* 08_main_births.do
* Main estimates, pre-specified in Research_Design_v2.md section 7, equation (1):
*   y_bmt = beta (Grid_m x Shortfall_t) + mother FE + district x birth-year FE + X_b gamma + u
* Outcomes: neonatal and infant death (linear probability, x 1000 = deaths per 1,000 births).
* Shortfall: % of peak demand shed, averaged over the outcome's exposure window (fiscal-year series).
* SE clustered by harmonized district. Outputs: .tex tables in Data_v2/output/tables, .csv in Data_v2/output

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
capture mkdir "$ROOT/output"
capture mkdir "$ROOT/output/tables"
capture mkdir "$ROOT/output/figures"

use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000  = 1000 * neonatal
gen inf1000 = 1000 * infant
gen grid_sf_nn  = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
gen grid_sf_nn_mo  = grid * sf_nn_mo
gen grid_sf_inf_mo = grid * sf_inf_mo
local X "female multiple i.bord i.mage_bin i.birth_month"

* ---- Table 2: main estimates -------------------------------------------------------
eststo clear
* (1) neonatal, district x year FE only, grid main effect (associational benchmark)
eststo n1: reghdfe nn1000 grid_sf_nn grid `X' if sample_nn, absorb(disth_id#birth_year) vce(cluster disth_id)
quietly summarize nn1000 if e(sample)
estadd scalar ymean = r(mean)
* (2) neonatal, mother FE (main)
eststo n2: reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
quietly summarize nn1000 if e(sample)
estadd scalar ymean = r(mean)
* (3) infant, district x year FE only
eststo i1: reghdfe inf1000 grid_sf_inf grid `X' if sample_inf, absorb(disth_id#birth_year) vce(cluster disth_id)
quietly summarize inf1000 if e(sample)
estadd scalar ymean = r(mean)
* (4) infant, mother FE (main)
eststo i2: reghdfe inf1000 grid_sf_inf `X' if sample_inf, absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
quietly summarize inf1000 if e(sample)
estadd scalar ymean = r(mean)

esttab n1 n2 i1 i2 using "$ROOT/output/tables/table2_main.tex", replace booktabs ///
    keep(grid_sf_nn grid_sf_inf grid) b(3) se(3) star(* 0.10 ** 0.05 *** 0.01) ///
    stats(ymean N N_clust, labels("Mean of outcome (per 1,000)" "Births" "District clusters") fmt(1 0 0)) ///
    mtitles("Neonatal" "Neonatal" "Infant" "Infant") ///
    coeflabels(grid_sf_nn "Grid x shortfall (pp), neonatal window" grid_sf_inf "Grid x shortfall (pp), infant window" grid "Grid-connected household")
esttab n1 n2 i1 i2, keep(grid_sf_nn grid_sf_inf grid) b(3) se(3) stats(ymean N N_clust) star(* 0.10 ** 0.05 *** 0.01)

* Effect of the crisis jump: pre-crisis mean exposure (1997-2004) to crisis mean (2008-2017)
quietly summarize sf_nn_fy if sample_nn & inrange(birth_year, 1997, 2004)
local pre = r(mean)
quietly summarize sf_nn_fy if sample_nn & inrange(birth_year, 2008, 2017)
local cri = r(mean)
di "Neonatal window: mean shortfall pre (1997-2004) = " %5.2f `pre' " | crisis (2008-2017) = " %5.2f `cri' " | jump = " %5.2f `cri' - `pre'
estimates restore n2
lincom (`cri' - `pre') * grid_sf_nn
estimates restore i2
quietly summarize sf_inf_fy if sample_inf & inrange(birth_year, 1997, 2004)
local pre_i = r(mean)
quietly summarize sf_inf_fy if sample_inf & inrange(birth_year, 2008, 2017)
local cri_i = r(mean)
lincom (`cri_i' - `pre_i') * grid_sf_inf

* ---- Monthly-series robustness (births from 2000) ----------------------------------
reghdfe nn1000 grid_sf_nn_mo `X' if sample_nn & !missing(sf_nn_mo), absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
reghdfe inf1000 grid_sf_inf_mo `X' if sample_inf & !missing(sf_inf_mo), absorb(mother_id disth_id#birth_year) vce(cluster disth_id)

* Event studies: see 13_eventstudy.do (explicit base-period dummies; the factor-notation version here was removed).
