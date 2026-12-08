* 11_robustness_births.do
* Robustness, placebo, heterogeneity and balance checks for the birth-level design (08_main_births.do).
* All specs: mother FE + district x birth-year FE, controls X, SE clustered by harmonized district.
* Outcome unit: deaths per 1,000 births. Treatment: Grid x shortfall (pp) over the exposure window.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000  = 1000 * neonatal
gen inf1000 = 1000 * infant
gen grid_sf_nn  = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"
gen recent15 = months_before_interview <= 180
gen poor = inlist(windex5, 1, 2) if !missing(windex5)

* ---- A. Event study with grouped periods (base 2003-2005) -------------------------
gen period = 1 if inrange(birth_year, 1997, 1999)
replace period = 2 if inrange(birth_year, 2000, 2002)
replace period = 3 if inrange(birth_year, 2003, 2005)
replace period = 4 if inrange(birth_year, 2006, 2007)
replace period = 5 if inrange(birth_year, 2008, 2010)
replace period = 6 if inrange(birth_year, 2011, 2013)
replace period = 7 if inrange(birth_year, 2014, 2016)
replace period = 8 if inrange(birth_year, 2017, 2018)
foreach y in nn1000 inf1000 {
    local s = cond("`y'" == "nn1000", "sample_nn", "sample_inf")
    di "=== EVENT `y'"
    reghdfe `y' ib3.period#1.grid `X' if `s', `FE'
    testparm 1.period#1.grid 2.period#1.grid
    di "PRETREND_P `y' = " r(p)
    preserve
    clear
    set obs 8
    gen period = _n
    gen b = .
    gen se = .
    foreach k in 1 2 4 5 6 7 8 {
        capture replace b  = _b[`k'.period#1.grid]  if period == `k'
        capture replace se = _se[`k'.period#1.grid] if period == `k'
    }
    replace b = 0 if period == 3
    gen outcome = "`y'"
    export delimited "$ROOT/output/eventstudy_binned_`y'.csv", replace
    list, clean noobs
    restore
}

* ---- B. Robustness of the main estimate ---------------------------------------------
eststo clear
local i = 0
foreach spec in "base" "no_offgrid" "no_karachi" "always_here" "recent15" "no_imputed" "weighted" {
    foreach y in nn1000 inf1000 {
        local s = cond("`y'" == "nn1000", "sample_nn", "sample_inf")
        local t = cond("`y'" == "nn1000", "grid_sf_nn", "grid_sf_inf")
        local c "`s'"
        local w ""
        if "`spec'" == "no_offgrid"  local c "`s' & offgrid == 0"
        if "`spec'" == "no_karachi"  local c "`s' & karachi == 0"
        if "`spec'" == "always_here" local c "`s' & always_lived_here == 1"
        if "`spec'" == "recent15"    local c "`s' & recent15 == 1"
        if "`spec'" == "no_imputed"  local c "`s' & dob_imputed == 0"
        if "`spec'" == "weighted"    local w "[aw = wmweight]"
        quietly reghdfe `y' `t' `X' if `c' `w', `FE'
        di "ROB | `spec' | `y' | b = " %7.3f _b[`t'] " | se = " %7.3f _se[`t'] " | p = " %5.3f 2*ttail(e(df_r), abs(_b[`t']/_se[`t'])) " | N = " e(N)
    }
}

* ---- C. Placebo: off-grid vs no electricity (grid households excluded) -------------
gen off_sf_nn  = offgrid * sf_nn_fy
gen off_sf_inf = offgrid * sf_inf_fy
quietly reghdfe nn1000 off_sf_nn `X' if sample_nn & grid == 0, `FE'
di "PLACEBO offgrid | nn1000 | b = " %7.3f _b[off_sf_nn] " | se = " %7.3f _se[off_sf_nn] " | N = " e(N)
quietly reghdfe inf1000 off_sf_inf `X' if sample_inf & grid == 0, `FE'
di "PLACEBO offgrid | inf1000 | b = " %7.3f _b[off_sf_inf] " | se = " %7.3f _se[off_sf_inf] " | N = " e(N)

* ---- D. Heterogeneity: heat (born May-August) and poverty (wealth quintiles 1-2) ----
foreach h in hot_birth poor {
    gen `h'_t_nn  = `h' * grid_sf_nn
    gen `h'_t_inf = `h' * grid_sf_inf
    gen `h'_sf_nn  = `h' * sf_nn_fy
    gen `h'_sf_inf = `h' * sf_inf_fy
    gen `h'_grid = `h' * grid
    quietly reghdfe nn1000 grid_sf_nn `h'_t_nn `h'_sf_nn `h'_grid `X' if sample_nn, `FE'
    di "HET `h' | nn1000 | main b = " %7.3f _b[grid_sf_nn] " (" %5.3f _se[grid_sf_nn] ") | interaction b = " %7.3f _b[`h'_t_nn] " (" %5.3f _se[`h'_t_nn] ")"
    quietly reghdfe inf1000 grid_sf_inf `h'_t_inf `h'_sf_inf `h'_grid `X' if sample_inf, `FE'
    di "HET `h' | inf1000 | main b = " %7.3f _b[grid_sf_inf] " (" %5.3f _se[grid_sf_inf] ") | interaction b = " %7.3f _b[`h'_t_inf] " (" %5.3f _se[`h'_t_inf] ")"
}

* ---- E. Balance / selective fertility: pre-determined birth traits on the treatment --
foreach v in female multiple {
    quietly reghdfe `v' grid_sf_nn if sample_nn, `FE'
    di "BALANCE | `v' | b = " %8.5f _b[grid_sf_nn] " | se = " %8.5f _se[grid_sf_nn] " | p = " %5.3f 2*ttail(e(df_r), abs(_b[grid_sf_nn]/_se[grid_sf_nn]))
}

* ---- F. Wild cluster bootstrap p-values for the main estimates ----------------------
quietly reghdfe nn1000 grid_sf_nn `X' if sample_nn, `FE'
boottest grid_sf_nn, reps(999) seed(20261208) nograph
quietly reghdfe inf1000 grid_sf_inf `X' if sample_inf, `FE'
boottest grid_sf_inf, reps(999) seed(20261208) nograph
