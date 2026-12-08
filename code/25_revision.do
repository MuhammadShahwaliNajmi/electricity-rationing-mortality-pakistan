* 25_revision.do
* Analyses requested in the blind review (Paper_v2/reviews/R1-R3). Writes output/numbers_revision.csv and
* output/rev_*.csv tables. Comment references: R1 = econometrics, R2 = energy/development, R3 = demography.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_revision_tmp.dta", replace
program drop _all
program define addn
    args h key what value
    post `h' ("`key'") ("`what'") ("`value'") ("25_revision.do")
end
program define addb
    * addb handle key what coefname : posts b, se, p (two-sided t) and N
    args h key what c
    addn `h' `key'_b "`what': coefficient" "`=string(_b[`c'], "%6.3f")'"
    addn `h' `key'_se "`what': SE" "`=string(_se[`c'], "%6.3f")'"
    addn `h' `key'_p "`what': p" "`=string(2*ttail(e(df_r), abs(_b[`c']/_se[`c'])), "%5.3f")'"
    addn `h' `key'_N "`what': N" "`=string(e(N), "%12.0fc")'"
end

use "$ROOT/analysis/births_analysis.dta", clear
* Pre-crisis district electrification (for the misclassification check)
preserve
import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre
tempfile ex
save `ex'
restore
merge m:1 province dist_h using `ex', keep(match master) nogen
gen nn1000  = 1000 * neonatal
gen inf1000 = 1000 * infant
* Standard DHS/MICS neonatal definition (0-30 days) and early neonatal (0-6 days)
gen nn30 = 0 if died == 0
replace nn30 = 1 if died == 1 & ((BH9U == 1 & BH9N <= 30) | (BH9U == 2 & BH9N == 0))
replace nn30 = 0 if died == 1 & missing(nn30) & inrange(BH9U, 1, 3) & BH9N < 97
replace nn30 = . if months_before_interview < 2
gen nn30_1000 = 1000 * nn30
gen enn = 0 if died == 0
replace enn = 1 if died == 1 & BH9U == 1 & BH9N <= 6
replace enn = 0 if died == 1 & missing(enn) & inrange(BH9U, 1, 3) & BH9N < 97
replace enn = . if months_before_interview < 2
gen enn1000 = 1000 * enn
gen grid_sf_nn  = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
gen crisis = birth_year >= 2008 if !inrange(birth_year, 2005, 2007)
gen grid_crisis = grid * crisis
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"

* ---- Sample flow (R2 m23, R3 m2) ----
count
addn `H' flow_all "Births in MICS6 birth histories" "`=string(r(N), "%12.0fc")'"
count if inrange(birth_year, 1997, 2018)
addn `H' flow_window "Born 1997-2018" "`=string(r(N), "%12.0fc")'"
count if inrange(birth_year, 1997, 2018) & !missing(sf_nn_fy)
addn `H' flow_expo "and complete exposure window" "`=string(r(N), "%12.0fc")'"
count if inrange(birth_year, 1997, 2018) & !missing(sf_nn_fy) & !missing(neonatal)
addn `H' flow_out "and outcome observed (not censored, age at death known)" "`=string(r(N), "%12.0fc")'"
count if sample_nn
addn `H' flow_nn "and electricity status known (neonatal sample)" "`=string(r(N), "%12.0fc")'"

* ---- 1. Main estimate, corrected censoring; two-way clustering (R1 M7) ----
reghdfe nn1000 grid_sf_nn `X' if sample_nn, `FE'
addb `H' main_nn "Main neonatal (corrected censoring)" grid_sf_nn
gen es_nn = e(sample)
reghdfe inf1000 grid_sf_inf `X' if sample_inf, `FE'
addb `H' main_inf "Main infant (corrected censoring)" grid_sf_inf
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year) vce(cluster disth_id birth_year)
addb `H' tw_nn "Two-way clustered (district, birth year) neonatal" grid_sf_nn

* ---- 2. Binary DiD: Grid x crisis (2008-17 vs 1997-2004), dropping 2005-07 (R1 M1) ----
reghdfe nn1000 grid_crisis `X' if sample_nn & !missing(crisis), `FE'
addb `H' bin_nn "Binary Grid x crisis neonatal (per 1,000)" grid_crisis
addn `H' bin_nn_lo "Binary crisis CI low" "`=string(_b[grid_crisis] - invttail(e(df_r), .025)*_se[grid_crisis], "%5.1f")'"
addn `H' bin_nn_hi "Binary crisis CI high" "`=string(_b[grid_crisis] + invttail(e(df_r), .025)*_se[grid_crisis], "%5.1f")'"
reghdfe inf1000 grid_crisis `X' if sample_inf & !missing(crisis), `FE'
addb `H' bin_inf "Binary Grid x crisis infant (per 1,000)" grid_crisis
addn `H' bin_inf_lo "Binary crisis infant CI low" "`=string(_b[grid_crisis] - invttail(e(df_r), .025)*_se[grid_crisis], "%5.1f")'"
addn `H' bin_inf_hi "Binary crisis infant CI high" "`=string(_b[grid_crisis] + invttail(e(df_r), .025)*_se[grid_crisis], "%5.1f")'"

* ---- 3. Crude DiD (no controls, no FE) (R3 m6) ----
foreach g in 0 1 {
    foreach c in 0 1 {
        quietly summarize nn1000 if sample_nn & grid == `g' & crisis == `c'
        local m`g'`c' = r(mean)
    }
}
addn `H' crude_nn "Crude DiD neonatal (grid crisis-pre minus non-grid crisis-pre)" "`=string((`m11'-`m10')-(`m01'-`m00'), "%5.1f")'"

* ---- 4. Specification: year-month FE and grid x birth-month seasonality (R1 M9) ----
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year dob_cmc grid#birth_month) vce(cluster disth_id)
addb `H' ym_nn "Year-month FE + grid x birth-month FE neonatal" grid_sf_nn

* ---- 5. Differential trends (R1 M2-M3, R3 M10) ----
gen gtrend = grid * (birth_year - 2005)
reghdfe nn1000 grid_sf_nn gtrend `X' if sample_nn, `FE'
addb `H' gtr_nn "With grid-specific linear trend neonatal" grid_sf_nn
foreach p in Punjab Sindh KP Balochistan {
    gen gpt_`p' = grid * (province == "`p'") * (birth_year - 2005)
}
reghdfe nn1000 grid_sf_nn gpt_* `X' if sample_nn, `FE'
addb `H' gpt_nn "With grid x province linear trends neonatal" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year welevel#grid#birth_year) vce(cluster disth_id)
addb `H' edu_nn "With grid x mother's education x birth-year FE neonatal" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#area#birth_year) vce(cluster disth_id)
addb `H' urb_nn "With district x urban x birth-year FE neonatal" grid_sf_nn

* ---- 6. Recall: later-cohort pre-periods (R1 M2, R3 M3) ----
reghdfe nn1000 grid_sf_nn `X' if sample_nn & birth_year >= 2000, `FE'
addb `H' from2000_nn "Births 2000-2018 only neonatal" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & birth_year >= 2002, `FE'
addb `H' from2002_nn "Births 2002-2018 only neonatal" grid_sf_nn

* ---- 7. Placebo break date within the pre-crisis period (R1 M2, R2 M2e) ----
gen fake_post = birth_year >= 2001 if inrange(birth_year, 1997, 2005)
gen grid_fake = grid * fake_post
reghdfe nn1000 grid_fake `X' if sample_nn & inrange(birth_year, 1997, 2005), `FE'
addb `H' fake_nn "Placebo break 2001 (births 1997-2005) neonatal" grid_fake

* ---- 8. Misclassification: districts with >= 90% grid lighting in 2004-05 (R2 M2a, R3 M5) ----
reghdfe nn1000 grid_sf_nn `X' if sample_nn & elec_pre >= .90 & !missing(elec_pre), `FE'
addb `H' hiel_nn "Districts >=90% electrified in 2004-05 neonatal" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & area == 1, `FE'
addb `H' urban_nn "Urban households only neonatal" grid_sf_nn

* ---- 9. Co-primary comparison: grid vs no electricity (off-grid excluded) (R2 m10, R3 M5) ----
reghdfe nn1000 grid_sf_nn `X' if sample_nn & offgrid == 0, `FE'
addb `H' noof_nn "Grid vs no electricity neonatal" grid_sf_nn
reghdfe inf1000 grid_sf_inf `X' if sample_inf & offgrid == 0, `FE'
addb `H' noof_inf "Grid vs no electricity infant" grid_sf_inf

* ---- 10. Outcome definitions (R3 M6) ----
reghdfe nn30_1000 grid_sf_nn `X' if sample_nn, `FE'
addb `H' nn30 "Neonatal 0-30 days (DHS/MICS definition)" grid_sf_nn
reghdfe enn1000 grid_sf_nn `X' if sample_nn, `FE'
addb `H' enn "Early neonatal 0-6 days" grid_sf_nn

* ---- 11. Fertility response and replacement (R1 M6) ----
bysort mother_id (dob_cmc BHLN): gen interval_next = dob_cmc[_n+1] - dob_cmc if _n < _N
bysort mother_id (dob_cmc BHLN): gen last_birth = _n == _N
reghdfe interval_next grid_sf_nn `X' if sample_nn, `FE'
addb `H' spacing "Months to next birth on Grid x SF" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & last_birth == 0, `FE'
addb `H' nolast_nn "Dropping each mother's last birth neonatal" grid_sf_nn

* ---- 12. Province estimates and leave-one-out (R3 M1) ----
foreach p in Punjab Sindh KP Balochistan {
    reghdfe nn1000 grid_sf_nn `X' if sample_nn & province == "`p'", `FE'
    addb `H' prov_`p' "Province `p' only neonatal" grid_sf_nn
    reghdfe nn1000 grid_sf_nn `X' if sample_nn & province != "`p'", `FE'
    addb `H' loo_`p' "Leaving out `p' neonatal" grid_sf_nn
}

* ---- 13. Data-quality table by grid x period x survival (R3 M1-M2, R1 M5) ----
gen period3 = 1 if inrange(birth_year, 1997, 2004)
replace period3 = 2 if inrange(birth_year, 2005, 2007)
replace period3 = 3 if inrange(birth_year, 2008, 2018)
gen day0 = (BH9U == 1 & BH9N == 0) if neonatal == 1
gen enn_share = enn if neonatal == 1
preserve
keep if sample_nn
collapse (mean) female multiple dob_imputed (count) births = female, by(grid period3 died)
export delimited "$ROOT/output/rev_quality_by_survival.csv", replace
restore
preserve
keep if sample_nn
collapse (mean) day0 enn_share neonatal (sum) deaths_nn = neonatal (count) births = neonatal, by(grid period3)
export delimited "$ROOT/output/rev_quality_deaths.csv", replace
restore
* Implied sex ratio at birth (males per 100 females), all sample births
quietly summarize female if sample_nn
addn `H' srb "Sex ratio at birth in sample (males per 100 females)" "`=string(100*(1-r(mean))/r(mean), "%5.1f")'"
foreach g in 0 1 {
    foreach d in 0 1 {
        quietly summarize female if sample_nn & grid == `g' & died == `d'
        addn `H' fem_g`g'_d`d' "Share female, grid=`g', died=`d'" "`=string(100*r(mean), "%4.1f")'"
    }
}
* Balance by survival status: is the sex shift among the dead or the living?
reghdfe female grid_sf_nn if sample_nn & died == 0, `FE'
addb `H' balfem_alive "Female on Grid x SF among survivors" grid_sf_nn
reghdfe female grid_sf_nn if sample_nn & died == 1, `FE'
addb `H' balfem_dead "Female on Grid x SF among dead children" grid_sf_nn

* ---- 14. Identifying variation (R3 M4) ----
bysort mother_id: egen has_pre = max(sample_nn & birth_year <= 2004)
bysort mother_id: egen has_cri = max(sample_nn & birth_year >= 2008)
egen tm = tag(mother_id) if sample_nn
count if tm & has_pre & has_cri & grid == 0
addn `H' idmoth_ng "Unconnected mothers with births pre-2005 and 2008+" "`=string(r(N), "%9.0fc")'"
count if tm & has_pre & has_cri & grid == 1
addn `H' idmoth_g "Connected mothers with births pre-2005 and 2008+" "`=string(r(N), "%9.0fc")'"

postclose `H'
use "$ROOT/output/numbers_revision_tmp.dta", clear
export delimited "$ROOT/output/numbers_revision.csv", replace
list key value, clean noobs
