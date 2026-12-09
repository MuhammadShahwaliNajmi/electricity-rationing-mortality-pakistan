* 47_next_birth.do
* Selective fertility (planned in the design document, Table A.5): does exposure change the probability of a
* subsequent birth within 24 or 36 months? Linear probability models with the main fixed effects. A birth is
* included only if at least 24 (36) months passed before the interview, so the outcome is fully observed.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear
bysort mother_id (dob_cmc BHLN): gen next_cmc = dob_cmc[_n + 1]
gen gap = next_cmc - dob_cmc
gen grid_sf_nn = grid * sf_nn_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_round2h_tmp.dta", replace
foreach m in 24 36 {
    gen nb`m' = (gap <= `m') if months_before_interview >= `m'
    reghdfe nb`m' grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year) vce(cluster disth_id)
    post `H' ("r2h_nb`m'") ("Next birth within `m' months, grid x shortfall") ("`=string(_b[grid_sf_nn], "%7.5f")' (`=string(_se[grid_sf_nn], "%7.5f")')") ("47")
    post `H' ("r2h_nb`m'_p") ("p") ("`=string(2*ttail(e(df_r), abs(_b[grid_sf_nn]/_se[grid_sf_nn])), "%5.3f")'") ("47")
    post `H' ("r2h_nb`m'_N") ("N") ("`=string(e(N), "%9.0fc")'") ("47")
    quietly summarize nb`m' if e(sample)
    post `H' ("r2h_nb`m'_mean") ("Mean") ("`=string(r(mean), "%5.3f")'") ("47")
    lincom 21.3 * grid_sf_nn
    post `H' ("r2h_nb`m'_jump") ("Crisis effect, percentage points") ("`=string(100*r(estimate), "%4.1f")'") ("47")
}
postclose `H'
use "$ROOT/output/numbers_round2h_tmp.dta", clear
export delimited "$ROOT/output/numbers_round2h.csv", replace
list key value, clean noobs
