"""STEP 4: build one CPI series by linking the 2012=100 and 2018=100 files."""
import numpy as np, openpyxl
from _demo import *
title(4, "Splice the CPI files (base 2018 = 100)")
def read_cpi(path):
    ws = openpyxl.load_workbook(path, data_only=True).active
    years = [c.value for c in ws[3]]; months = [c.value for c in ws[4]]
    row = [r for r in ws.iter_rows(min_row=5, max_row=8) if r[0].value and "Camarines Sur" in str(r[0].value)][0]
    out, y = {}, None
    for c, (yy, m) in enumerate(zip(years, months)):
        if yy is not None: y = int(yy)
        if m in MON3 and isinstance(row[c].value, (int, float)): out[(y, MON3.index(m)+1)] = float(row[c].value)
    return out
old = {**read_cpi(raw("2M4ACPI4.xlsx")), **read_cpi(raw("2M4ACPI1.xlsx"))}   # base 2012 = 100
new = read_cpi(raw("2M4ACP22.xlsx"))                                         # base 2018 = 100
overlap = [k for k in new if k in old and k[0] <= 2021]
factor = np.mean([new[k]/old[k] for k in overlap])
print(f"Overlapping months: {len(overlap)}; conversion factor 2012->2018 base = {factor:.4f}")
cpi = {}
for y in range(2010, 2026):
    for m in range(1, 13):
        if (y, m) in new: cpi[(y, m)] = new[(y, m)]
        elif (y, m) in old: cpi[(y, m)] = old[(y, m)]*factor
        else: cpi[(y, m)] = (cpi[(y, 11)] + new[(y+1, 1)])/2          # missing December: average Nov and next Jan
print("CPI Jan 2010 =", round(cpi[(2010, 1)], 1), "  Dec 2025 =", round(cpi[(2025, 12)], 1))
save(cpi=cpi)
