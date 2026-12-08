* 24_heat_births.do
* Pre-analysis plan addendum B (heat x rationing). Primary coefficient c3 on Grid x SF x HotDays.
* y = c1 Grid x SF + c2 Grid x Hot + c3 Grid x SF x Hot + c4 SF x Hot + c5 Hot
*     + mother FE + district x birth-year FE + district x birth-month FE + X ; births from 2000 (monthly SF).

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
import delimited "$ROOT/analysis/heat_district_cmc.csv", clear varnames(1)
tempfile h
save `h'
use "$ROOT/analysis/births_analysis.dta", clear
merge m:1 province dist_h dob_cmc using `h', keep(match master) gen(m_heat)
tab m_heat if sample_nn & birth_year >= 2000
gen nn1000 = 1000 * neonatal
local X "female multiple i.bord i.mage_bin"
local FE "absorb(mother_id disth_id#birth_year disth_id#birth_month) vce(cluster disth_id)"
gen s = sample_nn & birth_year >= 2000 & !missing(sf1m, hot40)
foreach thr in 40 38 {
    capture drop g_sf g_h g_sf_h sf_h
    gen g_sf   = grid * sf1m
    gen g_h    = grid * hot`thr'
    gen g_sf_h = grid * sf1m * hot`thr'
    gen sf_h   = sf1m * hot`thr'
    reghdfe nn1000 g_sf g_h g_sf_h sf_h hot`thr' `X' if s, `FE'
    di "HEAT | thr `thr' | c3 = " %7.4f _b[g_sf_h] " (" %6.4f _se[g_sf_h] ") p = " %5.3f 2*ttail(e(df_r), abs(_b[g_sf_h]/_se[g_sf_h])) " | c2 = " %7.3f _b[g_h] " (" %5.3f _se[g_h] ") | N = " e(N)
    quietly summarize hot`thr' if e(sample)
    di "HEAT | thr `thr' | mean hot days = " %5.2f r(mean) " sd = " %5.2f r(sd)
    if `thr' == 40 {
        * Excluding Karachi
        quietly reghdfe nn1000 g_sf g_h g_sf_h sf_h hot40 `X' if s & karachi == 0, `FE'
        di "HEAT CHECK excl Karachi | c3 = " %7.4f _b[g_sf_h] " (" %6.4f _se[g_sf_h] ")"
        * Placebo: households without electricity only (Grid terms drop; test SF x Hot)
        quietly reghdfe nn1000 sf_h hot40 `X' if s & noelec == 1, `FE'
        di "HEAT CHECK no-electricity SF x Hot = " %7.4f _b[sf_h] " (" %6.4f _se[sf_h] ")"
    }
}
