"""STEP 9: the optimizer - best land shares for a chosen risk dial lambda."""
import numpy as np
from scipy.optimize import minimize
from _demo import *
S = load(); title(9, "Optimizer")
mean_rev, cov, share = S["mean_rev"], S["cov"], S["share"]
def optimize(mean_rev, cov, lo, hi, lam):
    mx_r, mx_k = mean_rev.max(), np.max(np.diag(cov))
    f = lambda w: -(lam*(w@mean_rev)/mx_r - (1-lam)*(w@cov@w)/mx_k)           # maximise Z
    best = None
    for x0 in [np.full(3, 1/3), [.8, .15, .05], [.05, .05, .9], [.1, .1, .8], (lo+hi)/2]:
        r = minimize(f, np.clip(x0, lo, hi), method="SLSQP", bounds=list(zip(lo, hi)),
                     constraints=[{"type": "eq", "fun": lambda w: w.sum()-1}])
        if r.success and (best is None or r.fun < best.fun): best = r
    return best.x
lo, hi = share.min(0), share.max(0)
print("10-hectare farm:")
for lam in (0.0, 0.10, 0.50, 0.90):
    w = optimize(mean_rev, cov, lo, hi, lam)
    print(f"  lambda={lam:4.2f}: palay {w[0]*10:.2f}  corn {w[1]*10:.2f}  abaca {w[2]*10:.2f} ha   revenue PHP {w@mean_rev*10:,.0f}")
print("Palay stops at 8.02 ha = its ceiling (80.2%): the answer is set by the bounds, not by optimization.")
