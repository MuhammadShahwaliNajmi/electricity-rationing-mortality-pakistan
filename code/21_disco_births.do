* 21_disco_births.do
* Pre-analysis plan v2, primary specification and pre-specified checks (run after the validation step).
* y = b1 Grid x SF + b2 Grid x SF x HighLoss + mother FE + district x birth-year FE + X ; Karachi excluded.
* Validation failed (lit share p = 0.128; see 20_disco_validation.do), so per the plan these results are
* reported as exploratory and are not used to claim effects.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
import delimited "$ROOT/analysis/disco_district.csv", clear varnames(1)
keep province dist_h disco loss1617 highloss verify
rename verify verify_disco
tempfile dc
save `dc'
use "$ROOT/analysis/births_analysis.dta", clear
merge m:1 province dist_h using `dc', keep(match master) nogen
keep if disco != "KE"
egen disco_id = group(disco)
gen nn1000 = 1000 * neonatal
gen inf1000 = 1000 * infant
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"
gen tribal = disco == "TESCO"
gen lossz = (loss1617 - 20) / 10

foreach o in nn inf {
    local y = cond("`o'" == "nn", "nn1000", "inf1000")
    local s = cond("`o'" == "nn", "sample_nn", "sample_inf")
    gen g_`o'   = grid * sf_`o'_fy
    gen ghl_`o' = grid * sf_`o'_fy * highloss
    gen gl_`o'  = grid * sf_`o'_fy * lossz
    * Primary
    reghdfe `y' g_`o' ghl_`o' `X' if `s', `FE'
    di "PRIMARY | `y' | b1 = " %6.3f _b[g_`o'] " (" %5.3f _se[g_`o'] ") | b2 = " %6.3f _b[ghl_`o'] " (" %5.3f _se[ghl_`o'] ") p = " %5.3f 2*ttail(e(df_r), abs(_b[ghl_`o']/_se[ghl_`o'])) " | N = " e(N)
    * DISCO-level wild cluster bootstrap (Webb) via FWL residuals
    capture drop es ry rx
    gen es = e(sample)
    quietly reghdfe `y' g_`o' `X' if es, absorb(mother_id disth_id#birth_year) resid(ry)
    quietly reghdfe ghl_`o' g_`o' `X' if es, absorb(mother_id disth_id#birth_year) resid(rx)
    quietly regress ry rx, noconstant vce(cluster disco_id)
    boottest rx, reps(9999) weighttype(webb) seed(20261208) nograph
    di "PRIMARY | `y' | DISCO wild bootstrap p = " %5.3f r(p)
    * Check 3: continuous loss
    quietly reghdfe `y' g_`o' gl_`o' `X' if `s', `FE'
    di "CHECK continuous loss | `y' | b = " %6.3f _b[gl_`o'] " (" %5.3f _se[gl_`o'] ")"
    * Check 2: province-specific linear trends in the grid gap
    capture drop t_*
    foreach p in Punjab Sindh KP Balochistan {
        gen t_`p' = grid * (province == "`p'") * (birth_year - 2004)
    }
    quietly reghdfe `y' g_`o' ghl_`o' t_* `X' if `s', `FE'
    di "CHECK prov trends | `y' | b2 = " %6.3f _b[ghl_`o'] " (" %5.3f _se[ghl_`o'] ")"
    * Check 6: excluding TESCO districts and flagged districts
    quietly reghdfe `y' g_`o' ghl_`o' `X' if `s' & !tribal & verify_disco == 0, `FE'
    di "CHECK excl TESCO+flagged | `y' | b2 = " %6.3f _b[ghl_`o'] " (" %5.3f _se[ghl_`o'] ")"
    * Check 4: placebo off-grid vs none
    capture drop po pohl
    gen po = offgrid * sf_`o'_fy
    gen pohl = offgrid * sf_`o'_fy * highloss
    quietly reghdfe `y' po pohl `X' if `s' & grid == 0, `FE'
    di "CHECK placebo offgrid | `y' | b2 = " %6.3f _b[pohl] " (" %5.3f _se[pohl] ")"
}
* Check 5: balance
foreach v in female multiple {
    quietly reghdfe `v' g_nn ghl_nn if sample_nn, `FE'
    di "CHECK balance | `v' | b2 = " %8.5f _b[ghl_nn] " (" %8.5f _se[ghl_nn] ") p = " %5.3f 2*ttail(e(df_r), abs(_b[ghl_nn]/_se[ghl_nn]))
}
* Check 1: event study Grid x period x HighLoss (base 2003-05)
recode birth_year (1997/1999 = 1) (2000/2002 = 2) (2003/2005 = 3) (2006/2007 = 4) (2008/2010 = 5) ///
                  (2011/2013 = 6) (2014/2016 = 7) (2017/2018 = 8) (else = .), gen(period)
forvalues k = 1/8 {
    gen gp`k' = grid * (period == `k')
    gen ghp`k' = grid * highloss * (period == `k')
}
reghdfe nn1000 gp1 gp2 gp4 gp5 gp6 gp7 gp8 ghp1 ghp2 ghp4 ghp5 ghp6 ghp7 ghp8 `X' if sample_nn, `FE'
test ghp1 ghp2
di "CHECK event study | nn1000 | pre-trend p = " %5.3f r(p)
local line ""
foreach k in 1 2 4 5 6 7 8 {
    local line = "`line' p`k':" + string(_b[ghp`k'], "%6.2f") + "(" + string(_se[ghp`k'], "%5.2f") + ")"
}
di "CHECK event coefs |`line'"
