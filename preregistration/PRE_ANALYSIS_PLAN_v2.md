# Pre-analysis plan v2: rationing intensity by distribution company

Written 8 December 2026, before any outcome regression that uses the distribution-company (DISCO) variation.
Its SHA-256 and timestamp are recorded in `PAP_v2.sha256`. Any deviation will be reported as a deviation.

## Motivation
The v1 design used a single national shortfall series, so identification came from one 2006-2008 step. Pakistan rationed supply unevenly: distribution companies and feeders with high losses received more load-shedding hours. Interacting the national shortfall with a company's loss level adds cross-sectional variation in hours actually lost.

## Treatment
- HighLoss_c = 1 if the household's distribution company had distribution losses of 20% or more in 2016-17 (NTDC Power System Statistics, 45th edition, Table 3.10): PESCO, HESCO, SEPCO, QESCO. 0 for LESCO, GEPCO, FESCO, IESCO, MEPCO, TESCO.
- Loss_c (secondary): the 2016-17 loss rate in percentage points, standardized.
- The earliest company loss data in hand are for 2016-17; the ranking is stable across every year available (2016-17 to 2024-25). This will be stated as a limitation.
- Karachi (K-Electric) is excluded from the analysis, because its supply is not governed by NTDC rationing.
- Shortfall_b: as in v1 (NTDC fiscal-year share, averaged over the outcome window).

## Validation step (run before outcomes)
District night-time lights, 1997-2019: lit share on Shortfall_t x HighLoss_c with district and province x year fixed effects. Prediction: negative. If the coefficient is not negative at p < 0.10, the DISCO design is reported as lacking a first stage and is not used to claim effects.

## Primary specification (one per outcome)
y_bmdt = b1 Grid x Shortfall + b2 Grid x Shortfall x HighLoss + mother FE + district x birth-year FE + X + u
(Grid x HighLoss is absorbed by mother FE; Shortfall x HighLoss by district x birth-year FE.)
- Hypothesis: b2 > 0 (rationing raises mortality more where more hours were shed). Two-sided test reported.
- Primary outcome: neonatal death per 1,000 births. Secondary: infant death per 1,000.
- Sample: births 1997-2018, complete exposure window, known electricity status, Karachi excluded.
- Controls X: as in v1 (sex, multiple birth, birth order, mother's age at birth, birth month).

## Inference
- Standard errors clustered by district.
- Because HighLoss varies across only 10 companies, also a wild cluster bootstrap clustered by distribution company with Webb six-point weights, 9,999 replications.
- Holm correction across the two outcomes for b2.

## Pre-specified checks (all reported whatever the results)
1. Event study: Grid x period x HighLoss (periods as in v1, base 2003-05); joint pre-trend test.
2. Grid x HighLoss x province-specific linear birth-year trends (HighLoss is close to "not Punjab").
3. Continuous Loss_c in place of HighLoss.
4. Placebo: off-grid vs no electricity, same triple interaction.
5. Balance: child sex and multiple birth on the triple interaction.
6. Excluding KP tribal districts (TESCO) and Lasbela (partly served by K-Electric).

## What counts as a finding
b2 for neonatal mortality, with Holm-adjusted p < 0.05 and a DISCO-level wild bootstrap p < 0.10, plus a validated first stage and no significant pre-trend. Anything else is reported as suggestive or null.
