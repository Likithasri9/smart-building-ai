"""Cleaning + feature engineering. All windows are BACKWARD-looking (no future data) to avoid leakage."""
import numpy as np, pandas as pd

RANGES = {"Temperature": (-10, 60), "Humidity": (0, 100), "Light": (0, 10000), "CO2": (300, 10000)}

def humidity_ratio(temp_c, rh_pct, p_pa=101325.0):
    """kg water / kg dry air. Psat via Magnus formula."""
    psat = 610.94 * np.exp(17.625 * temp_c / (temp_c + 243.04))
    pw = rh_pct / 100.0 * psat
    return 0.622 * pw / (p_pa - pw)

def raw_to_proxy(ldr_raw, gas_raw):
    """Wokwi ADC (0-4095) -> UCI-like units. PROXIES, not calibrated lux/ppm."""
    light = np.asarray(ldr_raw, float) / 4095.0 * 1500.0
    co2 = 400.0 + np.asarray(gas_raw, float) / 4095.0 * 1600.0
    return light, co2

def clean(df, time_col="date"):
    """Timestamp alignment, invalid-value removal, interpolation (limited), noise smoothing."""
    d = df.copy()
    d[time_col] = pd.to_datetime(d[time_col], errors="coerce")
    d = d.dropna(subset=[time_col]).sort_values(time_col).drop_duplicates(time_col).set_index(time_col)
    for c, (lo, hi) in RANGES.items():
        if c in d:
            d[c] = pd.to_numeric(d[c], errors="coerce")
            d.loc[(d[c] < lo) | (d[c] > hi), c] = np.nan          # invalid -> missing
            d[c] = d[c].interpolate(method="time", limit=5, limit_direction="forward")  # gaps <=5 samples only
    d = d.dropna(subset=[c for c in RANGES if c in d])
    for c in [c for c in RANGES if c in d]:
        d[c + "_s"] = d[c].rolling("3min", min_periods=1).median()  # noise smoothing (median of last 3 min)
    return d

def _slope(x):  # per-minute change across the window
    return 0.0 if len(x) < 2 else (x[-1] - x[0]) / max(len(x) - 1, 1)

def engineer(d):
    """Adds rolling means, CO2 slope, light trend, humidity ratio, hour. Uses backward windows only."""
    f = d.copy()
    f["HumidityRatio_f"] = humidity_ratio(f["Temperature_s"], f["Humidity_s"])
    f["CO2_roll5"] = f["CO2_s"].rolling("5min", min_periods=1).mean()
    f["CO2_roll15"] = f["CO2_s"].rolling("15min", min_periods=1).mean()
    f["CO2_slope"] = f["CO2_s"].rolling("5min", min_periods=2).apply(_slope, raw=True).fillna(0.0)
    f["Light_roll5"] = f["Light_s"].rolling("5min", min_periods=1).mean()
    f["Light_trend"] = f["Light_s"].rolling("5min", min_periods=2).apply(_slope, raw=True).fillna(0.0)
    f["Temp_roll5"] = f["Temperature_s"].rolling("5min", min_periods=1).mean()
    f["Hum_roll5"] = f["Humidity_s"].rolling("5min", min_periods=1).mean()
    f["Hour"] = f.index.hour
    return f

FEATURES = ["Temperature_s", "Humidity_s", "Light_s", "CO2_s", "HumidityRatio_f", "CO2_roll5", "CO2_roll15",
            "CO2_slope", "Light_roll5", "Light_trend", "Temp_roll5", "Hum_roll5"]  # Hour excluded by default (schedule shortcut)

def process(df, time_col="date"):
    return engineer(clean(df, time_col))
