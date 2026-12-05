"""STEP 11: is the difference real or luck?"""
from scipy import stats
from _demo import *
S = load(); title(11, "Significance tests")
o, a = S["risk_opt"], S["risk_act"]
print(f"Wilcoxon signed-rank p = {stats.wilcoxon(a, o)[1]:.3f}   (primary test)")
print(f"Paired t-test        p = {stats.ttest_rel(a, o)[1]:.3f}")
print("p > .05 -> the gap could be chance: NO significant improvement over farmers. This is the honest finding.")
