* 20_disco_validation.do
* Pre-analysis plan v2, validation step: district lights on Shortfall x HighLoss.
* lit_share (and ln lights) ~ SF_t x HighLoss_c + district FE + province x year FE; 1997-2019; Karachi excluded.
* Also an event-study version: HighLoss x year, base 2004.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
import delimited "$ROOT/analysis/shortfall_annual.csv", clear
gen year = fy_start + 1
keep year shortfall_share
rename shortfall_share sf_fy
tempfile a
save `a'
import delimited "$ROOT/analysis/shortfall_monthly.csv", clear
collapse (mean) sf_mo = shortfall_share, by(year)
merge 1:1 year using `a', nogen
gen sf = 100 * cond(!missing(sf_mo), sf_mo, sf_fy)
keep year sf
tempfile sf
save `sf'
import delimited "$ROOT/analysis/disco_district.csv", clear varnames(1)
tempfile dc
save `dc'
import delimited "$ROOT/analysis/nightlights_district_year.csv", clear varnames(1)
merge m:1 year using `sf', keep(match) nogen
merge m:1 province dist_h using `dc', keep(match) nogen
keep if inrange(year, 1997, 2019) & disco != "KE"
egen d = group(province dist_h)
egen p = group(province)
gen ln_lights = ln(ntl_sum + 1)
gen sf_hl = sf * highloss
gen sf_loss = sf * (loss1617 - 20) / 10
foreach y in lit_share ln_lights {
    reghdfe `y' sf_hl, absorb(d p#year) vce(cluster d)
    di "VALID | `y' | HighLoss: b = " %8.5f _b[sf_hl] " se = " %8.5f _se[sf_hl] " p = " %5.3f 2*ttail(e(df_r), abs(_b[sf_hl]/_se[sf_hl])) " N = " e(N)
    reghdfe `y' sf_hl, absorb(d year) vce(cluster d)
    di "VALID | `y' | HighLoss, year FE only: b = " %8.5f _b[sf_hl] " se = " %8.5f _se[sf_hl] " p = " %5.3f 2*ttail(e(df_r), abs(_b[sf_hl]/_se[sf_hl]))
    reghdfe `y' sf_loss, absorb(d p#year) vce(cluster d)
    di "VALID | `y' | Loss (per 10pp): b = " %8.5f _b[sf_loss] " se = " %8.5f _se[sf_loss] " p = " %5.3f 2*ttail(e(df_r), abs(_b[sf_loss]/_se[sf_loss]))
}
* Event study, year FE (province x year would absorb most HighLoss variation outside KP and Sindh)
forvalues t = 1997/2019 {
    gen hy`t' = highloss * (year == `t')
}
local hl ""
forvalues t = 1997/2019 {
    if `t' != 2004 local hl "`hl' hy`t'"
}
reghdfe lit_share `hl', absorb(d year) vce(cluster d)
test hy1997 hy1998 hy1999 hy2000 hy2001 hy2002 hy2003
di "VALID ES lit_share pre-trend p = " %5.3f r(p)
local line ""
forvalues t = 1997/2019 {
    if `t' != 2004 local line = "`line' `t':" + string(_b[hy`t'], "%6.3f")
}
di "VALID ES coefs |`line'"
