* 14_pslm_mechanisms.do
* Mechanism tests on seven PSLM district rounds (2004-05 to 2019-20), household repeated cross-sections.
*   y_ihdr = beta (Grid_h x SF3_r) + district x round FE + Grid x province FE + e
* SF3_r: mean NTDC shortfall (pp of peak) over the three fiscal years ending with the survey year.
* Children under 5: BCG, measles (from 2006-07), diarrhoea. Women with a birth in the last 3 years:
* prenatal care, facility delivery, doctor or nurse attendance.
* Event-style version: Grid x round dummies, base 2004-05. SE clustered by district (PSLM name).

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"

foreach f in children women {
    import delimited "$ROOT/analysis/pslm_`f'.csv", clear varnames(1)
    encode prov_dist, gen(dist)
    encode province, gen(prov)
    gen grid_sf = grid * sf3
    forvalues r = 2005(2)2015 {
        gen gr`r' = grid * (fy == `r')
    }
    gen gr2020 = grid * (fy == 2020)
    local outs = cond("`f'" == "children", "bcg measles diarr", "prenatal facility skilled")
    foreach y of local outs {
        quietly reghdfe `y' grid_sf, absorb(dist#fy prov#grid) vce(cluster dist)
        local b = _b[grid_sf]
        local s = _se[grid_sf]
        local n = e(N)
        quietly summarize `y' if e(sample)
        di "MECH | `y' | b = " %8.5f `b' " | se = " %8.5f `s' " | p = " %5.3f 2*normal(-abs(`b'/`s')) " | mean = " %5.3f r(mean) " | N = " `n'
        * Round-by-round (base 2004-05; measles and diarrhoea start 2006-07, base 2006-07)
        local base = cond(inlist("`y'", "measles", "diarr"), 2007, 2005)
        local gl ""
        foreach r in 2005 2007 2009 2011 2013 2015 2020 {
            if `r' != `base' local gl "`gl' gr`r'"
        }
        quietly reghdfe `y' `gl', absorb(dist#fy prov#grid) vce(cluster dist)
        local line ""
        foreach v of local gl {
            local line = "`line' `v'=" + string(_b[`v'], "%6.3f") + "(" + string(_se[`v'], "%5.3f") + ")"
        }
        di "ROUNDS | `y' | base `base' |`line'"
    }
}
