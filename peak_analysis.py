from scipy.signal import find_peaks
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import sys

if len(sys.argv) > 1:
    DATA_FILE = sys.argv[1]
else:
    DATA_FILE = "data.csv"  # Default value

# Load and clean data
df = pd.read_csv(DATA_FILE, encoding="latin1", sep=";")
df["x (cm)"] = df["x (cm)"].str.replace(",", ".").astype(float)
df["Zeit (s)"] = df["Zeit (s)"].astype(str).str.replace(",", ".").astype(float)

x = df["x (cm)"].values
t = df["Zeit (s)"].values

# Detect top peaks (maxima)
top_peaks, _ = find_peaks(x, distance=10, prominence=0.5)

# Detect bottom peaks (minima)
bottom_peaks, _ = find_peaks(-x, distance=10, prominence=0.5)

# Mark in DataFrame
df["Is Peak?"] = ""
df.loc[top_peaks, "Is Peak?"] = "Max"
df.loc[bottom_peaks, "Is Peak?"] = "Min"

# Plot both top and bottom peaks
plt.plot(t, x, label="x(t)")
plt.plot(t[top_peaks], x[top_peaks], "ro", label="Top Peaks")
plt.plot(t[bottom_peaks], x[bottom_peaks], "go", label="Bottom Peaks")
plt.xlabel("Zeit (s)")
plt.ylabel("x (cm)")
plt.title("Top and Bottom Peaks Detected")
plt.legend()
print("📍 chloe 123")

# Filter only the rows with peak points
peak_data = df[df["Is Peak?"].isin(["Max", "Min"])]
print("📍 chloe 456")

# Export to CSV — option 1: working directory
filename = "peaks_only.csv"
peak_data.to_excel("peaks_only.xlsx", index=False)

# Confirm full path
full_path = os.path.abspath(filename)
print("\n✅ File saved successfully!")
print("📍 Full path:", full_path)
plt.show()
