# Crop Portfolio Model — `Crop_Portfolio_Model.py`

Risk-adaptive crop allocation for **Camarines Sur, Philippines** across three crops:
**palay, corn, and abaca**. You give it your total land area and how much risk you are
willing to carry; it returns hectares per crop, expected revenue, and a risk score.

Everything runs from this one file. No server, no accounts, no internet needed.

---

## 1. Installation

Everything below was run from scratch in a clean environment before being written down.
The whole install takes about five minutes.

### 1.1 What you need

| | |
|---|---|
| Python | 3.9 or newer — verified on **3.15.0** |
| pip | Ships with Python; verify with `python -m pip --version` |
| Packages | `numpy`, `scipy`, `matplotlib`, `openpyxl` |
| Tkinter | Only for the windowed app — bundled on Windows and macOS, separate on Debian/Ubuntu |
| Disk | Roughly 150 MB for the packages |
| Internet | Needed once, to download Python and the packages. Not needed at runtime. |

### 1.2 Step 1 — Install Python

**Windows**

1. Download the installer from [python.org/downloads](https://www.python.org/downloads/).
2. Run it and **tick "Add python.exe to PATH"** on the first screen — this is the step most often missed.
3. Finish the install, then open a *new* terminal and check:

```bash
python --version      # expect Python 3.9 or newer
python -m pip --version
```

> If typing `python` opens the Microsoft Store, the PATH entry is missing or the Store's
> "App execution aliases" are shadowing it. Either tick the PATH box and reinstall, or use
> the `py` launcher instead of `python` in every command below (`py Crop_Portfolio_Model.py`).

**macOS**

```bash
brew install python          # or use the python.org installer
python3 --version
python3 -m pip --version
```

**Linux (Debian / Ubuntu)**

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv python3-tk
python3 --version
```

`python3-tk` is required for the GUI — Debian and Ubuntu ship Tkinter as a separate package,
so skipping it gives a working CLI but no window.

### 1.3 Step 2 — Get the code

```bash
git clone https://github.com/Zephyr1118696/Crop_Portfolio.git
cd Crop_Portfolio
```

Or use **Code → Download ZIP** on the GitHub page and unzip it.

You are in the right place when the current folder contains `Crop_Portfolio_Model.py`.
**Every command in this guide must be run from that folder.**

```bash
dir Crop_Portfolio_Model.py      # Windows
ls Crop_Portfolio_Model.py       # macOS / Linux
```

### 1.4 Step 3 — Create a virtual environment (recommended)

A virtual environment keeps these packages out of your system Python.

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
```

You should now see `(.venv)` at the start of your prompt. To leave it later, run `deactivate`.

Skip this step if you prefer — see §1.7 instead.

### 1.5 Step 4 — Install the packages

```bash
python -m pip install numpy scipy matplotlib openpyxl
```

> Use `python -m pip`, not bare `pip`. It guarantees the packages land in the interpreter
> you are actually running — the single most common cause of `ModuleNotFoundError` below.

**Using conda instead?**

```bash
conda create -n crop python=3.12
conda activate crop
conda install numpy scipy matplotlib openpyxl
```

### 1.6 Step 5 — Verify the installation

Run the import check first:

```bash
python -c "import numpy, scipy, matplotlib, openpyxl, tkinter; print('all imports OK')"
```

Expected:

```
all imports OK
```

Then a real smoke test that needs **no data files at all**:

```bash
python Crop_Portfolio_Model.py allocate --land 10 --lam 0.5
```

Expected — if you see this, the install is complete and correct:

```
Palay      7.95 ha ( 79.5%)
Corn       1.53 ha ( 15.3%)
Abaca      0.52 ha (  5.2%)
expected revenue PHP 557,633; risk 0.0217
```

Versions this was verified against, installed fresh into an empty environment:

| Package | Version |
|---|---|
| Python | 3.15.0 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| matplotlib | 3.11.2 |
| openpyxl | 3.1.5 |
| tkinter | 9.0 |

Finally, confirm the window opens:

```bash
python Crop_Portfolio_Model.py
```

### 1.7 Installing without a virtual environment

```bash
python -m pip install --user numpy scipy matplotlib openpyxl
```

`--user` writes into your home directory and avoids permission errors. On macOS and Linux,
do **not** use `sudo pip install` — it can break the system Python.

### 1.8 Installing with no internet connection

On a connected machine with the *same* OS and Python version, download the wheels:

```bash
pip download numpy scipy matplotlib openpyxl -d wheels
```

Copy the `wheels` folder to the target machine, then:

```bash
python -m pip install --no-index --find-links wheels numpy scipy matplotlib openpyxl
```

### 1.9 Installation troubleshooting

| Error | Cause and fix |
|---|---|
| `'python' is not recognized` | Python isn't on PATH. Re-run the installer and tick **Add python.exe to PATH**, or use `py` instead of `python`. |
| Typing `python` opens the Microsoft Store | Store alias is shadowing the real install. Turn off the aliases under *Settings → Apps → Advanced app settings → App execution aliases*, or just use `py`. |
| `No module named 'numpy'` (or any package) | Packages went to a different interpreter than the one you're running. Confirm with `python -c "import sys; print(sys.executable)"` — the path should point inside your `.venv`. Re-activate the venv and reinstall. |
| `pip` installs somewhere unexpected | Always use `python -m pip install …` rather than bare `pip`. |
| `ModuleNotFoundError: No module named 'tkinter'` | Tkinter is missing. On Debian/Ubuntu: `sudo apt install python3-tk`. On Windows/macOS, reinstall Python from python.org with the default options. |
| `Requires a different Python version` | A package needs a newer Python. Check with `python --version` and upgrade, or pin an older release: `python -m pip install "numpy<3"`. |
| `SSL: CERTIFICATE_VERIFY_FAILED` / network timeouts | Corporate proxy or firewall. Set `HTTPS_PROXY`, or retry with `python -m pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org …`. |
| `Permission denied` during install | Use a virtual environment (§1.4) or `--user` (§1.7). Avoid `sudo pip`. |

Once installation succeeds, runtime problems are covered in §10.

---

## 2. Quick start

**Option A — the farmer window (recommended first run)**

```bash
python Crop_Portfolio_Model.py
```

The `gui` command is the default, so you can leave the subcommand off. The window opens
using **built-in parameters** — no data files required.

**Option B — text only, no window**

```bash
python Crop_Portfolio_Model.py allocate --land 10 --lam 0.5
```

```
Palay      7.95 ha ( 79.5%)
Corn       1.53 ha ( 15.3%)
Abaca      0.52 ha (  5.2%)
expected revenue PHP 557,633; risk 0.0217
```

**Option C — recompute everything from the raw PSA files**

```bash
python Crop_Portfolio_Model.py gui --data 1_raw_data
```

---

## 3. Commands

| Command | What it does | Needs `--data`? |
|---|---|---|
| `gui` | Opens the Tkinter window (default command) | no |
| `allocate` | Prints hectares, revenue, risk for one farm size | no |
| `frontier` | Prints the full risk/return table for λ = 0 … 1 | **yes** |
| `backtest` | Runs all 11 walk-forward backtest variants | **yes** |
| `export` | Saves parameters to `model_params.json` | **yes** |

### Options

| Flag | Default | Applies to | Meaning |
|---|---|---|---|
| `--data DIR` | — | all | Folder of raw PSA files (see §4) |
| `--cpi FILE` | auto | all | CPI file for deflating prices |
| `--land HA` | `10` | `allocate` | Total farm size in hectares |
| `--lam L` | `0.5` | `allocate` | Risk dial, 0 = minimise risk, 1 = maximise revenue |
| `--widen F` | `0.0` | `allocate`, `frontier` | Relax land-share limits by F, e.g. `0.10` = ±10 points |
| `--out DIR` | `backtest_out` | `backtest` | Where the CSV is written |

### All five, as run and verified

```bash
# 1. Windowed app, built-in parameters (no files needed)
python Crop_Portfolio_Model.py gui

# 2. Same window, parameters recomputed live from raw data
python Crop_Portfolio_Model.py gui --data 1_raw_data

# 3. Text answer, no window
python Crop_Portfolio_Model.py allocate --land 10 --lam 0.5

# 4. Risk/return table for lambda 0.00 → 1.00
python Crop_Portfolio_Model.py frontier --data 1_raw_data

# 5. All 11 backtest variants + CSV
python Crop_Portfolio_Model.py backtest --data 1_raw_data

# 6. Save parameters for offline use
python Crop_Portfolio_Model.py export --data 1_raw_data
```

---

## 4. Input data

`--data` points at `1_raw_data/`. Files are matched **by the end of the filename**, so PSA's
random prefixes (`2M4ACP22.xlsx` vs `2M4ACPI1.xlsx`) do not matter.

| Required in the data folder | Used for |
|---|---|
| `Summarized_data.xlsx` — sheet `Full data` | Area harvested and yield, 32 semesters (2010 S1 … 2025 S2) |
| `2M4AFN011.csv` | Monthly prices, part 1 |
| `2M4AFN07.csv` | Monthly prices, part 2 |

`cpi_camarines_sur_2018base.csv` must sit **next to the script** — it is picked up
automatically whenever you pass `--data`, so you normally never use `--cpi` by hand.

Any file missing → the script stops with a clear message, e.g.
`Missing file ending in 2M4AFN011.csv in 1_raw_data`.

---

## 5. Using the window

**Left panel — inputs**

- **Total Available Land (hectares)** — your farm size. The recommendation scales with it;
  the underlying shares are farm-size invariant.
- **Risk Preference** — `Risk-Averse` (λ = 0.10), `Balanced` (λ = 0.50),
  `Risk-Seeking` (λ = 0.90), or `Custom` to type any λ between 0 and 1.
- **Land-share limits** — how far each crop's share may move outside its historical range:
  `Historical range` (strict), `Wider (±10 points)`, or `Widest (±20 points)`.

**Right panel — output**

- A table of hectares and % of land per crop.
- **Expected Revenue** — total pesos for the whole farm.
- **Risk Score** — lower is steadier; it is unitless.
- A pie chart of the allocation.

Invalid input (negative land area, λ outside 0–1) raises a dialog instead of crashing.

> Each crop is bounded by the lowest and highest land share ever observed for it (2010–2025),
> so an allocation will never suggest something the province has never actually done.

---

## 6. Expected results

Use these to confirm your install is working. All were produced by running the commands
above against `1_raw_data/`.

**`allocate --land 10 --lam 0.5`** (Balanced, historical limits)

```
Palay      7.95 ha ( 79.5%)      Corn  1.53 ha ( 15.3%)      Abaca  0.52 ha ( 5.2%)
expected revenue PHP 557,633; risk 0.0217
```

**`frontier --data 1_raw_data`** — first rows

```
lambda  palay%   corn%  abaca%    rev/ha    risk
  0.00   69.23   24.10    6.67     54349  0.0204
  0.05   70.72   24.10    5.19     55188  0.0205
  0.10   70.72   24.10    5.19     55188  0.0205
```

**`backtest --data 1_raw_data`** — variant A (leak-free), 22 semesters

```
=== A lam=0, train-only bounds vs actual (leak-free) ===
n=22  mean risk optimized=0.0228  reference=0.0235
optimized lower in 13/22, reference lower in 9/22
paired t=1.36 p=0.189; Wilcoxon W=96.0 p=0.337
```

Mean real prices (2018 pesos): **16.03** palay / **14.26** corn / **58.16** abaca PHP/kg.

Timing on a normal desktop: `allocate` < 1 s, `export` ~4 s, `backtest` ~8 s.

---

## 7. How the model works

1. **Load** — raw PSA files become a 32-row semester table: yield, CPI-deflated price,
   revenue per hectare, and actual land shares.
2. **Estimate** — mean revenue per crop, a covariance matrix, and each crop's historical
   floor and ceiling land share.
3. **Optimize** — SLSQP maximises
   `Z = λ·(revenue / max revenue) − (1−λ)·(risk / max risk)`
   subject to the shares summing to 1 and staying inside the bounds. Five starting points
   are tried and the best result kept.
4. **Backtest** — walk-forward replay of 2015–2025: at each semester the model learns only
   from semesters *before* it, chooses shares, then scores them against what farmers
   actually planted.

**Modelling choices worth knowing**

- Prices are deflated to constant 2018 pesos (PSA CPI, Camarines Sur, 2018 = 100).
- `revenue/ha = yield × real price × 1000`. Corn uses yellow corn, averaged over whichever
  months exist in a semester — missing months are skipped, never filled in.
- Risk is `w' C w` where `C` is the covariance of semestral revenue per ha divided by the
  product of mean revenues — a unit-free squared coefficient of variation, so cheap abaca is
  not ignored.
- The Climate Risk Index is computed from typhoon/flood/drought data but came out identical
  for all three crops, so it cannot change the allocation; its weight `W_C` is therefore 0.

---

## 8. Honest result

**The backtest found no significant improvement over what farmers actually planted.**
Wilcoxon p = 0.337, paired t p = 0.189.

This is stated in the app itself. Treat the output as a way to compare options side by side,
not as a replacement for local knowledge. Recommendations are based on historical patterns
and are not guaranteed outcomes.

---

## 9. Files in this folder

| Path | Purpose |
|---|---|
| `Crop_Portfolio_Model.py` | **This tool** — data, model, backtest, and GUI in one file |
| `1_raw_data/` | Raw PSA downloads (production, area, prices, typhoons, CPI) |
| `cpi_camarines_sur_2018base.csv` | CPI used to deflate prices (192 monthly rows, 2010–2025) |
| `2_clean_data_for_reference.xlsx` | The cleaned table, for checking the numbers in Excel |
| `python/` | Step-by-step scripts (`1_read_production.py` … `step11_significance.py`, `run_all.py`) that rebuild the pipeline one stage at a time |
| `model_params.json` | Created by `export`; lets the app run with no data files |

---

## 10. Runtime troubleshooting

Problems installing Python or the packages are covered in §1.9.

| Symptom | Fix |
|---|---|
| `Tkinter is not installed` | Install Python from python.org (includes Tk), or use `allocate` instead |
| `Missing file ending in …csv` | Check the folder passed to `--data`; filenames are matched by suffix |
| `--data DATA_DIR is required for this command` | `frontier`, `backtest`, and `export` always need `--data`; only `gui` and `allocate` can run without it |
| Prices look too high | The CPI file is missing, so no deflation happened — keep `cpi_camarines_sur_2018base.csv` next to the script |
| Window opens then immediately closes | Run from a terminal to read the traceback |
| `allocate` exits with code 1 despite printing a result | Known quirk: it reports the summary via `sys.exit(str)`, which sets a non-zero status. The output above it is correct. |

To reset the app to freshly estimated parameters:

```bash
python Crop_Portfolio_Model.py export --data 1_raw_data   # rewrites model_params.json
```
