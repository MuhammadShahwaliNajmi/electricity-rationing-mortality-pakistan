# Replication package: Electricity rationing and early-life mortality in Pakistan

Muhammad Shahwali Najmi and Muhammad Hasaan Haroon, Department of Economics, Lahore University of Management Sciences (LUMS).

This repository contains the code, derived district- and national-level data, aggregate results and pre-analysis plans for the paper "Electricity rationing and early-life mortality: Evidence from a decade of load-shedding in Pakistan".

## What is and is not included

Included:
- `code/`: every script, numbered in pipeline order (Stata 18 `.do` files and Python 3.9 `.py` files), and `render.py`, which builds every number in the manuscript from the result registries.
- `data_derived/`: national shortfall series (NTDC), energy-gap series, district pre-crisis electrification, appliance ownership and electrification paths (PSLM aggregates), district night-time lights, distribution-company assignment, and district heat exposure (NASA POWER).
- `crosswalk/`: survey district spellings to 126 harmonized districts, and harmonized districts to OCHA admin3 units.
- `results/`: every estimate reported in the paper (`numbers*.csv`), event-study coefficients and aggregate descriptive tables.
- `figures/`: all figures.
- `preregistration/`: the two pre-analysis plans with their SHA-256 hashes and UTC timestamps, recorded before estimation.

Not included: respondent-level survey microdata. MICS (UNICEF) and Pakistan DHS (The DHS Program) microdata may not be redistributed; PSLM microdata are public from the Pakistan Bureau of Statistics. Users must obtain them from the providers:
- MICS6 Punjab 2017-18, Sindh 2018-19, Khyber Pakhtunkhwa 2019, Balochistan 2019-20, and MICS4/MICS5 rounds: https://mics.unicef.org (registration required).
- Pakistan DHS 2006-07, 2012-13, 2017-18 births recodes (PKBR53, PKBR61, PKBR71) and GPS files (PKGE51, PKGE71): https://dhsprogram.com (registration and project approval required).
- PSLM district rounds 2004-05 to 2019-20: https://www.pbs.gov.pk
- NTDC Power System Statistics (45th and 49th editions): https://ntdc.gov.pk
- Harmonized night-time lights (Li et al. 2020, figshare), NASA POWER daily T2M_MAX and T2MWET, OCHA Pakistan admin boundaries (Humanitarian Data Exchange).

## Running the code

Set the `ROOT` path at the top of each script to the local `Data_v2` folder, place the raw files under `raw/` as described in each script header, and run the scripts in numerical order. Stata packages: reghdfe, ftools, require, boottest, honestdid, coefplot. Python packages: pandas, pyreadstat (1.2.7), geopandas, rasterio, numpy. Scripts 30 and 41 parse Stata logs written by scripts 20, 21 and 24.

## Licence

Code: MIT licence. Derived data and results: CC BY 4.0. Source data remain subject to their providers' terms.
