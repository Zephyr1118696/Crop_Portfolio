"""STEP 8: Climate Risk Index from typhoon tracks and rainfall."""
import numpy as np, openpyxl
from _demo import *
title(8, "Climate Risk Index")
n = 32; seen = [set() for _ in range(n)]
for sid, season, name, t, lat, lon, w in openpyxl.load_workbook(raw("Typhoons.xlsx"), data_only=True).active.iter_rows(min_row=2, values_only=True):
    if hasattr(t, "year") and 2010 <= t.year <= 2025: seen[(t.year-2010)*2 + (0 if t.month <= 6 else 1)].add(sid)
typhoon = np.array([len(s) > 0 for s in seen], float)
rain = np.zeros((16, 12))
for r in openpyxl.load_workbook(raw("Summary.xlsx"), data_only=True)["Sheet1"].iter_rows(min_row=2, max_row=17, values_only=True):
    rain[int(r[1])-2010] = r[2:14]
sem_rain = np.stack([rain[:, :6].sum(1), rain[:, 6:].sum(1)], 1).reshape(-1)
wettest = np.stack([rain[:, :6].max(1), rain[:, 6:].max(1)], 1).reshape(-1)
flood = (wettest >= np.percentile(rain.ravel(), 90)).astype(float)       # any month in the top 10% of rainfall
drought = np.zeros(n)
for h in (0, 1):
    idx = np.arange(h, n, 2); drought[idx] = sem_rain[idx] <= np.percentile(sem_rain[idx], 20)
freq = dict(typhoon=typhoon.mean(), flood=flood.mean(), drought=drought.mean())
w = dict(typhoon=84.56, flood=1.70, drought=14.58); tot = sum(w.values())     # national loss shares (CRAO)
CRI = sum(freq[k]*w[k]/tot for k in freq)
print({k: f"{int(round(v*32))} of 32 semesters" for k, v in freq.items()})
print(f"Climate Risk Index = {CRI:.3f}, identical for every crop -> cannot change the allocation (so W_C = 0)")
save(CRI=CRI)
