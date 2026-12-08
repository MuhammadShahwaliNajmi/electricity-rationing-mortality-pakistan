* 16_numbers_extra.do
* Adds the secondary-analysis numbers to the registry: district night lights (09), children's
* anthropometry and diarrhoea (10) and PSLM service-use mechanisms (14). Writes output/numbers_extra.csv.

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_extra_tmp.dta", replace
program drop _all
program define addn
    args h key what value source
    post `h' ("`key'") ("`what'") ("`value'") ("`source'")
end

* ---- Night lights (same construction as 09_district_lights.do) ----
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
import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre
tempfile ex
save `ex'
import delimited "$ROOT/analysis/nightlights_district_year.csv", clear varnames(1)
merge m:1 year using `sf', keep(match) nogen
merge m:1 province dist_h using `ex', keep(match master) nogen
keep if inrange(year, 1997, 2019)
egen d = group(province dist_h)
egen p = group(province)
gen ln_lights = ln(ntl_sum + 1)
gen ex_sf = elec_pre * sf
reghdfe ln_lights ex_sf, absorb(d p#year) vce(cluster d)
addn `H' nl_ln_b "Lights: ln(sum DN) on Elec_pre x shortfall" "`=string(_b[ex_sf], "%6.4f")'" "16_numbers_extra.do"
addn `H' nl_ln_se "Lights ln SE" "`=string(_se[ex_sf], "%6.4f")'" "16_numbers_extra.do"
addn `H' nl_N "Lights district-years" "`=string(e(N), "%6.0fc")'" "16_numbers_extra.do"
addn `H' nl_D "Lights districts" "`e(N_clust)'" "16_numbers_extra.do"
reghdfe lit_share ex_sf, absorb(d p#year) vce(cluster d)
addn `H' nl_lit_b "Lights: lit share on Elec_pre x shortfall" "`=string(_b[ex_sf], "%6.4f")'" "16_numbers_extra.do"
addn `H' nl_lit_se "Lights lit share SE" "`=string(_se[ex_sf], "%6.4f")'" "16_numbers_extra.do"
addn `H' nl_lit_p "Lights lit share p" "`=string(2*ttail(e(df_r), abs(_b[ex_sf]/_se[ex_sf])), "%5.3f")'" "16_numbers_extra.do"
* Pre-crisis trend in the district design: Elec_pre x linear year, 1997-2005
reghdfe ln_lights c.elec_pre#c.year if year <= 2005, absorb(d p#year) vce(cluster d)
addn `H' nl_pretrend_b "Lights pre-2006 trend: Elec_pre x year" "`=string(_b[c.elec_pre#c.year], "%6.4f")'" "16_numbers_extra.do"
addn `H' nl_pretrend_p "Lights pre-2006 trend p" "`=string(2*ttail(e(df_r), abs(_b[c.elec_pre#c.year]/_se[c.elec_pre#c.year])), "%5.3f")'" "16_numbers_extra.do"

* ---- Children: rerun 10_children.do models ----
quietly do "$ROOT/code/10_children.do"
foreach y in haz stunted whz diarrhoea {
    estimates restore c_`y'
    addn `H' ch_`y'_b "Children `y': Elec x SF1000 (per pp)" "`=string(_b[elec_sf], "%6.4f")'" "10_children.do"
    addn `H' ch_`y'_se "Children `y' SE" "`=string(_se[elec_sf], "%6.4f")'" "10_children.do"
    addn `H' ch_`y'_N "Children `y' N" "`=string(e(N), "%8.0fc")'" "10_children.do"
    addn `H' ch_`y'_mean "Children `y' mean" "`=string(e(ymean), "%6.3f")'" "10_children.do"
}
count
addn `H' ch_total "Children under 5, nine MICS rounds" "`=string(r(N), "%8.0fc")'" "children_mics.dta"
quietly summarize sf1000 if anthro_sample
addn `H' ch_sf_sd "SD of first-1,000-day shortfall exposure" "`=string(r(sd), "%4.1f")'" "10_children.do"

* ---- PSLM mechanisms (14_pslm_mechanisms.do, linear term and 2019-20 round coefficient) ----
foreach f in children women {
    import delimited "$ROOT/analysis/pslm_`f'.csv", clear varnames(1)
    encode prov_dist, gen(dist)
    encode province, gen(prov)
    gen grid_sf = grid * sf3
    gen gr2020 = grid * (fy == 2020)
    local outs = cond("`f'" == "children", "bcg measles diarr", "prenatal facility skilled")
    count
    addn `H' pslm_n_`f' "PSLM `f' records" "`=string(r(N), "%8.0fc")'" "pslm_`f'.csv"
    foreach y of local outs {
        quietly reghdfe `y' grid_sf, absorb(dist#fy prov#grid) vce(cluster dist)
        addn `H' m_`y'_b "PSLM `y': Grid x SF3 (per pp)" "`=string(_b[grid_sf], "%7.4f")'" "16_numbers_extra.do"
        addn `H' m_`y'_se "PSLM `y' SE" "`=string(_se[grid_sf], "%7.4f")'" "16_numbers_extra.do"
        addn `H' m_`y'_p "PSLM `y' p" "`=string(2*normal(-abs(_b[grid_sf]/_se[grid_sf])), "%5.3f")'" "16_numbers_extra.do"
    }
}
* 2019-20 grid gap for BCG and prenatal relative to 2004-05 (from the round-by-round specification)
foreach f in children women {
    import delimited "$ROOT/analysis/pslm_`f'.csv", clear varnames(1)
    encode prov_dist, gen(dist)
    encode province, gen(prov)
    foreach r in 2007 2009 2011 2013 2015 2020 {
        gen gr`r' = grid * (fy == `r')
    }
    local y = cond("`f'" == "children", "bcg", "prenatal")
    quietly reghdfe `y' gr2007 gr2009 gr2011 gr2013 gr2015 gr2020, absorb(dist#fy prov#grid) vce(cluster dist)
    addn `H' m_`y'_2020 "PSLM `y': grid gap 2019-20 vs 2004-05 (pp)" "`=string(100*_b[gr2020], "%5.1f")'" "16_numbers_extra.do"
    addn `H' m_`y'_2015 "PSLM `y': grid gap 2014-15 vs 2004-05 (pp)" "`=string(100*_b[gr2015], "%5.1f")'" "16_numbers_extra.do"
}

postclose `H'
use "$ROOT/output/numbers_extra_tmp.dta", clear
export delimited "$ROOT/output/numbers_extra.csv", replace
list key value, clean noobs
