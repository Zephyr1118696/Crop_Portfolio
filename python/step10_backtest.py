"""STEP 10: replay history using only the past at each step; compare with farmers' real choices."""
import numpy as np
from scipy.optimize import minimize
from _demo import *
S = load(); title(10, "Walk-forward backtest")
rev, share = S["rev"], S["share"]
def optimize(mean_rev, cov, lo, hi, lam=0.0):
    mx_r, mx_k = mean_rev.max(), np.max(np.diag(cov))
    f = lambda w: -(lam*(w@mean_rev)/mx_r - (1-lam)*(w@cov@w)/mx_k); best = None
    for x0 in [np.full(3, 1/3), [.8, .15, .05], [.05, .05, .9], [.1, .1, .8], (lo+hi)/2]:
        r = minimize(f, np.clip(x0, lo, hi), method="SLSQP", bounds=list(zip(lo, hi)), constraints=[{"type": "eq", "fun": lambda w: w.sum()-1}])
        if r.success and (best is None or r.fun < best.fun): best = r
    return best.x
opt, act = [], []
for t in range(10, 32):                                          # first 10 semesters = training window
    m = rev[:t].mean(0); c = np.cov(rev[:t].T, ddof=1)/np.outer(m, m)
    w_opt = optimize(m, c, share[:t].min(0), share[:t].max(0))   # model's choice, past data only
    for w, store in ((w_opt, opt), (share[t], act)):             # share[t] = what farmers really planted
        e = w@m; store.append(((w@rev[t]-e)/e)**2)               # realized risk
opt, act = np.array(opt), np.array(act)
print(f"Average realized risk  model {opt.mean():.4f}   farmers {act.mean():.4f}   (smaller = better)")
print(f"Model lower in {(opt < act).sum()} of 22 semesters")
save(risk_opt=opt, risk_act=act)
