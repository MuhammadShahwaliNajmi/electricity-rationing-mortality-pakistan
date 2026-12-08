* 32_round2_inference.do
* Second review round: (a) HonestDiD sensitivity of the event-study crisis average (Rambachan-Roth),
* all districts and districts >= 90% electrified; (b) linearity of the dose; (c) randomization
* inference that permutes grid status across mothers within district (sharp null of no effect).
version 18
set more off
global ROOT "/Users/najmi/Desktop/Topics In Energy/Data_v2"
tempname H
postfile `H' str40 key str120 what str40 value str60 source using "$ROOT/output/numbers_round2_tmp.dta", replace
use "$ROOT/analysis/births_analysis.dta", clear
preserve
import delimited "$ROOT/analysis/exposure_pslm_district.csv", clear varnames(1)
gen elec_pre = cond(!missing(elec04), elec04, elec06)
keep province dist_h elec_pre
tempfile ex
save `ex'
restore
merge m:1 province dist_h using `ex', keep(match master) nogen
gen hi = elec_pre >= .90 & !missing(elec_pre)
gen nn1000 = 1000 * neonatal
gen grid_sf_nn = grid * sf_nn_fy
local X "female multiple i.bord i.mage_bin i.birth_month"
local FE "absorb(mother_id disth_id#birth_year) vce(cluster disth_id)"
recode birth_year (1997/1999 = 1) (2000/2002 = 2) (2003/2005 = 3) (2006/2007 = 4) (2008/2010 = 5) ///
                  (2011/2013 = 6) (2014/2016 = 7) (2017/2018 = 8) (else = .), gen(period)
forvalues k = 1/8 {
    gen gp`k' = grid * (period == `k')
}

* (a) HonestDiD. Coefficient order: gp1 gp2 | gp4 gp5 gp6 gp7 gp8. Target: mean of 2008-10, 2011-13, 2014-16.
matrix L = (0 \ 1/3 \ 1/3 \ 1/3 \ 0)
foreach smp in all hi {
    local cond = cond("`smp'" == "hi", "& hi", "")
    reghdfe nn1000 gp1 gp2 gp4 gp5 gp6 gp7 gp8 `X' if sample_nn `cond', `FE'
    matrix b = e(b)
    matrix V = e(V)
    matrix b = b[1, 1..7]
    matrix V = V[1..7, 1..7]
    lincom (gp5 + gp6 + gp7) / 3
    post `H' ("hd_`smp'_est") ("Crisis-average event coefficient, `smp'") ("`=string(r(estimate), "%4.1f")'") ("32")
    post `H' ("hd_`smp'_lo") ("CI low, `smp'") ("`=string(r(lb), "%4.1f")'") ("32")
    post `H' ("hd_`smp'_hi") ("CI high, `smp'") ("`=string(r(ub), "%4.1f")'") ("32")
    honestdid, b(b) vcov(V) pre(1/2) post(3/7) l_vec(L) mvec(0 0.5 1 1.5 2) delta(rm)
    mata: st_matrix("CI", HonestEventStudy.CI)
    matrix list CI
    local nr = rowsof(CI)
    forvalues i = 1/`nr' {
        post `H' ("hd_`smp'_rm`i'_lb") ("RM Mbar row `i' lower, `smp'") ("`=string(CI[`i', 2], "%5.1f")'") ("32")
        post `H' ("hd_`smp'_rm`i'_ub") ("RM Mbar row `i' upper, `smp'") ("`=string(CI[`i', 3], "%5.1f")'") ("32")
        post `H' ("hd_`smp'_rm`i'_m") ("RM Mbar row `i' value, `smp'") ("`=string(CI[`i', 1], "%3.1f")'") ("32")
    }
    honestdid, b(b) vcov(V) pre(1/2) post(3/7) l_vec(L) mvec(0 1 2 3) delta(sd)
    mata: st_matrix("CI", HonestEventStudy.CI)
    matrix list CI
    local nr = rowsof(CI)
    forvalues i = 1/`nr' {
        post `H' ("hd_`smp'_sd`i'_lb") ("SD M row `i' lower, `smp'") ("`=string(CI[`i', 2], "%5.1f")'") ("32")
        post `H' ("hd_`smp'_sd`i'_ub") ("SD M row `i' upper, `smp'") ("`=string(CI[`i', 3], "%5.1f")'") ("32")
        post `H' ("hd_`smp'_sd`i'_m") ("SD M row `i' value, `smp'") ("`=string(CI[`i', 1], "%3.1f")'") ("32")
    }
}

* (b) Linearity: add a crisis step to the linear dose; under linearity the step is zero.
gen grid_crisis = grid * (birth_year >= 2008)
foreach smp in all hi {
    local cond = cond("`smp'" == "hi", "& hi", "")
    reghdfe nn1000 grid_sf_nn grid_crisis `X' if sample_nn `cond', `FE'
    post `H' ("lin_`smp'_step") ("Crisis step beyond linear dose, `smp'") ("`=string(_b[grid_crisis], "%5.2f")' (`=string(_se[grid_crisis], "%4.2f")')") ("32")
    post `H' ("lin_`smp'_p") ("p of step, `smp'") ("`=string(2*ttail(e(df_r), abs(_b[grid_crisis]/_se[grid_crisis])), "%5.3f")'") ("32")
}

* (c) Randomization inference: permute grid across mothers within district; FWL on fixed effects only.
set seed 20261209
local R 200
foreach smp in all hi {
    local cond = cond("`smp'" == "hi", "& hi", "")
    preserve
    keep if sample_nn `cond'
    quietly reghdfe nn1000 grid_sf_nn `X', absorb(mother_id disth_id#birth_year)
    local b0 = _b[grid_sf_nn]
    keep nn1000 grid sf_nn_fy female multiple bord mage_bin birth_month mother_id disth_id birth_year
    quietly reghdfe nn1000 `X', absorb(mother_id disth_id#birth_year) resid(ry)
    bysort mother_id: gen first = _n == 1
    gen double u = .
    gen gperm = .
    local exceed = 0
    forvalues r = 1/`R' {
        quietly {
            replace u = runiform() if first
            sort disth_id first u
            by disth_id first: gen double gsh = grid[_N - _n + 1] if first
            * gsh is a within-district reversal of a random order: a random permutation of mothers' grid status
            bysort mother_id (first): replace gperm = gsh[_N]
            drop gsh
            gen double d = gperm * sf_nn_fy
            reghdfe d `X', absorb(mother_id disth_id#birth_year) resid(rd)
            regress ry rd, noconstant
            if abs(_b[rd]) >= abs(`b0') local exceed = `exceed' + 1
            drop d rd
        }
    }
    local p = (`exceed' + 1) / (`R' + 1)
    di "RI `smp': b0 = `b0', p = `p'"
    restore
    post `H' ("ri_`smp'_p") ("RI p (grid permuted within district), `smp'") ("`=string(`p', "%5.3f")'") ("32")
    if "`smp'" == "all" post `H' ("ri_reps") ("RI replications") ("`R'") ("32")
}
postclose `H'
use "$ROOT/output/numbers_round2_tmp.dta", clear
replace key = "r2a_" + key
export delimited "$ROOT/output/numbers_round2a.csv", replace
list key value, clean noobs
