"""Shared helpers for the step files. Each step loads the previous step's saved results, does ONE job, prints it, saves."""
import os, sys, glob, pickle
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "1_raw_data")
STATE = os.path.join(HERE, "_work_state.pkl")
CROPS = ["Palay", "Corn", "Abaca"]
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]
MON3 = [m[:3] for m in MONTHS]
PRICE_SERIES = {"Palay": "Palay [Paddy] Other Variety, dry (conv. to 14% mc)",
                "Corn": "Corngrain [Maize] Yellow, matured", "Abaca": "Abaca"}

def raw(suffix):
    hits = glob.glob(os.path.join(RAW, f"*{suffix}"))
    if not hits: sys.exit(f"Missing raw file ending in {suffix}")
    return hits[0]

def title(n, text):
    print(f"\n{'='*74}\nSTEP {n}: {text}\n{'='*74}")

def load():
    if not os.path.exists(STATE): sys.exit("Run the earlier step files first (step01 ...).")
    return pickle.load(open(STATE, "rb"))

def save(**kw):
    s = pickle.load(open(STATE, "rb")) if os.path.exists(STATE) else {}
    s.update(kw); pickle.dump(s, open(STATE, "wb"))
