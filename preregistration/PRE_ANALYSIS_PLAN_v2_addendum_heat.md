# Pre-analysis plan v2, addendum B: heat x rationing

Written 8 December 2026, before temperature data were downloaded or merged with any outcome. Hash and timestamp in `PAP_v2_addendum.sha256`.

## Hypothesis
Rationing removes cooling (fans, coolers) when it is most needed. Neonatal mortality in grid-connected households should rise more with the national shortfall when the first month of life is hot.

## Data
Daily maximum 2 m air temperature (T2M_MAX) from NASA POWER (MERRA-2 based, 0.5 degree) at each harmonized district's population-weighted point (the centroid of the district polygon is used; stated as a limitation), 1996-2019.
HotDays_b = number of days with T2M_MAX >= 40 C in the 30 days starting at the birth date (birth day unknown for some births: use the 15th of the birth month).

## Primary specification
y_b = c1 Grid x SF + c2 Grid x HotDays + c3 Grid x SF x HotDays + c4 SF x HotDays + c5 HotDays
      + mother FE + district x birth-year FE + district x birth-month FE + X + u
Primary coefficient: c3 (neonatal deaths per 1,000 per extra hot day per pp of shortfall), hypothesis c3 > 0.
Primary outcome: neonatal death. Monthly NTDC shortfall averaged over the first month of life (births from 2000).
Inference: clustered by district; Holm across the two designs' primary coefficients (DISCO b2 and heat c3).

## Pre-specified checks
1. Threshold 38 C instead of 40 C.
2. Placebo: the same model for births in households without electricity (c3 should be about zero).
3. Excluding Karachi.
