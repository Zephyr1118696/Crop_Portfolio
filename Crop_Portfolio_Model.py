"""
RISK-ADAPTIVE CROP PORTFOLIO MODEL - Camarines Sur (palay, corn, abaca)      FINAL VERSION
=====================================================================================
What this file does (in the order the data flows):
  1. load_data()        raw PSA files -> semester table: yield, CPI-deflated price, revenue per hectare, land shares
  2. estimate()         table -> model ingredients: mean revenue, risk (covariance), land-share floors/ceilings
  3. optimize_shares()  ingredients + risk dial (lambda) -> best land shares (SLSQP optimizer)
  4. backtest()         replays 2015-2025 using only past data, compares model vs what farmers actually planted
  5. gui()              the farmer-facing window (Tkinter): land + risk preference in, hectares per crop out

HOW TO RUN (from this folder)
  python 3_final_app_gui.py                         open the farmer app (uses built-in parameters, no files needed)
  python 3_final_app_gui.py gui --data 1_raw_data   same app, recomputed live from the raw files
  python 3_final_app_gui.py allocate --land 10 --lam 0.5      text answer, no window
  python 3_final_app_gui.py frontier --data 1_raw_data        table for lambda = 0 ... 1
  python 3_final_app_gui.py backtest --data 1_raw_data        all 11 backtest variants + CSV in backtest_out/
  python 3_final_app_gui.py export   --data 1_raw_data        save model_params.json
Needs: numpy, scipy, matplotlib, openpyxl, and Tkinter (comes with the python.org installer) for the window.

DATA FOLDER must contain files ending in (names are matched by suffix):
  Summarized_data.xlsx (sheet 'Full data')   2M4AFN011.csv   2M4AFN07.csv      <- PSA production, area, prices
CPI: cpi_camarines_sur_2018base.csv (next to this file) is used automatically to deflate prices.

KEY MODELLING CHOICES (all documented in the paper)
  * Prices are deflated to constant 2018 pesos (PSA CPI, Camarines Sur, 2018 = 100).
  * Revenue per hectare = yield x real price x 1000. Corn price = yellow corn, mean of the months that exist
    in each semester (no guessing of missing months).
  * Risk = w' C w, where C = covariance of semestral revenue/ha divided by the product of mean revenues
    (a unit-free squared coefficient of variation, so cheap abaca is not ignored).
  * Land shares are bounded by the lowest and highest share ever observed for each crop (2010-2025).
  * Climate Risk Index is built from data (typhoon, flood, drought frequency) but turned out equal for all crops,
    so it cannot change the allocation; its weight W_C is therefore 0.
  * Realized risk of an allocation in a semester = ((actual revenue - expected revenue) / expected revenue)^2.
HONEST RESULT: the backtest found no significant improvement over farmers' actual choices.
"""
import argparse, csv, glob, os, sys
import numpy as np
from scipy.optimize import minimize
from scipy import stats

CROPS = ["Palay", "Corn", "Abaca"]
# Climate Risk Index, rebuilt from data (see cri_derivation.py):
#   CRI = sum_h  weight_h * frequency_h
#   frequency_h (semesters 2010-2025, n=32): typhoon 21/32 (IBTrACS), flood 15/32 and drought 8/32 (NASA POWER rainfall)
#   weight_h = share of national production loss 2010-2019 (CRAO): typhoon 84.56, moisture stress 14.58, flood 1.70 (normalised)
# Crop-specific vulnerability could not be estimated: no hazard effect on detrended yield was significant (p > 0.07).
# The CRI is therefore the same for all three crops, so it cannot change the allocation. W_C = 0 removes the constant
# from the scaling; supply crop-specific CRI values and a W_C > 0 if better vulnerability data become available.
CLIMATE_RISK = np.array([0.594338, 0.594338, 0.594338])
W_C = 0.0
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
PRICE_SERIES = {"Palay": "Palay [Paddy] Other Variety, dry (conv. to 14% mc)",
                "Corn": "Corngrain [Maize] Yellow, matured",
                "Abaca": "Abaca"}
MIN_TRAIN = 10   # backtest: first training window = 10 semesters (2010 S1-2014 S2), then expand one semester at a time; semesters in first training window (paper: 2010 S1 - 2014 S2)


# ----------------------------------------------------------------------------- data
def _find(data_dir, suffix):
    """Find a file in data_dir by the END of its name, so PSA's random prefixes do not matter."""
    hits = glob.glob(os.path.join(data_dir, f"*{suffix}"))
    if not hits:
        sys.exit(f"Missing file ending in {suffix} in {data_dir}")
    return hits[0]


def _read_prices(path, name_col):
    """Read a PSA OpenSTAT price CSV (';' separated). Returns {commodity: {(year, month_index): PHP/kg}}.
    Cells with '..' (no price reported) are skipped, never filled in."""
    rows = list(csv.reader(open(path, encoding="utf-8-sig"), delimiter=";"))
    hdr = rows[2]
    idx = [(i, int(h[:4]), MONTHS.index(h[5:])) for i, h in enumerate(hdr)
           if i >= 2 and not h.endswith("Annual")]
    out = {}
    for r in rows[3:]:
        if len(r) < 5:
            continue
        s = {}
        for i, y, m in idx:
            try:
                s[(y, m)] = float(r[i])
            except ValueError:
                pass
        out[r[name_col]] = s
    return out


def load_data(data_dir, cpi_file=None):
    """STEP 1. Raw files -> clean semester table (32 rows = 2010 S1 ... 2025 S2; S1 = Jan-Jun, S2 = Jul-Dec)."""
    import openpyxl
    ws = openpyxl.load_workbook(_find(data_dir, "Summarized_data.xlsx"), data_only=True)["Full data"]
    rows = [r for r in ws.iter_rows(min_row=2, max_row=33, values_only=True)]
    # columns 6-8 = area harvested (ha), 9-11 = yield (MT/ha) for palay, corn, abaca
    area = np.array([[r[6], r[7], r[8]] for r in rows], float)
    yld = np.array([[r[9], r[10], r[11]] for r in rows], float)

    p1 = _read_prices(_find(data_dir, "2M4AFN011.csv"), 1)
    p2 = _read_prices(_find(data_dir, "2M4AFN07.csv"), 0)
    allp = {**p1, **p2}
    cpi = None
    if cpi_file:
        cpi = {(int(r["year"]), int(r["month"]) - 1): float(r["cpi"]) for r in csv.DictReader(open(cpi_file))}
        base = 100.0                         # constant 2018 pesos (CPI 2018=100)
    # average the monthly (deflated) prices inside each semester; months without a price are left out
    price = np.full((32, 3), np.nan)
    months_used = np.zeros((32, 3), int)
    for j, c in enumerate(CROPS):
        s = allp[PRICE_SERIES[c]]
        for k in range(32):
            y = 2010 + k // 2
            ms = range(0, 6) if k % 2 == 0 else range(6, 12)
            v = []
            for m in ms:
                if (y, m) in s:
                    x = s[(y, m)]
                    if cpi:
                        x = x * base / cpi[(y, m)]
                    v.append(x)
            months_used[k, j] = len(v)
            if v:
                price[k, j] = np.mean(v)
    rev = yld * price * 1000.0                      # PHP per hectare per semester
    share = area / area.sum(1, keepdims=True)       # actual historical land shares
    return dict(area=area, yld=yld, price=price, rev=rev, share=share, months_used=months_used)


# ----------------------------------------------------------------------------- model
def estimate(rev, share):
    """STEP 2. Model ingredients from a window of semesters: mean revenue, risk matrix, floors and ceilings."""
    mean_rev = rev.mean(0)
    cov = np.cov(rev.T, ddof=1) / np.outer(mean_rev, mean_rev)       # CV^2 basis
    cov_money = np.cov(rev.T, ddof=1) / mean_rev.max() ** 2          # peso-weighted basis (variance of portfolio revenue)
    return dict(mean_rev=mean_rev, cov=cov, cov_money=cov_money, lo=share.min(0), hi=share.max(0))


def widen_bounds(par, widen):
    """Loosen the historical floor/ceiling by `widen` (e.g. 0.10 = 10 percentage points each way).
    widen=0 keeps the historical min/max shares (original design)."""
    p = dict(par)
    p["lo"] = np.maximum(0.0, par["lo"] - widen)
    p["hi"] = np.minimum(1.0, par["hi"] + widen)
    return p


def optimize_shares(par, lam, climate_w=W_C, basis="cv2"):
    """STEP 3. Best land SHARES (sum to 1) for risk dial lam (0 = minimise risk, 1 = maximise revenue).
    Maximises Z = lam*(revenue/max revenue) - (1-lam)*(risk/max risk). Farm-size invariant."""
    mr, lo, hi = par["mean_rev"], par["lo"], par["hi"]
    C = par["cov"] if basis == "cv2" else par["cov_money"]
    if lo.sum() > 1 or hi.sum() < 1:                 # bounds infeasible -> relax proportionally
        lo, hi = np.minimum(lo, 1 / 3), np.maximum(hi, 1 / 3)
    max_rev = mr.max()
    max_risk = np.max(np.diag(C)) + climate_w * CLIMATE_RISK.max()

    def f(w):
        revenue = w @ mr
        risk = w @ C @ w + climate_w * (w @ CLIMATE_RISK)
        return -(lam * revenue / max_rev - (1 - lam) * risk / max_risk)

    best = None   # try several starting points and keep the best, so we do not get stuck in a poor solution
    starts = [np.full(3, 1 / 3), np.array([.8, .15, .05]), np.array([.05, .05, .9]),
              np.array([.1, .1, .8]), (lo + hi) / 2]
    for x0 in starts:
        x0 = np.clip(x0, lo, hi)
        res = minimize(f, x0, method="SLSQP", bounds=list(zip(lo, hi)),
                       constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}])
        if res.success and (best is None or res.fun < best.fun):
            best = res
    w = best.x
    return w, float(w @ mr), float(w @ C @ w + climate_w * (w @ CLIMATE_RISK))


def realized_risk(w, rev_t, mean_rev):
    """How far real revenue landed from what was expected, squared and relative (smaller = steadier)."""
    exp = w @ mean_rev
    return float(((w @ rev_t - exp) / exp) ** 2)


# ----------------------------------------------------------------------------- backtest
def backtest(D, lam=0.0, bounds="train", benchmark="actual", widen=0.0, basis="cv2"):
    """STEP 4. Walk-forward backtest: at each semester t, learn only from semesters before t, choose land shares,
    then score them (and the farmers' real shares) on what actually happened in t.
    bounds='train' -> floors/ceilings from training window only (no leakage);
    bounds='full' -> from the whole record (paper's original design)."""
    rows = []
    full_lo, full_hi = D["share"].min(0), D["share"].max(0)
    for t in range(MIN_TRAIN, 32):
        par = estimate(D["rev"][:t], D["share"][:t])
        if bounds == "full":
            par["lo"], par["hi"] = full_lo, full_hi
        par = widen_bounds(par, widen)
        w_opt, _, _ = optimize_shares(par, lam, basis=basis)
        w_act = D["share"][t]
        w_ref = w_act if benchmark == "actual" else D["share"][:t].mean(0)
        rows.append(dict(t=t, sem=f"{2010 + t // 2} S{t % 2 + 1}",
                         w_opt=w_opt, w_ref=w_ref,
                         risk_opt=realized_risk(w_opt, D["rev"][t], par["mean_rev"]),
                         risk_ref=realized_risk(w_ref, D["rev"][t], par["mean_rev"])))
    return rows


def paired_stats(rows):
    """Is the optimized-vs-actual difference real? Paired t-test, Wilcoxon (primary), Cohen's d, 95% CI, outlier check."""
    a = np.array([r["risk_ref"] for r in rows])      # reference (actual) risk
    o = np.array([r["risk_opt"] for r in rows])      # optimized risk
    d = a - o                                        # >0 -> optimized lower risk (better)
    n = len(d)
    t, p_t = stats.ttest_rel(a, o)
    try:
        W, p_w = stats.wilcoxon(a, o)
    except ValueError:
        W, p_w = np.nan, np.nan
    sd = d.std(ddof=1)
    se = sd / np.sqrt(n)
    ci = (d.mean() - stats.t.ppf(.975, n - 1) * se, d.mean() + stats.t.ppf(.975, n - 1) * se)
    k = int(np.argmax(np.abs(d)))
    keep = np.arange(n) != k
    try:
        p_w2 = stats.wilcoxon(a[keep], o[keep])[1]
    except ValueError:
        p_w2 = np.nan
    return dict(n=n, mean_opt=o.mean(), mean_ref=a.mean(), median_opt=np.median(o), median_ref=np.median(a),
                opt_wins=int((o < a).sum()), ref_wins=int((a < o).sum()), ties=int((o == a).sum()),
                mean_diff=d.mean(), t=t, p_t=p_t, W=W, p_w=p_w, d=d.mean() / sd if sd > 0 else np.nan,
                ci=ci, shapiro_p=stats.shapiro(d)[1], outlier_sem=rows[k]["sem"],
                outlier_opt=o[k], outlier_ref=a[k], p_w_no_outlier=p_w2,
                mean_dist_to_actual=float(np.mean([np.abs(r["w_opt"] - r["w_ref"]).sum() / 2 for r in rows])))


def print_stats(label, s):
    print(f"\n=== {label} ===")
    print(f"n={s['n']}  mean risk optimized={s['mean_opt']:.4f}  reference={s['mean_ref']:.4f}  "
          f"(medians {s['median_opt']:.4f} / {s['median_ref']:.4f})")
    print(f"optimized lower in {s['opt_wins']}/{s['n']}, reference lower in {s['ref_wins']}/{s['n']}")
    print(f"mean diff (ref-opt)={s['mean_diff']:.4f} 95%CI[{s['ci'][0]:.4f},{s['ci'][1]:.4f}]  d={s['d']:.2f}")
    print(f"paired t={s['t']:.2f} p={s['p_t']:.3f}; Wilcoxon W={s['W']:.1f} p={s['p_w']:.3f}; Shapiro p={s['shapiro_p']:.4f}")
    print(f"largest diff {s['outlier_sem']} (opt {s['outlier_opt']:.3f} vs ref {s['outlier_ref']:.3f}); "
          f"Wilcoxon p without it={s['p_w_no_outlier']:.3f}")
    print(f"mean weight moved from actual to optimized (share of land)={s['mean_dist_to_actual']:.3f}")


def run_backtests(D, outdir):
    os.makedirs(outdir, exist_ok=True)
    results = {}
    for name, kw in [("A lam=0, train-only bounds vs actual (leak-free)", dict(lam=0, bounds="train")),
                     ("B lam=0, FULL-sample bounds vs actual (paper design)", dict(lam=0, bounds="full")),
                     ("C lam=0.5, train-only bounds vs actual", dict(lam=0.5, bounds="train")),
                     ("D lam=0, train-only bounds vs naive mean-share benchmark", dict(lam=0, bounds="train", benchmark="mean")),
                     ("E lam=0, bounds widened +/-10 pts vs actual", dict(lam=0, bounds="train", widen=0.10)),
                     ("F lam=0, bounds widened +/-20 pts vs actual", dict(lam=0, bounds="train", widen=0.20)),
                     ("G lam=0.5, bounds widened +/-10 pts vs actual", dict(lam=0.5, bounds="train", widen=0.10)),
                     ("H lam=0.5, bounds widened +/-20 pts vs actual", dict(lam=0.5, bounds="train", widen=0.20)),
                     ("I lam=0, historical bounds, peso-weighted covariance", dict(lam=0, bounds="train", basis="money")),
                     ("J lam=0, widened +/-10, peso-weighted covariance", dict(lam=0, bounds="train", widen=0.10, basis="money")),
                     ("K lam=0, widened +/-20, peso-weighted covariance", dict(lam=0, bounds="train", widen=0.20, basis="money"))]:
        rows = backtest(D, **kw)
        s = paired_stats(rows)
        results[name] = (rows, s)
        print_stats(name, s)
    rows, _ = results["A lam=0, train-only bounds vs actual (leak-free)"]
    with open(os.path.join(outdir, "backtest_A_periods.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["semester", "opt_palay", "opt_corn", "opt_abaca", "act_palay", "act_corn", "act_abaca",
                    "risk_optimized", "risk_actual"])
        for r in rows:
            w.writerow([r["sem"], *np.round(r["w_opt"], 4), *np.round(r["w_ref"], 4),
                        round(r["risk_opt"], 5), round(r["risk_ref"], 5)])
    return results


# ----------------------------------------------------------------------------- front-end
def frontier(D, total_land=10.0, widen=0.0):
    par = widen_bounds(estimate(D["rev"], D["share"]), widen)
    print(f"{'lambda':>6} {'palay%':>7} {'corn%':>7} {'abaca%':>7} {'rev/ha':>9} {'risk':>7}")
    for lam in np.round(np.linspace(0, 1, 21), 2):
        w, r, k = optimize_shares(par, lam)
        print(f"{lam:6.2f} {w[0]*100:7.2f} {w[1]*100:7.2f} {w[2]*100:7.2f} {r:9.0f} {k:7.4f}")
    print("bounds lo", par["lo"].round(4), "hi", par["hi"].round(4))
    print("covariance (CV^2 basis)\n", par["cov"].round(5))


# ----------------------------------------------------------------------------- farmer-facing app
PARAMS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_params.json")
RISK_PRESETS = {"Risk-Averse": 0.10, "Balanced": 0.50, "Risk-Seeking": 0.90}
LIMITS = {"Historical range": 0.0, "Wider (+/-10 points)": 0.10, "Widest (+/-20 points)": 0.20}


def export_params(D, path=PARAMS_FILE):
    """Save the parameters estimated from the data so the app runs offline, with no data files."""
    import json
    par = estimate(D["rev"], D["share"])
    json.dump({k: np.asarray(v).tolist() for k, v in par.items()}, open(path, "w"), indent=1)
    print("saved", path)


EMBEDDED_PARAMS = {"mean_rev": [59693.2768461015, 53182.3694609165, 3089.1873477684], "cov": [[0.0260917737, 0.0127038795, 0.0106327512], [0.0127038795, 0.0268102511, 0.0136654558], [0.0106327512, 0.0136654558, 0.1529065244]], "cov_money": [[0.0260917737, 0.011318233, 0.0005502556], [0.011318233, 0.0212806754, 0.0006300648], [0.0005502556, 0.0006300648, 0.0004095092]], "lo": [0.6923336811, 0.135090594, 0.0518697692], "hi": [0.8016499181, 0.2409698415, 0.0689068174]}   # built from PSA 2010-2025 data, CPI-deflated, so the app runs with no extra files


def load_params(data_dir=None, cpi=None, params_file=PARAMS_FILE):
    """Prefer live data (so the app updates when new PSA data are dropped in); fall back to the saved file."""
    import json
    if data_dir:
        D = load_data(data_dir, cpi)
        return estimate(D["rev"], D["share"]), "data files in " + data_dir
    if os.path.exists(params_file):
        raw = json.load(open(params_file))
        return {k: np.array(v) for k, v in raw.items()}, "saved parameters (model_params.json)"
    return {k: np.array(v) for k, v in EMBEDDED_PARAMS.items()}, "built-in parameters (PSA 2010-2025, CPI-deflated)"


def recommend(par, total_land, lam):
    """Hectares per crop, expected revenue (PHP) and risk score for a farm of total_land hectares."""
    w, rev_ha, risk = optimize_shares(par, lam)
    return w * total_land, rev_ha * total_land, risk


def gui(data_dir=None, cpi=None):
    """STEP 5. Farmer window. Left: inputs. Right: hectares per crop, expected revenue, risk score, pie chart."""
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox
    except ImportError:
        sys.exit('Tkinter is not installed. Install Python with Tk support (python.org installer) or use: allocate --land 10 --lam 0.5')
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

    par, source = load_params(data_dir, cpi)

    class App(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("Crop Portfolio Optimization Model - Camarines Sur")
            self.geometry("920x680")
            self.configure(bg="#f4f6f5")
            tk.Label(self, text="Risk-Adaptive Crop Portfolio Optimization Model",
                     font=("Segoe UI", 16, "bold"), bg="#f4f6f5", fg="#1f3d2b").pack(pady=(14, 0))
            tk.Label(self, text="Palay \u2022 Corn \u2022 Abaca  \u2014  Camarines Sur, 2010\u20132025 historical data",
                     font=("Segoe UI", 10), bg="#f4f6f5", fg="#4b5d54").pack(pady=(0, 10))
            main = tk.Frame(self, bg="#f4f6f5"); main.pack(fill="both", expand=True, padx=16, pady=8)

            left = tk.LabelFrame(main, text="Inputs", font=("Segoe UI", 10, "bold"), bg="#ffffff", padx=14, pady=14)
            left.pack(side="left", fill="y", padx=(0, 12))
            tk.Label(left, text="Total Available Land (hectares):", bg="#ffffff", font=("Segoe UI", 9)).grid(row=0, column=0, sticky="w", pady=6)
            self.land_var = tk.StringVar(value="10")
            tk.Entry(left, textvariable=self.land_var, width=12).grid(row=0, column=1, pady=6)
            tk.Label(left, text="Risk Preference:", bg="#ffffff", font=("Segoe UI", 9)).grid(row=1, column=0, sticky="w", pady=6)
            self.risk_var = tk.StringVar(value="Balanced")
            cb = ttk.Combobox(left, textvariable=self.risk_var, state="readonly",
                              values=list(RISK_PRESETS) + ["Custom"], width=14)
            cb.grid(row=1, column=1, pady=6); cb.bind("<<ComboboxSelected>>", self._toggle_custom)
            tk.Label(left, text="Custom \u03bb (0-1):", bg="#ffffff", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w", pady=6)
            self.lambda_var = tk.StringVar(value="0.50")
            self.lambda_entry = tk.Entry(left, textvariable=self.lambda_var, width=12, state="disabled")
            self.lambda_entry.grid(row=2, column=1, pady=6)
            tk.Label(left, text="Land-share limits:", bg="#ffffff", font=("Segoe UI", 9)).grid(row=3, column=0, sticky="w", pady=6)
            self.limit_var = tk.StringVar(value="Historical range")
            ttk.Combobox(left, textvariable=self.limit_var, state="readonly", values=list(LIMITS), width=20).grid(row=3, column=1, pady=6)
            tk.Button(left, text="Compute Recommendation", command=self.run_model, bg="#2e7d4f", fg="white",
                      font=("Segoe UI", 10, "bold"), relief="flat", padx=10, pady=8
                      ).grid(row=4, column=0, columnspan=2, pady=(16, 4), sticky="ew")
            tk.Label(left, bg="#ffffff", fg="#8a8a8a", font=("Segoe UI", 8), justify="left",
                     text="Recommendations are based on\nhistorical patterns and are not\nguaranteed outcomes.\n\n"
                          "Each crop has a historically-derived\nminimum (floor) and maximum (ceiling)\n"
                          "land share; allocations never fall\noutside these bounds.\n\n"
                          "In testing against 2015-2025, this\nmodel did not perform significantly\n"
                          "better than farmers' actual choices.\nUse it to compare options, not\nto replace local knowledge.\n\n"
                          "Data: " + source).grid(row=5, column=0, columnspan=2, pady=(16, 0), sticky="w")

            right = tk.Frame(main, bg="#f4f6f5"); right.pack(side="left", fill="both", expand=True)
            out = tk.LabelFrame(right, text="Recommended Allocation", font=("Segoe UI", 10, "bold"),
                                bg="#ffffff", padx=14, pady=14)
            out.pack(fill="x")
            cols = ("Crop", "Hectares", "% of Land")
            self.tree = ttk.Treeview(out, columns=cols, show="headings", height=4)
            for c in cols:
                self.tree.heading(c, text=c); self.tree.column(c, anchor="center", width=140)
            self.tree.pack(fill="x", pady=(0, 10))
            self.revenue_label = tk.Label(out, text="Expected Revenue: \u2014", font=("Segoe UI", 10, "bold"), bg="#ffffff", fg="#1f3d2b")
            self.revenue_label.pack(anchor="w")
            self.risk_label = tk.Label(out, text="Risk Score: \u2014", font=("Segoe UI", 10, "bold"), bg="#ffffff", fg="#8a3b1f")
            self.risk_label.pack(anchor="w")
            chart = tk.LabelFrame(right, text="Allocation Chart", font=("Segoe UI", 10, "bold"), bg="#ffffff", padx=8, pady=8)
            chart.pack(fill="both", expand=True, pady=(12, 0))
            self.figure = Figure(figsize=(5, 3.4), dpi=100); self.ax = self.figure.add_subplot(111)
            self.canvas = FigureCanvasTkAgg(self.figure, master=chart)
            self.canvas.get_tk_widget().pack(fill="both", expand=True)
            self.ax.text(0.5, 0.5, "Enter inputs and click\n'Compute Recommendation'", ha="center", va="center",
                         fontsize=10, color="#999999"); self.ax.axis("off"); self.canvas.draw()

        def _toggle_custom(self, event=None):
            self.lambda_entry.config(state="normal" if self.risk_var.get() == "Custom" else "disabled")

        def run_model(self):
            try:
                total = float(self.land_var.get())
                if total <= 0: raise ValueError
            except ValueError:
                messagebox.showerror("Invalid Input", "Please enter a valid positive land area."); return
            choice = self.risk_var.get()
            if choice == "Custom":
                try:
                    lam = float(self.lambda_var.get())
                    if not 0 <= lam <= 1: raise ValueError
                except ValueError:
                    messagebox.showerror("Invalid Input", "Custom \u03bb must be a number between 0 and 1."); return
            else:
                lam = RISK_PRESETS[choice]
            widen = LIMITS[self.limit_var.get()]
            ha, revenue, risk = recommend(widen_bounds(par, widen), total, lam)
            for row in self.tree.get_children(): self.tree.delete(row)
            for c, a in zip(CROPS, ha):
                self.tree.insert("", "end", values=(c, f"{a:.2f}", f"{a / total * 100:.1f}%"))
            self.revenue_label.config(text=f"Expected Revenue: \u20b1{revenue:,.0f}")
            self.risk_label.config(text=f"Risk Score: {risk:.4f}")
            self.ax.clear()
            colors = ["#2e7d4f", "#d9a441", "#8a3b1f"]
            nz = [(c, a, col) for c, a, col in zip(CROPS, ha, colors) if a > 1e-6]
            self.ax.pie([x[1] for x in nz], labels=[x[0] for x in nz], autopct="%1.1f%%",
                        colors=[x[2] for x in nz], textprops={"fontsize": 9})
            self.ax.set_title(f"{choice} (\u03bb={lam:.2f}) \u2014 {total:.1f} ha \u2014 {self.limit_var.get()}", fontsize=10)
            self.canvas.draw()

    App().mainloop()   # open the window and wait for the user


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="gui", choices=["backtest", "allocate", "frontier", "export", "gui"])
    ap.add_argument("--data"); ap.add_argument("--cpi")
    ap.add_argument("--land", type=float, default=10); ap.add_argument("--lam", type=float, default=0.5)
    ap.add_argument("--out", default="backtest_out")
    ap.add_argument("--widen", type=float, default=0.0, help="widen land-share limits by this fraction, e.g. 0.10")
    a = ap.parse_args()
    _cpi = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cpi_camarines_sur_2018base.csv")
    if a.data and not a.cpi and os.path.exists(_cpi):
        a.cpi = _cpi          # deflate prices automatically when the CPI file sits next to this script
    if a.cmd == "gui":
        gui(a.data, a.cpi)          # no --data: uses saved model_params.json (no data files needed)
    else:
        if a.cmd == "allocate" and not a.data:
            par = widen_bounds(load_params()[0], a.widen); w, r, k = optimize_shares(par, a.lam)
            for c, s in zip(CROPS, w):
                print(f"{c:6s} {s*a.land:8.2f} ha ({s*100:5.1f}%)")
            sys.exit(f"expected revenue PHP {r*a.land:,.0f}; risk {k:.4f}")
        if not a.data:
            sys.exit("--data DATA_DIR is required for this command")
        D = load_data(a.data, a.cpi)
        if a.cmd == "export":
            export_params(D)
        elif a.cmd == "backtest":
            run_backtests(D, a.out)
        elif a.cmd == "frontier":
            frontier(D, widen=a.widen)
        else:
            par = widen_bounds(estimate(D["rev"], D["share"]), a.widen); w, r, k = optimize_shares(par, a.lam)
            for c, s in zip(CROPS, w):
                print(f"{c:6s} {s*a.land:8.2f} ha ({s*100:5.1f}%)")
            print(f"expected revenue PHP {r*a.land:,.0f}; risk {k:.4f}")
