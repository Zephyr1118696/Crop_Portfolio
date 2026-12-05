"""open the production workbook; pull area, production, yield for 32 semesters."""
import numpy as np, openpyxl
from _demo import *
title(1, "Read production, area and yield")
if os.path.exists(STATE): os.remove(STATE)          # fresh start for a new demo run
ws = openpyxl.load_workbook(raw("Summarized_data.xlsx"), data_only=True)["Full data"]
rows = list(ws.iter_rows(min_row=2, max_row=33, values_only=True))      # 32 semesters, 2010 S1 - 2025 S2
production = np.array([[r[3], r[4], r[5]] for r in rows], float)       # metric tons
area = np.array([[r[6], r[7], r[8]] for r in rows], float)             # hectares
yld = production / area                                                # MT per hectare
print("Semesters read:", len(rows))
print("2010 S1  production", production[0], " area", area[0], " yield", yld[0].round(4))
print("Mean yield (MT/ha):", dict(zip(CROPS, yld.mean(0).round(4))))
save(production=production, area=area, yld=yld)
