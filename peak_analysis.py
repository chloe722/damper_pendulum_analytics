from __future__ import annotations
import sys
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import find_peaks

# ---------------- CLI ----------------
DATA_FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data.csv")
if not DATA_FILE.exists():
    print(f"❌ Input file not found: {DATA_FILE.resolve()}")
    sys.exit(1)

stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
out_csv  = Path(f"peaks_only_{stamp}.csv")
out_xlsx = Path(f"peaks_only_{stamp}.xlsx")
out_png  = Path(f"peaks_plot_{stamp}.png")

# ---------------- Robust CSV loader ----------------
def read_csv_robust(path: Path) -> pd.DataFrame:
    encodings = ["utf-8-sig", "utf-8", "latin1", "cp1252", "iso-8859-1"]
    last_err = None
    for enc in encodings:
        try:
            # sniff delimiter (',' / ';' / '\t')
            return pd.read_csv(path, encoding=enc, sep=None, engine="python")
        except Exception as e:
            last_err = e
    raise last_err

df = read_csv_robust(DATA_FILE)
df.columns = df.columns.str.replace("\ufeff", "", regex=False).str.strip()

# Column aliases
time_candidates = ["Zeit (s)", "zeit (s)", "Zeit", "zeit", "time", "Time", "t"]
x_candidates    = ["x (cm)", "x(cm)", "x", "X", "displacement", "position"]

def pick(colnames, candidates, what):
    lower = {c.lower(): c for c in colnames}
    for cand in candidates:
        k = cand.lower().strip()
        if k in lower: return lower[k]
    raise KeyError(f"Could not find a {what} column. Tried {candidates}. Found: {list(colnames)}")

time_col = pick(df.columns, time_candidates, "time")
x_col    = pick(df.columns, x_candidates, "position/displacement")

# ---------------- Smart numeric conversion ----------------
def smart_to_numeric(s: pd.Series) -> pd.Series:
    # Normalize to ASCII floats:
    out = (
        s.astype(str)
         .str.replace("\u00A0", "", regex=False)   # NBSP
         .str.replace(" ", "", regex=False)        # spaces
         .str.replace("\u2212", "-", regex=False)  # unicode minus
         # remove thousands separators: 1.234 -> 1234 (but keep decimal dots)
         .str.replace(r"(?<=\d)\.(?=\d{3}(?:\D|$))", "", regex=True)
         # decimal comma -> dot (also in scientific notation like 3,21E+01)
         .str.replace(r"(?<=\d),(?=\d)", ".", regex=True)
    )
    return pd.to_numeric(out, errors="coerce")

df[time_col] = smart_to_numeric(df[time_col])
df[x_col]    = smart_to_numeric(df[x_col])

# Drop bad rows, sort by time, drop duplicate timestamps
df = (df.dropna(subset=[time_col, x_col])
        .sort_values(time_col)
        .drop_duplicates(subset=[time_col], keep="first")
        .reset_index(drop=True))

if len(df) < 3:
    print("❌ Not enough valid numeric rows after cleaning.")
    sys.exit(1)

t = df[time_col].to_numpy()
x = df[x_col].to_numpy()

# ---------------- Hampel outlier filter (optional) ----------------
def hampel(y: np.ndarray, window: int = 7, k: float = 3.0) -> np.ndarray:
    if window % 2 == 0: window += 1
    n = len(y)
    half = window // 2
    y_filt = y.copy()
    for i in range(n):
        lo, hi = max(0, i - half), min(n, i + half + 1)
        med = np.median(y[lo:hi])
        mad = np.median(np.abs(y[lo:hi] - med)) or 1e-9
        if np.abs(y[i] - med) > k * 1.4826 * mad:
            y_filt[i] = med
    return y_filt

x_clean = hampel(x, window=9, k=3.0)

# ---------------- Auto-reverse if amplitude grows over time ----------------
n = len(x_clean)
seg = max( max(10, n // 10), 10)      # at least 10 points
amp_first = np.std(x_clean[:seg])
amp_last  = np.std(x_clean[-seg:])
if amp_first * 1.6 < amp_last:
    # Looks like amplitude increases → reverse so it shows big→small
    t = t[::-1]
    x_clean = x_clean[::-1]
    df = df.iloc[::-1].reset_index(drop=True)

# ---------------- Peak detection ----------------
DISTANCE = 10
PROMINENCE = 0.5
top_idx, _    = find_peaks(x_clean,  distance=DISTANCE, prominence=PROMINENCE)
bottom_idx, _ = find_peaks(-x_clean, distance=DISTANCE, prominence=PROMINENCE)

df["Is Peak?"] = ""
df.loc[top_idx, "Is Peak?"] = "Max"
df.loc[bottom_idx, "Is Peak?"] = "Min"
peaks_only = df[df["Is Peak?"].isin(["Max", "Min"])].copy()

# ---------------- Plot (styled like your target) ----------------
fig, ax = plt.subplots(figsize=(9, 5), dpi=140)
ax.plot(t, x_clean, "-", linewidth=1.2, label="x(t)")
ax.plot(t, x_clean, ".", markersize=2, alpha=0.6)

# Peaks: red = top, green = bottom
if len(top_idx):    ax.plot(t[top_idx], x_clean[top_idx], "o", label="Top Peaks")
if len(bottom_idx): ax.plot(t[bottom_idx], x_clean[bottom_idx], "o", label="Bottom Peaks")

ax.set_xlabel(time_col); ax.set_ylabel(x_col)
ax.set_title("Top and Bottom Peaks Detected")
ax.grid(True, alpha=0.25); ax.legend()
fig.tight_layout(); fig.savefig(out_png, bbox_inches="tight")

# ---------------- Exports ----------------
peaks_only.to_csv(out_csv, index=False)
with pd.ExcelWriter(out_xlsx, engine="xlsxwriter") as w:
    peaks_only.to_excel(w, index=False, sheet_name="peaks_only")

print(f"✅ Detected {len(top_idx)} top peaks and {len(bottom_idx)} bottom peaks.")
print(f"🗂  Input:     {DATA_FILE.resolve()}")
print(f"📄 CSV:       {out_csv.resolve()}")
print(f"📊 Excel:     {out_xlsx.resolve()}")
print(f"🖼  Plot PNG:  {out_png.resolve()}")

plt.show()
