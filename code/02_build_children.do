* 02_build_children.do
* Builds one child-level file (children under 5) from all nine Pakistan MICS rounds:
* Punjab 2011 (MICS4), Balochistan 2010 (MICS4), Punjab 2014, Sindh 2014, KP 2016-17 (MICS5),
* Punjab 2017-18, Sindh 2018-19, KP 2019, Balochistan 2019-20 (MICS6).
* Inputs : Data_v2/stata/<survey>_{ch,hh}.dta
* Output : Data_v2/analysis/children_mics.dta
* Outcomes: WHO 2006 z-scores (HAZ2, WAZ2, WHZ2) with MICS plausibility flags, diarrhoea in last 2 weeks.
* Vaccination is harmonized separately (03_build_vaccination.do) because the IM module differs by round.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
global IN   "$ROOT/stata"
global OUT  "$ROOT/analysis"

tempfile all
local first = 1
local svy Punjab_2011_MICS4 Balochistan_2010_MICS4 Punjab_2014_MICS5 Sindh_2014_MICS5 Khyber_Pakhtunkhwa_2016_MICS5 Punjab_2017_MICS6 Sindh_2018_MICS6 Khyber_Pakhtunkhwa_2019_MICS6 Balochistan_2019_MICS6
local prov Punjab Balochistan Punjab Sindh KP Punjab Sindh KP Balochistan
local rnd 4 4 5 5 5 6 6 6 6
local n : word count `svy'

forvalues k = 1/`n' {
    local s : word `k' of `svy'
    local p : word `k' of `prov'
    local r : word `k' of `rnd'

    use "$IN/`s'_hh.dta", clear
    * District identifier: HH1A in MICS4, HH7 in MICS5/6
    if `r' == 4 decode HH1A, gen(district_name)
    else decode HH7, gen(district_name)
    * Electricity: HC8A (yes/no) in MICS4/5; HC8 (grid / off-grid / none) in MICS6
    if `r' < 6 {
        gen elec_any = (HC8A == 1) if inlist(HC8A, 1, 2)
        gen grid = .
    }
    else {
        gen elec_any = inlist(HC8, 1, 2) if inlist(HC8, 1, 2, 3)
        gen grid = (HC8 == 1) if inlist(HC8, 1, 2, 3)
    }
    keep HH1 HH2 HH6 district_name elec_any grid windex5 hhweight
    rename HH6 area
    tempfile hh
    save `hh'

    use "$IN/`s'_ch.dta", clear
    keep HH1 HH2 LN HL4 CAGE CDOB CDOI HAZ2 WAZ2 WHZ2 HAZFLAG WAZFLAG WHZFLAG CA1 chweight
    merge m:1 HH1 HH2 using `hh', keep(match master) gen(m_hh)
    gen str12 province = "`p'"
    gen str30 survey = "`s'"
    gen mics_round = `r'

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
replace district_name = proper(trim(district_name))
egen district_id = group(province district_name)
egen hh_id = group(survey HH1 HH2)
egen cluster_id = group(survey HH1)

gen birth_year  = 1900 + floor((CDOB - 1) / 12)
gen birth_month = CDOB - 12 * (birth_year - 1900)
gen age_months = CDOI - CDOB
gen female = (HL4 == 2) if inlist(HL4, 1, 2)

* Anthropometry: keep WHO z-scores that pass the MICS plausibility flag (flag = 0)
gen haz = HAZ2 if HAZFLAG == 0 & abs(HAZ2) < 6
gen waz = WAZ2 if WAZFLAG == 0 & abs(WAZ2) < 6
gen whz = WHZ2 if WHZFLAG == 0 & abs(WHZ2) < 5
gen stunted = (haz < -2) if !missing(haz)
gen wasted  = (whz < -2) if !missing(whz)
gen underweight = (waz < -2) if !missing(waz)
* Balochistan 2010: about 31% of measured children fail the WHO plausibility flags
* (4-8% in the other rounds), so its anthropometry is excluded from the analysis sample.
gen anthro_ok = !(survey == "Balochistan_2010_MICS4")

gen diarrhoea = (CA1 == 1) if inlist(CA1, 1, 2)

label var haz "Height-for-age z-score (WHO 2006), flagged values removed"
label var stunted "Stunted (HAZ < -2)"
label var elec_any "Household has electricity (any source, at interview)"
label var grid "Household on the grid (MICS6 only)"

compress
save "$OUT/children_mics.dta", replace

tab survey, missing
tab m_hh
tabstat haz stunted wasted diarrhoea elec_any grid, by(survey) stat(mean n) format(%6.3f)
tab birth_year
egen tag_d = tag(district_id)
count if tag_d
di "Districts: " r(N)
