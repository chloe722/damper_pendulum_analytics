import io
from datetime import datetime

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
import streamlit as st

st.set_page_config(page_title="Damper Pendulum – Peak Detector", page_icon="📈", layout="centered")

st.markdown(
    """
    <style>
      .stButton>button, .stDownloadButton>button { border-radius: 12px; padding: 0.6rem 1rem; font-weight: 600; }
      .smallnote { color: #666; font-size: 0.9rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📈 Damper Pendulum – Peak Detector")
st.caption("Upload CSV → choose columns → detect **top & bottom peaks** → download results + plot.")

with st.sidebar:
    st.header("How it works")
    st.markdown(
        "1. Upload a **CSV**\n"
        "2. Select your **time** and **position** columns (defaults to `Zeit (s)` / `x (cm)` if present)\n"
        "3. *(Optional)* Click **Auto-tune** or adjust **distance/prominence**\n"
        "4. Download **CSV/Excel/PNG**"
    )
    st.divider()
    st.markdown(
        "**Distance** = minimum separation (points) between peaks  \n"
        "**Prominence** = how tall/meaningful a peak must be"
    )

uploaded = st.file_uploader("Upload a CSV file", type=["csv"])

default_time_candidates = ["Zeit (s)", "time", "t", "Time", "zeit"]
default_pos_candidates  = ["x (cm)", "position", "x", "displacement", "X", "pos"]

def autotune_params(t: np.ndarray, x: np.ndarray) -> tuple[int, float]:
    """
    Estimate sensible 'distance' (in points) and 'prominence' from the data.
    - Dominant period via autocorrelation peak -> distance ≈ 0.4 * period_pts (prevents double counting)
    - Prominence from robust scale: 0.5 * IQR
    """
    # clean
    mask = ~(np.isnan(t) | np.isnan(x))
    t = t[mask]
    x = x[mask]
    n = len(x)
    if n < 16:
        return 10, float(np.nan_to_num(np.subtract(*np.percentile(x, [75, 25])) / 2, nan=0.5))

    # subtract mean to avoid DC bias
    x0 = x - np.median(x)

    # autocorrelation (biased, valid lags)
    ac = np.correlate(x0, x0, mode="full")[n-1:]
    ac /= (np.arange(n, 0, -1))  # normalize by count
    # ignore lag 0; find first prominent peak in ac
    # simple approach: search for the max over lags 1..n//2
    search_end = max(2, n // 2)
    lag = 1 + int(np.argmax(ac[1:search_end]))
    # convert to points
    period_pts = max(2, lag)
    distance_pts = max(1, int(round(0.4 * period_pts)))  # conservative separation

    # robust prominence from IQR
    iqr = np.subtract(*np.percentile(x, [75, 25]))
    prominence = max(0.0, float(0.5 * iqr))

    return distance_pts, prominence

if uploaded:
    try:
        df = pd.read_csv(uploaded)
    except Exception as e:
        st.error(f"Could not read CSV: {e}")
        st.stop()

    if df.empty:
        st.warning("The file seems to be empty.")
        st.stop()

    # Column selectors with smart defaults
    time_col_guess = next((c for c in default_time_candidates if c in df.columns), df.columns[0])
    pos_col_guess  = next((c for c in default_pos_candidates  if c in df.columns), df.columns[min(1, len(df.columns)-1)])

    st.subheader("Select columns")
    c1, c2 = st.columns(2)
    with c1:
        time_col = st.selectbox("Time column", df.columns.tolist(),
                                index=df.columns.get_loc(time_col_guess))
    with c2:
        pos_col = st.selectbox("Position/Displacement column", df.columns.tolist(),
                               index=df.columns.get_loc(pos_col_guess))

    # Numeric conversion preview for Auto-tune
    t_try = pd.to_numeric(df[time_col], errors="coerce").to_numpy()
    x_try = pd.to_numeric(df[pos_col], errors="coerce").to_numpy()

    st.subheader("Peak detection settings")
    s1, s2, s3 = st.columns([1,1,1])
    with s1:
        distance = st.number_input("Minimum distance (points)", min_value=1, value=10, step=1, key="dist")
    with s2:
        prominence = st.number_input("Prominence", min_value=0.0, value=0.5, step=0.1, format="%.2f", key="prom")
    with s3:
        if st.button("⚙️ Auto-tune from data"):
            d_auto, p_auto = autotune_params(t_try, x_try)
            st.session_state["dist"] = int(d_auto)
            st.session_state["prom"] = float(max(0.0, p_auto))
            st.success(f"Auto-tuned → distance: {int(d_auto)}, prominence: {float(max(0.0, p_auto)):.3f}")

    if st.button("🔎 Detect Peaks"):
        try:
            t = pd.to_numeric(df[time_col], errors="coerce").to_numpy()
            x = pd.to_numeric(df[pos_col], errors="coerce").to_numpy()
        except Exception as e:
            st.error(f"Selected columns must be numeric: {e}")
            st.stop()

        valid = ~(np.isnan(t) | np.isnan(x))
        t, x = t[valid], x[valid]
        if len(t) < 3:
            st.error("Not enough valid numeric data after cleaning.")
            st.stop()

        top_idx, _ = find_peaks(x, distance=int(distance), prominence=float(prominence))
        bottom_idx, _ = find_peaks(-x, distance=int(distance), prominence=float(prominence))

        clean_df = pd.DataFrame({time_col: t, pos_col: x})
        clean_df["Is Peak?"] = ""
        clean_df.loc[top_idx, "Is Peak?"] = "Max"
        clean_df.loc[bottom_idx, "Is Peak?"] = "Min"

        peaks_only = clean_df[clean_df["Is Peak?"].isin(["Max", "Min"])].copy()

        fig, ax = plt.subplots(figsize=(8, 4.5), dpi=140)
        ax.plot(t, x, label="x(t)")
        if len(top_idx) > 0: ax.plot(t[top_idx], x[top_idx], "o", label="Top Peaks")
        if len(bottom_idx) > 0: ax.plot(t[bottom_idx], x[bottom_idx], "o", label="Bottom Peaks")
        ax.set_xlabel(time_col); ax.set_ylabel(pos_col)
        ax.set_title("Top and Bottom Peaks Detected"); ax.legend(); ax.grid(True, alpha=0.25)
        st.pyplot(fig, use_container_width=True)

        # Downloads
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_bytes = peaks_only.to_csv(index=False).encode("utf-8")

        xls_buf = io.BytesIO()
        with pd.ExcelWriter(xls_buf, engine="xlsxwriter") as writer:
            peaks_only.to_excel(writer, index=False, sheet_name="peaks_only")
        xls_bytes = xls_buf.getvalue()

        img_buf = io.BytesIO()
        fig.savefig(img_buf, format="png", bbox_inches="tight")
        img_bytes = img_buf.getvalue()

        st.subheader("Download results")
        d1, d2, d3 = st.columns(3)
        with d1:
            st.download_button("⬇️ peaks_only.csv", data=csv_bytes,
                               file_name=f"peaks_only_{timestamp}.csv", mime="text/csv")
        with d2:
            st.download_button("⬇️ peaks_only.xlsx", data=xls_bytes,
                               file_name=f"peaks_only_{timestamp}.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        with d3:
            st.download_button("⬇️ plot.png", data=img_bytes,
                               file_name=f"peaks_plot_{timestamp}.png", mime="image/png")

        st.markdown(
            f"<p class='smallnote'>Detected {len(top_idx)} top peaks and {len(bottom_idx)} bottom peaks.</p>",
            unsafe_allow_html=True,
        )

else:
    st.info("Upload a CSV to get started.")

st.markdown("---")
st.markdown("<span class='smallnote'>Built with Streamlit · Pandas · NumPy · SciPy · Matplotlib.</span>", unsafe_allow_html=True)
