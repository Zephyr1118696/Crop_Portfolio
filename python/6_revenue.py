"""STEP 6: revenue per hectare = yield x price x 1000."""
import numpy as np
from _demo import *
S = load(); title(6, "Revenue per hectare")
rev = S["yld"]*S["price"]*1000
print("Mean revenue per hectare (PHP):", dict(zip(CROPS, rev.mean(0).round(0))))
print("2010 S1 revenue/ha:", rev[0].round(0))
save(rev=rev)
