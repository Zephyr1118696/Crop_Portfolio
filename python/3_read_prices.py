"""STEP 3: read monthly PSA farmgate prices. Missing cells stay missing (never guessed)."""
import csv
from _demo import *
title(3, "Read monthly price files")
def read_prices(path, name_col):
    rws = list(csv.reader(open(path, encoding="utf-8-sig"), delimiter=";")); hdr = rws[2]
    idx = [(i, int(h[:4]), MONTHS.index(h[5:])) for i, h in enumerate(hdr)
           if i >= 2 and not h.endswith("Annual") and 2010 <= int(h[:4]) <= 2025]
    out = {}
    for r in rws[3:]:
        if len(r) < 5: continue
        s = {}
        for i, y, m in idx:
            try: s[(y, m)] = float(r[i])
            except ValueError: pass                      # '..' = no price reported -> skipped
        out[r[name_col]] = s
    return out
prices = {**read_prices(raw("2M4AFN011.csv"), 1), **read_prices(raw("2M4AFN07.csv"), 0)}
raw_prices = {c: prices[PRICE_SERIES[c]] for c in CROPS}
for c in CROPS: print(f"{c:6s}: {len(raw_prices[c])} of 192 months have a price")
print("Palay Jan 2010 =", raw_prices["Palay"][(2010, 0)], "PHP/kg (nominal)")
save(raw_prices=raw_prices)
