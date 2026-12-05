"""STEP 5: deflate to constant 2018 pesos, then average the months of each semester."""
import numpy as np
from _demo import *
S = load(); title(5, "Real prices per semester")
cpi, rp = S["cpi"], S["raw_prices"]
price = np.full((32, 3), np.nan); used = np.zeros((32, 3), int)
for j, c in enumerate(CROPS):
    for k in range(32):
        y = 2010 + k//2; ms = range(0, 6) if k % 2 == 0 else range(6, 12)      # S1 Jan-Jun, S2 Jul-Dec
        v = [rp[c][(y, m)]*100/cpi[(y, m+1)] for m in ms if (y, m) in rp[c]]   # price x 100 / CPI
        used[k, j] = len(v)
        if v: price[k, j] = np.mean(v)
print("Months of price data per semester - corn (thin):", used[:, 1].tolist())
print("Mean real price (2018 PHP/kg):", dict(zip(CROPS, np.nanmean(price, 0).round(2))))
save(price=price)
