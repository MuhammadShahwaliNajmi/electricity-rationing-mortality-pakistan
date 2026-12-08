* 01_build_births.do
* Builds one birth-level file from the four MICS6 full birth histories
* (Punjab 2017-18, Sindh 2018-19, Khyber Pakhtunkhwa 2019, Balochistan 2019-20).
* Inputs : Data_v2/stata/<survey>_{bh,hh,wm}.dta (converted from the UNICEF .sav files)
* Output : Data_v2/analysis/births_mics6.dta
* Birth variables come from bh; district, area, electricity and wealth from hh;
* interview date, mother's birth date, education and residence duration from wm.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
global IN   "$ROOT/stata"
global OUT  "$ROOT/analysis"
capture mkdir "$OUT"

tempfile all
local first = 1
local svy Punjab_2017_MICS6 Sindh_2018_MICS6 Khyber_Pakhtunkhwa_2019_MICS6 Balochistan_2019_MICS6
local prov Punjab Sindh KP Balochistan
local n : word count `svy'

forvalues k = 1/`n' {
    local s : word `k' of `svy'
    local p : word `k' of `prov'

    * Household file: district, area, electricity, wealth, design
    use "$IN/`s'_hh.dta", clear
    decode HH7, gen(district_name)
    keep HH1 HH2 HH6 district_name HC8 windex5 wscore hhweight
    rename HH6 area
    tempfile hh
    save `hh'

    * Women's file: dates, education, residence
    use "$IN/`s'_wm.dta", clear
    capture confirm variable WB15
    if _rc gen WB15 = .
    capture confirm variable welevel
    if _rc gen welevel = .
    keep HH1 HH2 LN WDOI WDOB WB15 welevel wmweight
    tempfile wm
    save `wm'

    * Birth histories
    use "$IN/`s'_bh.dta", clear
    keep HH1 HH2 LN BHLN BH2 BH3 BH4C BH4D BH4F BH5 BH9U BH9N BH9C BH9F
    merge m:1 HH1 HH2 LN using `wm', keep(match master) gen(m_wm)
    merge m:1 HH1 HH2 using `hh', keep(match master) gen(m_hh)
    gen str12 province = "`p'"
    gen str30 survey = "`s'"

    if `first' {
        save `all'
        local first = 0
    }
    else {
        append using `all'
        save `all', replace
    }
}

use `all', clear

* ---- Identifiers -----------------------------------------------------------
egen mother_id = group(survey HH1 HH2 LN)
egen hh_id     = group(survey HH1 HH2)
egen cluster_id = group(survey HH1)
replace district_name = proper(trim(district_name))
egen district_id = group(province district_name)

* ---- Dates (century month code: CMC 1 = January 1900) -------------------
rename BH4C dob_cmc
gen birth_year  = 1900 + floor((dob_cmc - 1) / 12)
gen birth_month = dob_cmc - 12 * (birth_year - 1900)
gen mother_age_birth = (dob_cmc - WDOB) / 12
gen months_before_interview = WDOI - dob_cmc

* ---- Outcomes ---------------------------------------------------------------
gen died = (BH5 == 2) if inlist(BH5, 1, 2)
* Neonatal: died in the first 28 days. Units 1 = days, 2 = months, 3 = years.
gen neonatal = 0 if died == 0
replace neonatal = 1 if died == 1 & ((BH9U == 1 & BH9N < 28) | (BH9U == 2 & BH9N == 0))
replace neonatal = 0 if died == 1 & missing(neonatal) & ((BH9U == 1 & inrange(BH9N, 28, 97)) | (BH9U == 2 & inrange(BH9N, 1, 97)) | (BH9U == 3 & inrange(BH9N, 0, 97)))
* Infant: died before 12 months, using the imputed age in months (DHS/MICS convention)
gen infant = 0 if died == 0
replace infant = 1 if died == 1 & BH9C < 12
replace infant = 0 if died == 1 & BH9C >= 12 & !missing(BH9C)
* Full exposure to the outcome window (no right-censoring): a birth in month m interviewed in month m+1
* may have lived only one day, so neonatal needs >= 2 months and infant >= 13 months before the interview
replace neonatal = . if months_before_interview < 2
replace infant   = . if months_before_interview < 13

* ---- Child covariates (pre-determined only) --------------------------------
gen female = (BH3 == 2) if inlist(BH3, 1, 2)
gen multiple = (BH2 == 2) if inlist(BH2, 1, 2)
bysort mother_id (dob_cmc BHLN): gen birth_order = _n
gen dob_imputed = (BH4F > 1) if !missing(BH4F)

* ---- Household electricity at interview --------------------------------------
gen grid    = (HC8 == 1) if inlist(HC8, 1, 2, 3)
gen offgrid = (HC8 == 2) if inlist(HC8, 1, 2, 3)
gen noelec  = (HC8 == 3) if inlist(HC8, 1, 2, 3)

* ---- Residence (WB15: years in current place; 95 = always) -----------------
gen always_lived_here = (WB15 == 95) if !missing(WB15) & WB15 != 99
gen years_here = WB15 if inrange(WB15, 0, 94)
gen moved_in_year = 1900 + floor((WDOI - 1) / 12) - years_here
gen born_before_move = birth_year < moved_in_year if !missing(moved_in_year)

label var neonatal "Died within 28 days of birth"
label var infant   "Died before age 12 months"
label var grid     "Household connected to the grid (at interview)"
label var offgrid  "Household has off-grid electricity only (at interview)"

compress
save "$OUT/births_mics6.dta", replace

* ---- Inventory ---------------------------------------------------------------
tab province, missing
tab m_wm m_hh
tab birth_year if birth_year >= 1990
tabstat neonatal infant grid offgrid noelec, by(province) stat(mean n) format(%6.3f)
egen tag_d = tag(district_id)
count if tag_d
di "Districts: " r(N)
drop tag_d
