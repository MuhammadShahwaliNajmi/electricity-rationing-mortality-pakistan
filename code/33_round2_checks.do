* 33_round2_checks.do
* Second review round (R4, R5, R6, R7). Planned analyses that were not reported, and checks on the
* >= 90%-electrified subsample:
*  1 pre-specified wealth heterogeneity (design document: larger effects for poorer households)
*  2 grid x wealth-quintile x birth-year FE; grid x birth order and grid x maternal age controls
*  3 births within 10 years of interview; excluding Karachi and Lahore; 6- and 12-month windows
*  4 binary contrast with 2008-2017 strictly and with a 2002-04 pre-period
*  5 minimum-distance test that yearly event-study coefficients are proportional to cohort exposure
*  6 break-date scan: binary Grid x 1[year >= k], k = 1999..2017; randomization p of the 2008 break
*  7 >= 90% subsample: difference from other districts, grid trend, binary contrast, balance
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_round2b_tmp.dta", replace

* Monthly series with each fiscal year's share assigned to its twelve months, by CMC
import delimited "$ROOT/analysis/shortfall_annual.csv", clear
keep fy_start shortfall_share
expand 12
bysort fy_start: gen m = _n
gen cmc = (fy_start - 1900) * 12 + 6 + m
gen sfm = 100 * shortfall_share
keep cmc sfm
tempfile mon
save `mon'

use "$ROOT/analysis/births_analysis.dta", clear
preserve
import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre
tempfile ex
save `ex'
restore
merge m:1 province dist_h using `ex', keep(match master) nogen
gen hi = elec_pre >= .90 & !missing(elec_pre)
gen nn1000 = 1000 * neonatal
gen grid_sf_nn = grid * sf_nn_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"
capture program drop pb
program define pb
    args H key what v
    post `H' ("`key'") ("`what'") ("`=string(_b[`v'], "%6.3f")' (`=string(_se[`v'], "%5.3f")')") ("33")
    post `H' ("`key'_p") ("p") ("`=string(2*ttail(e(df_r), abs(_b[`v']/_se[`v'])), "%5.3f")'") ("33")
    post `H' ("`key'_N") ("N") ("`=string(e(N), "%9.0fc")'") ("33")
end

* 1 Wealth heterogeneity (poor = two lowest quintiles at interview)
gen poor = windex5 <= 2 if !missing(windex5)
gen grid_sf_poor = grid_sf_nn * poor
gen sf_poor = sf_nn_fy * poor
reghdfe nn1000 grid_sf_nn grid_sf_poor sf_poor `X' if sample_nn, `FE'
pb `H' het_poor_int "Grid x shortfall x poor" grid_sf_poor
lincom grid_sf_nn + grid_sf_poor
post `H' ("het_poor_eff") ("Effect among poor") ("`=string(r(estimate), "%6.3f")' (`=string(r(se), "%5.3f")')") ("33")
post `H' ("het_nonpoor_eff") ("Effect among non-poor") ("`=string(_b[grid_sf_nn], "%6.3f")' (`=string(_se[grid_sf_nn], "%5.3f")')") ("33")

* 2 Richer controls
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year grid#windex5#birth_year) vce(cluster disth_id)
pb `H' r_gwy "Grid x wealth quintile x birth-year FE" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn, absorb(mother_id disth_id#birth_year grid#bord grid#mage_bin) vce(cluster disth_id)
pb `H' r_gbm "Grid x birth order and grid x maternal age" grid_sf_nn

* 3 Recall, cities, windows
reghdfe nn1000 grid_sf_nn `X' if sample_nn & months_before_interview <= 120, `FE'
pb `H' r_10y "Births within 10 years of interview" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & karachi != 1 & dist_h != "Lahore", `FE'
pb `H' r_nokl "Excluding Karachi and Lahore" grid_sf_nn
foreach w in 6 12 {
    gen double acc = 0
    forvalues k = 0/`w' {
        gen cmc = dob_cmc - `k'
        merge m:1 cmc using `mon', keep(master match) nogen
        replace acc = acc + sfm
        drop cmc sfm
    }
    gen grid_sf_w`w' = grid * acc / (`w' + 1)
    drop acc
    reghdfe nn1000 grid_sf_w`w' `X' if sample_nn, `FE'
    pb `H' r_w`w' "Window `w' months before birth through birth month" grid_sf_w`w'
}

* 4 Binary contrasts
gen gc17 = grid * (birth_year >= 2008) if inrange(birth_year, 1997, 2004) | inrange(birth_year, 2008, 2017)
reghdfe nn1000 gc17 `X' if sample_nn, `FE'
pb `H' bin17 "Grid x born 2008-2017 vs 1997-2004 (2018 dropped)" gc17
post `H' ("bin17_lo") ("CI low") ("`=string(_b[gc17] - invttail(e(df_r), .025)*_se[gc17], "%5.1f")'") ("33")
post `H' ("bin17_hi") ("CI high") ("`=string(_b[gc17] + invttail(e(df_r), .025)*_se[gc17], "%5.1f")'") ("33")
gen gc0204 = grid * (birth_year >= 2008) if inrange(birth_year, 2002, 2004) | inrange(birth_year, 2008, 2017)
reghdfe nn1000 gc0204 `X' if sample_nn, `FE'
pb `H' bin0204 "Grid x born 2008-2017 vs 2002-2004" gc0204
quietly summarize nn1000 if e(sample)
post `H' ("bin_mde") ("MDE binary contrast 80% power, 5% (2.80 x SE)") ("`=string(2.80*_se[gc0204], "%4.1f")'") ("33")
reghdfe nn1000 gc17 `X' if sample_nn, `FE'
post `H' ("bin17_mde") ("MDE binary contrast main (2.80 x SE)") ("`=string(2.80*_se[gc17], "%4.1f")'") ("33")

* 5 Minimum-distance proportionality test, yearly coefficients (base 2004)
forvalues t = 1997/2018 {
    gen gy`t' = grid * (birth_year == `t')
}
local gys ""
forvalues t = 1997/2018 {
    if `t' != 2004 local gys "`gys' gy`t'"
}
reghdfe nn1000 `gys' `X' if sample_nn, `FE'
matrix bb = e(b)
matrix VV = e(V)
matrix bb = bb[1, 1..21]'
matrix VV = VV[1..21, 1..21]
preserve
keep if sample_nn
collapse (mean) sf = sf_nn_fy, by(birth_year)
quietly summarize sf if birth_year == 2004
gen d = sf - r(mean)
drop if birth_year == 2004
mkmat d, matrix(dd)
restore
mata {
    b = st_matrix("bb"); V = st_matrix("VV"); d = st_matrix("dd")
    Vi = invsym(V)
    beta = invsym(d' * Vi * d) * d' * Vi * b
    e = b - d * beta
    J = e' * Vi * e
    st_numscalar("mdb", beta); st_numscalar("mdse", sqrt(invsym(d' * Vi * d)))
    st_numscalar("J", J); st_numscalar("Jp", chi2tail(20, J))
}
post `H' ("md_beta") ("Minimum-distance dose coefficient") ("`=string(mdb, "%5.3f")' (`=string(mdse, "%5.3f")')") ("33")
post `H' ("md_J") ("J statistic, 20 df") ("`=string(J, "%4.1f")'") ("33")
post `H' ("md_Jp") ("J p-value") ("`=string(Jp, "%5.3f")'") ("33")

* 6 Break-date scan
local t08 = .
local tlist ""
forvalues k = 1999/2017 {
    capture drop gk
    gen gk = grid * (birth_year >= `k')
    quietly reghdfe nn1000 gk `X' if sample_nn, `FE'
    local tk = _b[gk] / _se[gk]
    di "BREAK `k': b = " %6.2f _b[gk] " t = " %5.2f `tk'
    local tlist "`tlist' `tk'"
    if `k' == 2008 local t08 = `tk'
}
local n = 0
local ge = 0
foreach tk of local tlist {
    local ++n
    if abs(`tk') >= abs(`t08') local ++ge
}
post `H' ("brk_t08") ("t of 2008 break") ("`=string(`t08', "%4.2f")'") ("33")
post `H' ("brk_rank") ("Rank of 2008 among break dates by |t|") ("`ge'") ("33")
post `H' ("brk_n") ("Number of break dates") ("`n'") ("33")
post `H' ("brk_p") ("Break-date randomization p") ("`=string(`ge'/`n', "%4.2f")'") ("33")

* 7 >= 90% subsample
gen grid_sf_hi = grid_sf_nn * hi
reghdfe nn1000 grid_sf_nn grid_sf_hi `X' if sample_nn, `FE'
pb `H' hi_diff "Difference, >= 90% districts minus others" grid_sf_hi
gen gtr = grid * (birth_year - 2004)
reghdfe nn1000 grid_sf_nn gtr `X' if sample_nn & hi, `FE'
pb `H' hi_trend "Subsample with grid-specific linear trend" grid_sf_nn
reghdfe nn1000 gc17 `X' if sample_nn & hi, `FE'
pb `H' hi_bin "Subsample binary contrast" gc17
egen tm = tag(mother_id) if sample_nn & hi & e(sample)
quietly count if tm & grid == 0
post `H' ("hi_ctrl_mothers") ("Unconnected identifying mothers, subsample binary") ("`r(N)'") ("33")
reghdfe nn1000 gc0204 `X' if sample_nn & hi, `FE'
pb `H' hi_bin0204 "Subsample binary contrast vs 2002-04" gc0204
reghdfe nn1000 grid_sf_nn `X' if sample_nn & !hi, `FE'
pb `H' lo_main "Districts below 90%" grid_sf_nn
reghdfe multiple grid_sf_nn female i.bord i.mage_bin i.birth_month if sample_nn, `FE'
pb `H' bal_multiple "Balance: multiple birth" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & area == 1, `FE'
pb `H' r_urban "Urban households" grid_sf_nn
reghdfe nn1000 grid_sf_nn `X' if sample_nn & area == 2, `FE'
pb `H' r_rural "Rural households" grid_sf_nn
postclose `H'
use "$ROOT/output/numbers_round2b_tmp.dta", clear
replace key = "r2b_" + key
export delimited "$ROOT/output/numbers_round2b.csv", replace
list key value, clean noobs
