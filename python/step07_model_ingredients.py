"""STEP 7: averages, risk (covariance) and correlations - the numbers the optimizer needs."""
import numpy as np
from _demo import *
S = load(); title(7, "Model ingredients")
rev, share = S["rev"], S["share"]
mean_rev = rev.mean(0)
cov = np.cov(rev.T, ddof=1)/np.outer(mean_rev, mean_rev)       # unit-free (squared coefficient of variation)
print("Correlations of revenue/ha:\n", np.corrcoef(rev.T).round(2))
print("Individual risk (diagonal):", np.diag(cov).round(4))
print("Floors:", share.min(0).round(3), " Ceilings:", share.max(0).round(3))
save(mean_rev=mean_rev, cov=cov)
