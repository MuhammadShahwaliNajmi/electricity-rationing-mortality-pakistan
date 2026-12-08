* 07_births_analysis_file.do
* Adds harmonized districts and shortfall exposure windows to the MICS6 births file.
* Exposure = average national shortfall share (load shed at peak / computed peak, NTDC) over:
*   neonatal window: 9 months before birth through the birth month (CMC dob-9 .. dob)
*   infant window:   9 months before birth through month 11 of life (CMC dob-9 .. dob+11)
* Main series: NTDC fiscal-year shares (Table 1.9) assigned to each month of the fiscal year,
* available from July 1996. Robustness series: NTDC monthly shares (Tables 3.1-3.2), from July 1999.
* Output: Data_v2/analysis/births_analysis.dta

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"

* ---- Monthly shortfall series (CMC-indexed) ------------------------------------
import delimited "$ROOT/analysis/shortfall_annual.csv", clear
keep fy_start shortfall_share
rename shortfall_share sf_fy
expand 12
bysort fy_start: gen k = _n
gen month = mod(k + 5, 12) + 1                       // k=1 -> July ... k=12 -> June
gen year = fy_start + (month <= 6)
gen cmc = (year - 1900) * 12 + month
keep cmc sf_fy
tempfile fy
save `fy'
import delimited "$ROOT/analysis/shortfall_monthly.csv", clear
keep cmc shortfall_share
rename shortfall_share sf_mo
merge 1:1 cmc using `fy', nogen
sort cmc
tempfile sf
save `sf'

* ---- Window averages for every possible birth CMC --------------------------------
* For each birth month b, average sf over [b-9, b] and [b-9, b+11]; require full coverage.
use `sf', clear
quietly summarize cmc
local lo = r(min)
local hi = r(max)
tempfile win
clear
set obs `= `hi' - `lo' + 1'
gen dob_cmc = `lo' + _n - 1
foreach s in fy mo {
    gen sf_nn_`s' = .
    gen sf_inf_`s' = .
}
save `win'
use `sf', clear
mata: S = st_data(., ("cmc", "sf_fy", "sf_mo"))
use `win', clear
mata {
    D = st_data(., "dob_cmc")
    out = J(rows(D), 4, .)
    for (i = 1; i <= rows(D); i++) {
        b = D[i]
        for (j = 2; j <= 3; j++) {
            w1 = select(S[., j], (S[., 1] :>= b - 9) :& (S[., 1] :<= b))
            w2 = select(S[., j], (S[., 1] :>= b - 9) :& (S[., 1] :<= b + 11))
            if (rows(w1) == 10 & missing(w1) == 0) out[i, 2 * (j - 2) + 1] = mean(w1)
            if (rows(w2) == 21 & missing(w2) == 0) out[i, 2 * (j - 2) + 2] = mean(w2)
        }
    }
    st_store(., ("sf_nn_fy", "sf_inf_fy", "sf_nn_mo", "sf_inf_mo"), out)
}
save `win', replace

* ---- Births ------------------------------------------------------------------------
use "$ROOT/analysis/births_mics6.dta", clear
preserve
import delimited "$ROOT/crosswalk/mics_to_disth.csv", clear varnames(1) stringcols(_all)
tempfile xw
save `xw'
restore
merge m:1 province district_name using `xw', keep(match master) gen(m_xw)
egen disth_id = group(province dist_h)
merge m:1 dob_cmc using `win', keep(match master) nogen

* Exposure in percentage points of peak demand (0-100) so coefficients read per 1 pp
foreach v in sf_nn_fy sf_inf_fy sf_nn_mo sf_inf_mo {
    replace `v' = 100 * `v'
}
label var sf_nn_fy  "Shortfall % of peak, pregnancy + birth month (fiscal-year series)"
label var sf_inf_fy "Shortfall % of peak, pregnancy + first year (fiscal-year series)"

* Pre-determined controls
gen bord = min(birth_order, 7)
gen mage_bin = 1 + (mother_age_birth >= 20) + (mother_age_birth >= 25) + (mother_age_birth >= 30) + (mother_age_birth >= 35) if !missing(mother_age_birth)
gen karachi = strpos(dist_h, "Karachi") > 0
gen hot_birth = inrange(birth_month, 5, 8)

* Analysis sample: births 1997-2018 with a complete exposure window and known electricity status
gen sample_nn  = inrange(birth_year, 1997, 2018) & !missing(neonatal, sf_nn_fy, HC8) & inlist(HC8, 1, 2, 3)
gen sample_inf = inrange(birth_year, 1997, 2018) & !missing(infant, sf_inf_fy, HC8) & inlist(HC8, 1, 2, 3)

compress
save "$ROOT/analysis/births_analysis.dta", replace

tab m_xw
count if sample_nn
count if sample_inf
tabstat sf_nn_fy sf_inf_fy sf_nn_mo, by(birth_year) stat(mean) format(%5.1f)
tabstat neonatal infant if sample_nn, by(grid) stat(mean n) format(%6.4f)
