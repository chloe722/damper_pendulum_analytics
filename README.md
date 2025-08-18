# Damper Pendulum Analytics

Detects top/bottom peaks from pendulum position–time data and produces plots and an Excel/CSV export.

## Requirements

- **Python**: 3.9–3.11 (project tested with **3.9**)
- **OS**: macOS / Linux / Windows
- **Packages**: pinned in `requirements.txt`  
  (Install them to recreate the exact same environment.)

> If `pip` isn’t found, use `python3 -m pip` in all commands below.

## Quick Start

```bash
# 1) Get the code
git clone <this-repo> damper_pendulum_analytics
cd damper_pendulum_analytics

# 2) (Recommended) Create a virtual environment
python3 -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1

# 3) Install dependencies (exact versions)
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

# 4) Put your input data file in the project folder:
#    data.csv  (semicolon-separated; columns include "x (cm)" and "Zeit (s)")

# 5) Run
python3 peak_analysis.py
```
### Output
- `peaks_only.xlsx` (or `.csv` if you switch to CSV) — detected peaks  
- `peaks.png` — plot (if the script saves a figure)  
- A Matplotlib window may open if `plt.show()` is used  

## Data Format

The script expects a **semicolon-separated** CSV called `data.csv` with at least:

- `x (cm)` — displacement  
- `Zeit (s)` — time  

If your decimal separator is `,`, the script converts it to `.` internally.

## Troubleshooting

- **No GUI / Script “stuck” at plotting**  
  Matplotlib blocks at `plt.show()`. Either close the window or run non-GUI:
  ```bash
  MPLBACKEND=Agg python3 peak_analysis.py


  ## Recreating / Updating the Environment

This repo includes a `requirements.txt` pinned to exact versions.  

### Recreate the Environment

```bash
python3 -m venv .venv
source .venv/bin/activate   # macOS/Linux
```

### Update the Requirements File

```bash
To update the lockfile to your current environment:
# .venv\Scripts\Activate.ps1   # Windows PowerShell
python3 -m pip install -r requirements.txt
```




