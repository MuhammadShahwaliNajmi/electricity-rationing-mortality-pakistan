* 28_pslm_revised.do
* PSLM mechanism analysis after review (R1 M10, R2 m12, R3 M9): (a) solar coded consistently
* (elec_alt counts 2019-20 solar lighting as electricity, matching earlier rounds); (b) grid x province
* linear trends; (c) dropping 2019-20. Reported as exploratory. Writes output/numbers_pslm.csv.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_pslm_tmp.dta", replace
foreach f in children women {
    import delimited "$ROOT/analysis/pslm_`f'.csv", clear varnames(1)
    encode prov_dist, gen(dist)
    encode province, gen(prov)
    gen grid_sf = grid * sf3
    gen alt_sf = elec_alt * sf3
    gen t = fy - 2005
    local outs = cond("`f'" == "children", "bcg measles diarr", "prenatal facility skilled")
    foreach y of local outs {
        quietly reghdfe `y' alt_sf, absorb(dist#fy prov#elec_alt) vce(cluster dist)
        post `H' ("p_`y'_alt") ("`y': solar counted as electricity in 2019-20") ("`=string(_b[alt_sf], "%7.4f")' (`=string(_se[alt_sf], "%6.4f")')") ("28_pslm_revised.do")
        quietly reghdfe `y' grid_sf c.t#i.prov#c.grid, absorb(dist#fy prov#grid) vce(cluster dist)
        post `H' ("p_`y'_trend") ("`y': with grid x province trends") ("`=string(_b[grid_sf], "%7.4f")' (`=string(_se[grid_sf], "%6.4f")')") ("28_pslm_revised.do")
        quietly reghdfe `y' grid_sf if fy < 2020, absorb(dist#fy prov#grid) vce(cluster dist)
        post `H' ("p_`y'_no2020") ("`y': excluding 2019-20") ("`=string(_b[grid_sf], "%7.4f")' (`=string(_se[grid_sf], "%6.4f")')") ("28_pslm_revised.do")
        quietly summarize `y' if e(sample)
        post `H' ("p_`y'_mean") ("`y': mean") ("`=string(r(mean), "%5.3f")'") ("28_pslm_revised.do")
    }
}
postclose `H'
use "$ROOT/output/numbers_pslm_tmp.dta", clear
export delimited "$ROOT/output/numbers_pslm.csv", replace
list key value, clean noobs
