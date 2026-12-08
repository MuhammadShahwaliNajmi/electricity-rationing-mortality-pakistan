* 31_fig1.do
* Figure 1 after review (R2 M1d, m20): annual NTDC share through 2023-24 plus the monthly series.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_fig_tmp.dta", replace
import delimited "$ROOT/analysis/shortfall_annual.csv", clear
foreach fy in 2020 2021 2022 2023 {
    quietly summarize shortfall_share if fy_start == `fy'
    post `H' ("sf_fy`fy'") ("NTDC shortfall share FY`fy'") ("`=string(100*r(mean), "%4.1f")'") ("31_fig1.do")
}
quietly summarize computed_peak if fy_start == 2004
local c04 = r(mean)
quietly summarize computed_peak if fy_start == 2016
post `H' ("cp_growth") ("Computed peak growth 2004-05 to 2016-17 (%)") ("`=string(100*(r(mean)/`c04'-1), "%3.0f")'") ("31_fig1.do")
quietly summarize recorded_peak if fy_start == 2004
local r04 = r(mean)
quietly summarize recorded_peak if fy_start == 2016
post `H' ("rp_growth") ("Recorded peak growth 2004-05 to 2016-17 (%)") ("`=string(100*(r(mean)/`r04'-1), "%3.0f")'") ("31_fig1.do")
postclose `H'
gen t = fy_start + 0.5
gen share = 100 * shortfall_share
tempfile ann
save `ann'
import delimited "$ROOT/analysis/shortfall_monthly.csv", clear
gen t = year + (month - 0.5) / 12
gen share_m = 100 * shortfall_share
append using `ann'
twoway (line share_m t, lcolor(gs11) lwidth(thin)) (connected share t, lcolor(black) mcolor(black) msize(small)), ///
    ytitle("Load shed at peak, % of computed demand") xtitle("Year") xlabel(1996(4)2024) ///
    legend(order(2 "Fiscal-year (annual peaks)" 1 "Monthly") rows(1) size(small)) ///
    graphregion(color(white)) plotregion(color(white))
graph export "$ROOT/output/figures/fig1_shortfall.png", replace width(2400)
graph export "$ROOT/output/figures/fig1_shortfall.pdf", replace
use "$ROOT/output/numbers_fig_tmp.dta", clear
export delimited "$ROOT/output/numbers_fig.csv", replace
list key value, clean noobs
