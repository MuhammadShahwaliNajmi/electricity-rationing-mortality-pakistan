* 10_children.do
* Secondary outcomes from all nine MICS rounds (children under 5): height-for-age z (HAZ), stunting,
* weight-for-height z (WHZ, acute; a contrast with HAZ) and diarrhoea in the last 2 weeks.
* Exposure: mean national shortfall (pp of peak) over the first 1,000 days: from 9 months before
* birth to age 24 months, cut at the interview month.
* Spec: y_i = beta (Elec_h x SF1000_i) + district x survey x birth-year FE + Elec x survey FE
*            + age-in-months x survey FE + female + e ; SE clustered by harmonized district.
* Elec = household electricity at interview (any source; grid only is not recorded before MICS6).

version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"

* Monthly shortfall (fiscal-year series, pp)
import delimited "$ROOT/analysis/shortfall_annual.csv", clear
keep fy_start shortfall_share
expand 12
bysort fy_start: gen k = _n
gen month = mod(k + 5, 12) + 1
gen year = fy_start + (month <= 6)
gen cmc = (year - 1900) * 12 + month
gen sf = 100 * shortfall_share
keep cmc sf
mata: S = st_data(., ("cmc", "sf"))

use "$ROOT/analysis/children_mics.dta", clear
preserve
import delimited "$ROOT/crosswalk/mics_to_disth.csv", clear varnames(1) stringcols(_all)
tempfile xw
save `xw'
restore
merge m:1 province district_name using `xw', keep(match master) nogen
egen disth_id = group(province dist_h)
gen sf1000 = .
mata {
    B = st_data(., ("CDOB", "CDOI"))
    o = J(rows(B), 1, .)
    for (i = 1; i <= rows(B); i++) {
        if (missing(B[i, .]) == 0) {
            lo = B[i, 1] - 9
            hi = min((B[i, 1] + 24, B[i, 2]))
            w = select(S[., 2], (S[., 1] :>= lo) :& (S[., 1] :<= hi))
            if (rows(w) == hi - lo + 1) o[i] = mean(w)
        }
    }
    st_store(., "sf1000", o)
}
gen elec_sf = elec_any * sf1000
egen svy = group(survey)
gen anthro_sample = anthro_ok & !missing(sf1000, elec_any, age_months)

eststo clear
foreach y in haz stunted whz diarrhoea {
    local cond = cond("`y'" == "diarrhoea", "!missing(sf1000, elec_any, age_months)", "anthro_sample")
    eststo c_`y': reghdfe `y' elec_sf female if `cond', ///
        absorb(disth_id#svy#birth_year svy#elec_any svy#age_months) vce(cluster disth_id)
    quietly summarize `y' if e(sample)
    estadd scalar ymean = r(mean)
}
esttab c_*, keep(elec_sf) b(4) se(4) stats(ymean N N_clust) star(* 0.10 ** 0.05 *** 0.01)
esttab c_* using "$ROOT/output/tables/table_children.tex", replace booktabs keep(elec_sf) b(4) se(4) ///
    star(* 0.10 ** 0.05 *** 0.01) stats(ymean N N_clust, labels("Mean of outcome" "Children" "District clusters") fmt(3 0 0)) ///
    mtitles("HAZ" "Stunted" "WHZ" "Diarrhoea") coeflabels(elec_sf "Electricity x shortfall (pp), first 1,000 days")
tabstat sf1000 if anthro_sample, by(survey) stat(mean sd min max) format(%5.1f)
