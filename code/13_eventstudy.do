* 13_eventstudy.do
* Event studies with an explicit base period. (Factor notation "ib3.period#1.grid" keeps the base
* period's interaction, so with mother FE Stata dropped the last period instead; explicit dummies fix it.)
* Spec: y = sum_{k != base} b_k Grid x 1[period = k] + mother FE + district x birth-year FE + X + e
* Outputs: output/eventstudy_{binned,yearly}_{nn1000,inf1000}.csv and PNG and PDF figures in output/figures

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear
gen nn1000  = 1000 * neonatal
gen inf1000 = 1000 * infant
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"

* Periods: 1 1997-99, 2 2000-02, 3 2003-05 (base), 4 2006-07, 5 2008-10, 6 2011-13, 7 2014-16, 8 2017-18
recode birth_year (1997/1999 = 1) (2000/2002 = 2) (2003/2005 = 3) (2006/2007 = 4) (2008/2010 = 5) ///
                  (2011/2013 = 6) (2014/2016 = 7) (2017/2018 = 8) (else = .), gen(period)
forvalues k = 1/8 {
    gen gp`k' = grid * (period == `k')
}
forvalues t = 1997/2018 {
    gen gy`t' = grid * (birth_year == `t')
}

foreach y in nn1000 inf1000 {
    local s = cond("`y'" == "nn1000", "sample_nn", "sample_inf")

    * Binned
    reghdfe `y' gp1 gp2 gp4 gp5 gp6 gp7 gp8 `X' if `s', `FE'
    test gp1 gp2
    local p_pre = r(p)
    test gp5 gp6 gp7
    local p_crisis = r(p)
    di "BINNED `y' | pre-trend p = " %5.3f `p_pre' " | crisis (2008-16) joint p = " %5.3f `p_crisis'
    preserve
    clear
    set obs 8
    gen period = _n
    gen b = 0
    gen se = .
    foreach k in 1 2 4 5 6 7 8 {
        replace b  = _b[gp`k']  if period == `k'
        replace se = _se[gp`k'] if period == `k'
    }
    gen lo = b - 1.96 * se
    gen hi = b + 1.96 * se
    gen p_pretrend = `p_pre'
    label define per 1 "1997-99" 2 "2000-02" 3 "2003-05" 4 "2006-07" 5 "2008-10" 6 "2011-13" 7 "2014-16" 8 "2017-18"
    label values period per
    export delimited "$ROOT/output/eventstudy_binned_`y'.csv", replace
    list period b se, clean noobs
    local ttl = cond("`y'" == "nn1000", "Neonatal deaths per 1,000 births", "Infant deaths per 1,000 births")
    twoway (rcap lo hi period, lcolor(gs8)) (scatter b period, mcolor(black) msymbol(O)), ///
        yline(0, lpattern(dash) lcolor(gs10)) xline(3.5, lpattern(dot) lcolor(gs10)) ///
        xlabel(1(1)8, valuelabel angle(30) labsize(small)) xtitle("Birth cohort") ytitle("`ttl'") ///
        title("Grid-connected minus unconnected, relative to 2003-05", size(medsmall)) legend(off) ///
        note("Mother FE and district x birth-year FE. 95% CI, SE clustered by district. Pre-trend p = `: di %4.2f `p_pre''.", size(vsmall)) ///
        graphregion(color(white)) plotregion(color(white))
    graph export "$ROOT/output/figures/eventstudy_binned_`y'.png", replace width(2400)
    graph export "$ROOT/output/figures/eventstudy_binned_`y'.pdf", replace
    restore

    * Yearly (base 2004)
    local gys ""
    forvalues t = 1997/2018 {
        if `t' != 2004 local gys "`gys' gy`t'"
    }
    reghdfe `y' `gys' `X' if `s', `FE'
    test gy1997 gy1998 gy1999 gy2000 gy2001 gy2002 gy2003
    local p_pre_y = r(p)
    di "YEARLY `y' | pre-trend p (1997-2003) = " %5.3f `p_pre_y'
    preserve
    clear
    set obs 22
    gen year = 1996 + _n
    gen b = 0
    gen se = .
    forvalues t = 1997/2018 {
        if `t' != 2004 {
            replace b  = _b[gy`t']  if year == `t'
            replace se = _se[gy`t'] if year == `t'
        }
    }
    gen p_pretrend = `p_pre_y'
    export delimited "$ROOT/output/eventstudy_yearly_`y'.csv", replace
    restore
}

* Residence check: births after the mother moved to her current place (or always lived there)
gen grid_sf_nn  = grid * sf_nn_fy
gen grid_sf_inf = grid * sf_inf_fy
gen after_move = (born_before_move == 0) | (always_lived_here == 1)
quietly reghdfe nn1000 grid_sf_nn `X' if sample_nn & after_move == 1, `FE'
di "ROB | after_move | nn1000 | b = " %7.3f _b[grid_sf_nn] " | se = " %7.3f _se[grid_sf_nn] " | N = " e(N)
quietly reghdfe inf1000 grid_sf_inf `X' if sample_inf & after_move == 1, `FE'
di "ROB | after_move | inf1000 | b = " %7.3f _b[grid_sf_inf] " | se = " %7.3f _se[grid_sf_inf] " | N = " e(N)
