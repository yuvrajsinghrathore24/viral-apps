import pandas as pd
import numpy as np
import joblib
from pathlib import Path

ASSETS_DIR = Path("assets")
MODELS_DIR = ASSETS_DIR / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)

def build_smoothed_lookup(df, group_col, target_col, smoothing=10):
    global_mean = df[target_col].mean()
    
    # Compute mean and count for each group
    agg = df.groupby(group_col)[target_col].agg(["mean", "count"])
    
    # Apply smoothing formula
    smoothed = (
        (agg["mean"] * agg["count"] + global_mean * smoothing)
        / (agg["count"] + smoothing)
    )
    
    return smoothed.to_dict(), global_mean

def main():
    print("Building Google Play developer lookup table...")
    gp = pd.read_parquet(ASSETS_DIR / "gplay_phase1.parquet")
    gp["Log_Installs"] = np.log1p(gp["Installs_Numeric"])
    gp_lookup, gp_global_mean = build_smoothed_lookup(
        gp, group_col="Developer Id", target_col="Log_Installs", smoothing=10
    )
    
    joblib.dump(
        {"lookup": gp_lookup, "global_mean": gp_global_mean},
        MODELS_DIR / "dev_lookup_gplay.pkl"
    )
    print(f"GP Lookup built: {len(gp_lookup):,} developers. Global Mean: {gp_global_mean:.4f}")
    
    print("\nBuilding Apple Store developer lookup table...")
    ap = pd.read_parquet(ASSETS_DIR / "apple_phase1.parquet")
    ap["Log_Reviews"] = np.log1p(ap["Log_Reviews"].fillna(0))
    ap_lookup, ap_global_mean = build_smoothed_lookup(
        ap, group_col="DeveloperId", target_col="Log_Reviews", smoothing=10
    )
    
    joblib.dump(
        {"lookup": ap_lookup, "global_mean": ap_global_mean},
        MODELS_DIR / "dev_lookup_apple.pkl"
    )
    print(f"Apple Lookup built: {len(ap_lookup):,} developers. Global Mean: {ap_global_mean:.4f}")
    print("\nDeveloper lookup tables successfully saved to assets/models/")

if __name__ == "__main__":
    main()
