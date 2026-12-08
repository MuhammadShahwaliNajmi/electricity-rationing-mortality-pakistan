* 18_audit.do
* Audit of the birth-level pipeline for errors that would bias estimates toward zero.
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
use "$ROOT/analysis/births_analysis.dta", clear

di "== A1. Death coding: units x neonatal flag among deaths"
tab BH9U neonatal if died == 1, missing
di "== A2. Deaths with unknown age (left missing in outcomes)"
count if died == 1 & missing(neonatal)
count if died == 1 & missing(infant) & months_before_interview >= 12
di "== A3. Neonatal deaths reported at exactly 0 days vs 1-27 days (day-0 heaping)"
count if died == 1 & BH9U == 1 & BH9N == 0
count if died == 1 & BH9U == 1 & inrange(BH9N, 1, 27)

di "== B1. Exposure windows: spot check against monthly-share recomputation"
list dob_cmc birth_year birth_month sf_nn_fy sf_inf_fy in 1/5 if sample_nn, clean
di "== B2. Within-year variation of the treatment (is identification only the 2006-08 step?)"
tabstat sf_nn_fy if sample_nn, by(birth_year) stat(mean sd min max) format(%5.1f)

di "== C1. Treatment variation used by mother FE: share of mothers with births both pre-2005 and post-2008"
bysort mother_id: egen pre = max(birth_year <= 2004 & sample_nn)
bysort mother_id: egen post = max(birth_year >= 2008 & sample_nn)
egen tm = tag(mother_id) if sample_nn
tab grid pre if tm & post, row
di "== C2. Grid status at interview vs birth year (misclassification risk): grid share by birth year"
tabstat grid if sample_nn, by(birth_year) format(%5.3f)

di "== D1. Mortality by birth year and grid (raw, to see where variation is)"
table birth_year grid if sample_nn, statistic(mean neonatal) nformat(%6.4f)

di "== E1. Survey-specific death reporting: neonatal rate by province x grid, recent births"
table province grid if sample_nn & birth_year >= 2008, statistic(mean neonatal) statistic(count neonatal) nformat(%6.4f)
