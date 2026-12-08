* 40_pslm_hi.do
* Second review round (R5 M8): PSLM is a repeated cross-section, so as households connect the "grid" group
* becomes poorer. Re-estimate the PSLM associations in districts with >= 90% electrification in 2004-05,
* where the composition of connected households changes little.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_round2f_tmp.dta", replace
import delimited "$ROOT/analysis/pslm_dist_elecpre.csv", clear varnames(1)
tempfile ep
save `ep'
foreach f in children women {
    import delimited "$ROOT/analysis/pslm_`f'.csv", clear varnames(1)
    merge m:1 prov_dist using `ep', keep(match master) nogen
    encode prov_dist, gen(dist)
    encode province, gen(prov)
    gen grid_sf = grid * sf3
    gen t = fy - 2005
    local outs = cond("`f'" == "children", "bcg measles diarr", "prenatal facility skilled")
    foreach y of local outs {
        quietly reghdfe `y' grid_sf if elec_pre >= .9 & !missing(elec_pre), absorb(dist#fy prov#grid) vce(cluster dist)
        post `H' ("r2f_`y'_hi") ("`y': districts >= 90% electrified") ("`=string(_b[grid_sf], "%7.4f")' (`=string(_se[grid_sf], "%6.4f")')") ("40")
        post `H' ("r2f_`y'_hi_N") ("N") ("`=string(e(N), "%9.0fc")'") ("40")
        quietly reghdfe `y' grid_sf c.t#i.prov#c.grid if elec_pre >= .9 & !missing(elec_pre), absorb(dist#fy prov#grid) vce(cluster dist)
        post `H' ("r2f_`y'_hitr") ("`y': >= 90% districts with grid x province trends") ("`=string(_b[grid_sf], "%7.4f")' (`=string(_se[grid_sf], "%6.4f")')") ("40")
    }
}
postclose `H'
use "$ROOT/output/numbers_round2f_tmp.dta", clear
export delimited "$ROOT/output/numbers_round2f.csv", replace
list key value, clean noobs
