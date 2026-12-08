"""38_energy_series.py
Second review round (R5 M1b, m12).
1. Energy-based exposure: domestic electricity consumption per consumer (kWh), NTDC Power System Statistics
   2024, Table 3.12. Energy gap_t = 100 x (1 - kWh_t / mean kWh 1999-00 to 2005-06). A measure of delivered
   household energy relative to the pre-crisis level; it also moves with demand.
2. Real domestic tariff: PSS 2024 Table 3.9 (DISCO domestic average price, Rs/kWh), deflated by the Pakistan
   CPI (2010 = 100; 2005 = 55.78, 2014 = 141.7; World Bank WDI via Wolfram|Alpha).
Outputs: analysis/energy_gap_annual.csv, output/numbers_series.csv
"""
import csv, re
ROOT = "/Users/najmi/Desktop/Topics In Energy/Data_v2"
txt = open(f"{ROOT}/raw/ntdc/Power_System_Statistics_49th_Edition_Final.txt").read()


def table(title, nextmark):
    blk = txt[txt.index(title):]
    blk = blk[:blk.index(nextmark)]
    out = {}
    for line in blk.splitlines():
        m = re.match(r"\s*(\d{4})-\d{2}\s+([\d,\.]+)", line)
        if m:
            out[int(m.group(1))] = float(m.group(2).replace(",", ""))
    return out


kwh = table("Table 3.12 Electricity Consumption per Consumer (kWh)", "Table 3.13")
price = table("Table 3.9 Sector-wise Prices of Electricity", "Table 3.10")
vil = {}
blk = txt[txt.index("Table 3.13 Province wise Number of Villages Electrified"):]
blk = blk[:blk.index("Table 3.14")]
for line in blk.splitlines():
    m = re.match(r"\s*(\d{4})-\d{2}\s+.*\s([\d,]+)\s*$", line)
    if m:
        vil[int(m.group(1))] = int(m.group(2).replace(",", ""))
ref = sum(kwh[y] for y in range(1999, 2006)) / 7
with open(f"{ROOT}/analysis/energy_gap_annual.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["fy_start", "kwh_dom", "energy_gap"])
    for y in range(1996, 2020):
        w.writerow([y, kwh[y], 100 * (1 - kwh[y] / ref)])
nums = [("en_ref", "Pre-crisis mean domestic kWh per consumer 1999-00 to 2005-06", f"{ref:,.0f}"),
        ("en_2006", "Domestic kWh per consumer 2006-07", f"{kwh[2006]:,.0f}"),
        ("en_2012", "Domestic kWh per consumer 2012-13", f"{kwh[2012]:,.0f}"),
        ("en_2017", "Domestic kWh per consumer 2017-18", f"{kwh[2017]:,.0f}"),
        ("en_gap2012", "Energy gap 2012-13 (%)", f"{100*(1-kwh[2012]/ref):.1f}"),
        ("en_gap2017", "Energy gap 2017-18 (%)", f"{100*(1-kwh[2017]/ref):.1f}"),
        ("vil_2004", "Villages electrified, cumulative, 2004-05", f"{vil[2004]:,}"),
        ("vil_2017", "Villages electrified, cumulative, 2017-18", f"{vil[2017]:,}"),
        ("tar_2004", "Domestic tariff 2004-05 (Rs/kWh)", f"{price[2004]:.2f}"),
        ("tar_2013", "Domestic tariff 2013-14 (Rs/kWh)", f"{price[2013]:.2f}"),
        ("tar_real", "Real change in domestic tariff 2004-05 to 2013-14 (%)",
         f"{100*((price[2013]/price[2004])/(141.7/55.78)-1):.0f}")]
with open(f"{ROOT}/output/numbers_series.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["key", "what", "value", "source"])
    for k, a, v in nums:
        w.writerow([k, a, v, "38_energy_series.py"])
        print(k, v)
