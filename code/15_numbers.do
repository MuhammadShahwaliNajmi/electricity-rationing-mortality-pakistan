* 15_numbers.do
* Single source of truth for every number quoted in the manuscript (numbers-audit discipline).
* Re-estimates each reported model and writes output/numbers.csv with columns key, what, value, source.
* Also writes Table 1 (summary statistics) and Figure 1 (shortfall series).

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_tmp.dta", replace
program drop _all
program define addn
    args h key what value source
    post `h' ("`key'") ("`what'") ("`value'") ("`source'")
end

* ======================= Births: sample and descriptives =======================
use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000  = 1000 * neonatal
gen inf1000 = 1000 * infant
gen grid_sf_nn  = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"

count
addn `H' births_total "All births in MICS6 birth histories" "`=string(r(N), "%12.0fc")'" "births_mics6.dta"
count if sample_nn
addn `H' births_nn "Births in neonatal analysis sample (1997-2018)" "`=string(r(N), "%12.0fc")'" "births_analysis.dta"
count if sample_inf
addn `H' births_inf "Births in infant analysis sample" "`=string(r(N), "%12.0fc")'" "births_analysis.dta"
egen tm = tag(mother_id) if sample_nn
count if tm == 1
addn `H' mothers_nn "Mothers in neonatal sample" "`=string(r(N), "%12.0fc")'" "births_analysis.dta"
egen td = tag(disth_id) if sample_nn
count if td == 1
addn `H' districts "Harmonized districts in sample" "`r(N)'" "births_analysis.dta"
foreach p in Punjab Sindh KP Balochistan {
    count if sample_nn & province == "`p'"
    addn `H' births_nn_`p' "Neonatal-sample births, `p'" "`=string(r(N), "%12.0fc")'" "births_analysis.dta"
}
quietly summarize grid if sample_nn
addn `H' share_grid "Share of sample births in grid-connected households" "`=string(100*r(mean), "%4.1f")'" "births_analysis.dta"
quietly summarize offgrid if sample_nn
addn `H' share_offgrid "Share in off-grid households" "`=string(100*r(mean), "%4.1f")'" "births_analysis.dta"
quietly summarize noelec if sample_nn
addn `H' share_noelec "Share in households without electricity" "`=string(100*r(mean), "%4.1f")'" "births_analysis.dta"
foreach v in nn1000 inf1000 {
    local s = cond("`v'" == "nn1000", "sample_nn", "sample_inf")
    quietly summarize `v' if `s'
    addn `H' mean_`v' "Mean `v' in sample" "`=string(r(mean), "%5.1f")'" "births_analysis.dta"
}
quietly summarize sf_nn_fy if sample_nn & inrange(birth_year, 1997, 2004)
local pre = r(mean)
addn `H' sf_pre "Mean shortfall pp, neonatal window, births 1997-2004" "`=string(`pre', "%4.1f")'" "births_analysis.dta"
quietly summarize sf_nn_fy if sample_nn & inrange(birth_year, 2008, 2017)
local cri = r(mean)
addn `H' sf_crisis "Mean shortfall pp, neonatal window, births 2008-2017" "`=string(`cri', "%4.1f")'" "births_analysis.dta"
quietly summarize sf_inf_fy if sample_inf & inrange(birth_year, 1997, 2004)
local pre_i = r(mean)
quietly summarize sf_inf_fy if sample_inf & inrange(birth_year, 2008, 2017)
local cri_i = r(mean)

* Table 1: summary statistics by grid status (neonatal sample)
preserve
keep if sample_nn
gen mage = mother_age_birth
collapse (mean) neonatal infant female multiple birth_order mage poor = windex5 sf_nn_fy (count) n = neonatal, by(grid)
export delimited "$ROOT/output/table1_by_grid.csv", replace
restore

* ======================= Main estimates =======================
local df = 125
foreach o in nn inf {
    local y = cond("`o'" == "nn", "nn1000", "inf1000")
    local s = cond("`o'" == "nn", "sample_nn", "sample_inf")
    local t = "grid_sf_`o'"
    local jump = cond("`o'" == "nn", `cri' - `pre', `cri_i' - `pre_i')
    * Main: mother FE
    reghdfe `y' `t' `X' if `s', `FE'
    capture drop es
    gen es = e(sample)
    local b = _b[`t']
    local se = _se[`t']
    local p = 2 * ttail(e(df_r), abs(`b' / `se'))
    addn `H' b_`o' "Main: Grid x shortfall per pp, `y'" "`=string(`b', "%5.3f")'" "15_numbers.do reghdfe mother FE"
    addn `H' se_`o' "Main: SE" "`=string(`se', "%5.3f")'" "15_numbers.do"
    addn `H' p_`o' "Main: p-value" "`=string(`p', "%5.3f")'" "15_numbers.do"
    addn `H' N_`o' "Main: births used (singletons dropped)" "`=string(e(N), "%12.0fc")'" "15_numbers.do"
    lincom `jump' * `t'
    addn `H' jump_`o' "Effect of crisis jump (per 1,000)" "`=string(r(estimate), "%4.1f")'" "15_numbers.do lincom"
    addn `H' jumplo_`o' "Crisis jump 95% CI low" "`=string(r(lb), "%4.1f")'" "15_numbers.do lincom"
    addn `H' jumphi_`o' "Crisis jump 95% CI high" "`=string(r(ub), "%4.1f")'" "15_numbers.do lincom"
    local jse = r(se)
    quietly summarize `y' if e(sample)
    local m = r(mean)
    addn `H' jumppct_`o' "Crisis jump as % of mean" "`=string(100*`jump'*`b'/`m', "%4.0f")'" "15_numbers.do"
    addn `H' jumphipct_`o' "CI upper bound as % of mean" "`=string(100*(`jump'*`b' + invttail(`df', .025)*`jse')/`m', "%4.0f")'" "15_numbers.do"
    local mde = (invttail(`df', .025) + invttail(`df', .20)) * `jse'
    addn `H' mde_`o' "MDE (80% power, 5% two-sided) per 1,000" "`=string(`mde', "%4.1f")'" "15_numbers.do"
    addn `H' mdepct_`o' "MDE as % of mean" "`=string(100*`mde'/`m', "%4.0f")'" "15_numbers.do"
    * Wild cluster bootstrap via Frisch-Waugh-Lovell: residualize outcome and treatment on the
    * fixed effects and controls, then bootstrap the residual regression (same coefficient).
    capture drop ry rt
    quietly reghdfe `y' `X' if es, absorb(mother_id disth_id#birth_year) resid(ry)
    quietly reghdfe `t' `X' if es, absorb(mother_id disth_id#birth_year) resid(rt)
    quietly regress ry rt, noconstant vce(cluster disth_id)
    boottest rt, reps(999) seed(20261208) nograph
    addn `H' wcb_`o' "Wild cluster bootstrap p (Rademacher, 999 reps, FWL residuals)" "`=string(r(p), "%5.3f")'" "15_numbers.do boottest"
    * Associational benchmark: no mother FE
    reghdfe `y' `t' grid `X' if `s', absorb(disth_id#birth_year) vce(cluster disth_id)
    addn `H' bols_`o' "No mother FE: Grid x shortfall" "`=string(_b[`t'], "%5.3f")'" "15_numbers.do"
    addn `H' seols_`o' "No mother FE: SE" "`=string(_se[`t'], "%5.3f")'" "15_numbers.do"
    addn `H' pols_`o' "No mother FE: p" "`=string(2*ttail(e(df_r), abs(_b[`t']/_se[`t'])), "%5.3f")'" "15_numbers.do"
    addn `H' bgrid_`o' "No mother FE: grid main effect" "`=string(_b[grid], "%5.2f")'" "15_numbers.do"
    addn `H' segrid_`o' "No mother FE: grid main effect SE" "`=string(_se[grid], "%5.2f")'" "15_numbers.do"
}

* ======================= Robustness, placebo, heterogeneity, balance =======================
gen recent15 = months_before_interview <= 180
gen after_move = (born_before_move == 0) | (always_lived_here == 1)
gen poor = inlist(windex5, 1, 2) if !missing(windex5)
foreach o in nn inf {
    local y = cond("`o'" == "nn", "nn1000", "inf1000")
    local s = cond("`o'" == "nn", "sample_nn", "sample_inf")
    local t = "grid_sf_`o'"
    foreach spec in no_offgrid no_karachi after_move recent15 no_imputed weighted monthly {
        local c "`s'"
        local w ""
        local tt "`t'"
        if "`spec'" == "no_offgrid" local c "`s' & offgrid == 0"
        if "`spec'" == "no_karachi" local c "`s' & karachi == 0"
        if "`spec'" == "after_move" local c "`s' & after_move == 1"
        if "`spec'" == "recent15"   local c "`s' & recent15 == 1"
        if "`spec'" == "no_imputed" local c "`s' & dob_imputed == 0"
        if "`spec'" == "weighted"   local w "[aw = wmweight]"
        if "`spec'" == "monthly" {
            capture drop tmo
            gen tmo = grid * sf_`o'_mo
            local tt "tmo"
            local c "`s' & !missing(sf_`o'_mo)"
        }
        quietly reghdfe `y' `tt' `X' if `c' `w', `FE'
        addn `H' r_`spec'_`o' "Robustness `spec': coefficient" "`=string(_b[`tt'], "%5.3f")'" "15_numbers.do"
        addn `H' rse_`spec'_`o' "Robustness `spec': SE" "`=string(_se[`tt'], "%5.3f")'" "15_numbers.do"
        addn `H' rN_`spec'_`o' "Robustness `spec': N" "`=string(e(N), "%12.0fc")'" "15_numbers.do"
    }
    * Placebo: off-grid vs none
    capture drop pl
    gen pl = offgrid * sf_`o'_fy
    quietly reghdfe `y' pl `X' if `s' & grid == 0, `FE'
    addn `H' plb_`o' "Placebo off-grid x shortfall" "`=string(_b[pl], "%5.3f")'" "15_numbers.do"
    addn `H' plse_`o' "Placebo SE" "`=string(_se[pl], "%5.3f")'" "15_numbers.do"
    addn `H' plp_`o' "Placebo p" "`=string(2*ttail(e(df_r), abs(_b[pl]/_se[pl])), "%5.3f")'" "15_numbers.do"
    addn `H' plN_`o' "Placebo N" "`=string(e(N), "%12.0fc")'" "15_numbers.do"
    * Heterogeneity
    foreach h in hot_birth poor {
        capture drop ht hs hg
        gen ht = `h' * `t'
        gen hs = `h' * sf_`o'_fy
        gen hg = `h' * grid
        quietly reghdfe `y' `t' ht hs hg `X' if `s', `FE'
        addn `H' h_`h'_`o' "Heterogeneity `h': interaction" "`=string(_b[ht], "%5.3f")'" "15_numbers.do"
        addn `H' hse_`h'_`o' "Heterogeneity `h': interaction SE" "`=string(_se[ht], "%5.3f")'" "15_numbers.do"
        addn `H' hm_`h'_`o' "Heterogeneity `h': main term" "`=string(_b[`t'], "%5.3f")'" "15_numbers.do"
        addn `H' hmse_`h'_`o' "Heterogeneity `h': main term SE" "`=string(_se[`t'], "%5.3f")'" "15_numbers.do"
    }
}
foreach v in female multiple {
    quietly reghdfe `v' grid_sf_nn if sample_nn, `FE'
    addn `H' bal_`v' "Balance `v' on Grid x shortfall (per pp)" "`=string(_b[grid_sf_nn], "%8.5f")'" "15_numbers.do"
    addn `H' balse_`v' "Balance `v' SE" "`=string(_se[grid_sf_nn], "%8.5f")'" "15_numbers.do"
    addn `H' balp_`v' "Balance `v' p" "`=string(2*ttail(e(df_r), abs(_b[grid_sf_nn]/_se[grid_sf_nn])), "%5.3f")'" "15_numbers.do"
    addn `H' baljump_`v' "Balance `v': implied change over crisis jump (pp)" "`=string(100*(`cri'-`pre')*_b[grid_sf_nn], "%4.1f")'" "15_numbers.do"
}

* ======================= Event-study tests (from 13_eventstudy.do outputs) =======================
foreach o in nn1000 inf1000 {
    import delimited "$ROOT/output/eventstudy_binned_`o'.csv", clear
    quietly summarize p_pretrend
    addn `H' es_pre_`o' "Binned event study: pre-trend p (1997-2002 vs 2003-05)" "`=string(r(mean), "%4.2f")'" "13_eventstudy.do"
    import delimited "$ROOT/output/eventstudy_yearly_`o'.csv", clear
    quietly summarize p_pretrend
    addn `H' esy_pre_`o' "Yearly event study: pre-trend p (1997-2003)" "`=string(r(mean), "%4.3f")'" "13_eventstudy.do"
}

* ======================= Shortfall series =======================
import delimited "$ROOT/analysis/shortfall_annual.csv", clear
foreach fy in 2004 2005 2006 2007 2008 2009 2014 2015 2016 2017 2018 2019 {
    quietly summarize shortfall_share if fy_start == `fy'
    addn `H' sf_fy`fy' "NTDC shortfall share FY`fy'-`=`fy'+1-2000'" "`=string(100*r(mean), "%4.1f")'" "shortfall_annual.csv"
}
quietly summarize shortfall_mw if fy_start == 2016
addn `H' sfmw_fy2016 "NTDC shortfall MW FY2016-17" "`=string(r(mean), "%5.0fc")'" "shortfall_annual.csv"
gen fy = fy_start
twoway (bar shortfall_share fy if fy <= 2019, color(gs9) barwidth(0.8)), ///
    ytitle("Load shed at peak, share of computed demand") xtitle("Fiscal year (start)") ///
    xlabel(1996(2)2019, angle(45)) ylabel(0(.05).3, format(%3.2f)) legend(off) ///
    graphregion(color(white)) plotregion(color(white)) ///
    note("Source: NTDC Power System Statistics 2024, Table 1.9 (computed minus recorded peak).", size(vsmall))
graph export "$ROOT/output/figures/fig1_shortfall.png", replace width(2400)
graph export "$ROOT/output/figures/fig1_shortfall.pdf", replace

postclose `H'
use "$ROOT/output/numbers_tmp.dta", clear
export delimited "$ROOT/output/numbers.csv", replace
list key value, clean noobs
