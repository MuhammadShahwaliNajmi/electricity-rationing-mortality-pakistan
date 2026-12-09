* 46_figures_clean.do
* Redraws the event-study figures from the saved estimates (13_eventstudy.do, 36_round2_more.do) without
* in-graph titles or notes, as journals ask for captions outside the image. No estimation is repeated.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
foreach y in nn1000 inf1000 {
    import delimited "$ROOT/output/eventstudy_binned_`y'.csv", clear
    gen k = _n
    label define per 1 "1997-99" 2 "2000-02" 3 "2003-05" 4 "2006-07" 5 "2008-10" 6 "2011-13" 7 "2014-16" 8 "2017-18", replace
    label values k per
    local ttl = cond("`y'" == "nn1000", "Neonatal deaths per 1,000 births", "Infant deaths per 1,000 births")
    twoway (rcap lo hi k, lcolor(gs8)) (scatter b k, mcolor(black) msymbol(O)), ///
        yline(0, lpattern(dash) lcolor(gs10)) xline(3.5, lpattern(dot) lcolor(gs10)) ///
        xlabel(1(1)8, valuelabel labsize(small)) xtitle("Birth cohort") ytitle("`ttl'") legend(off) ///
        graphregion(color(white)) plotregion(color(white)) ysize(3) xsize(6)
    graph export "$ROOT/output/figures/eventstudy_binned_`y'_clean.pdf", replace
    graph export "$ROOT/output/figures/eventstudy_binned_`y'_clean.png", replace width(2400)
}
import delimited "$ROOT/output/eventstudy_yearly_nn1000.csv", clear
gen lo = b - 1.96 * se
gen hi = b + 1.96 * se
twoway (rcap lo hi year, lcolor(gs8)) (scatter b year, mcolor(black) msymbol(O)), ///
    yline(0, lpattern(dash) lcolor(gs10)) xline(2004.5 2007.5, lpattern(shortdash) lcolor(gs12)) ///
    xlabel(1997(2)2017, labsize(small)) xtitle("Birth year") ytitle("Neonatal deaths per 1,000 births") ///
    legend(off) graphregion(color(white)) plotregion(color(white)) ysize(3) xsize(6)
graph export "$ROOT/output/figures/eventstudy_yearly_nn1000_clean.pdf", replace
graph export "$ROOT/output/figures/eventstudy_yearly_nn1000_clean.png", replace width(2400)
