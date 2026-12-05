"""STEP 2: turn area into land shares; the lowest/highest ever seen become floors/ceilings."""
import numpy as np
from _demo import *
S = load(); title(2, "Land shares, floors and ceilings")
area = S["area"]; share = area / area.sum(1, keepdims=True)
print("2010 S1 shares (%):", dict(zip(CROPS, (share[0]*100).round(1))))
print("Floors  (lowest ever)  %:", dict(zip(CROPS, (share.min(0)*100).round(1))))
print("Ceilings(highest ever) %:", dict(zip(CROPS, (share.max(0)*100).round(1))))
print(f"Floors sum {share.min(0).sum()*100:.1f}%, ceilings {share.max(0).sum()*100:.1f}% -> only ~12 points of land can move")
save(share=share)
