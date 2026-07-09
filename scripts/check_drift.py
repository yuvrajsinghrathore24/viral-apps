import os
import json
import pandas as pd
import numpy as np
from pathlib import Path
from evidently.legacy.report import Report
from evidently.legacy.metric_preset import DataDriftPreset

ASSETS_DIR = Path("assets")
LOGS_DIR = Path("backend/logs")
LOGS_DIR.mkdir(parents=True, exist_ok=True)

def load_reference_data(platform: str) -> pd.DataFrame:
    """Load reference data from phase 1 parquet files."""
    if platform == "gplay":
        path = ASSETS_DIR / "gplay_phase1.parquet"
    else:
        path = ASSETS_DIR / "apple_phase1.parquet"
        
    if not path.exists():
        raise FileNotFoundError(f"Reference dataset not found at {path}")
        
    df = pd.read_parquet(path)
    # Take a sample of 1000 rows for faster comparison
    return df.sample(n=min(1000, len(df)), random_state=42)

def load_current_data(platform: str, reference_df: pd.DataFrame) -> pd.DataFrame:
    """Load current inference data, falling back to mocked drift data if none exists."""
    log_file = LOGS_DIR / f"inference_logs_{platform}.jsonl"
    
    if log_file.exists():
        print(f"Loading real inference logs from {log_file}...")
        records = []
        with open(log_file, "r") as f:
            for line in f:
                if line.strip():
                    records.append(json.loads(line))
        if len(records) >= 50:
            # Reconstruct DataFrame from logged features
            df = pd.DataFrame([r["features"] for r in records])
            # Align columns
            for col in reference_df.columns:
                if col not in df.columns:
                    df[col] = np.nan
            return df[reference_df.columns]

    print("No production inference logs found. Generating mock current data (introducing 15% drift for demo)...")
    # Clone reference data and inject some synthetic drift (e.g., increase age and update lag)
    current_df = reference_df.copy()
    
    # Introduce drift in days since release and update lag (simulating aging app catalog)
    if "Days_Since_Release" in current_df.columns:
        current_df["Days_Since_Release"] = current_df["Days_Since_Release"] * 1.25
    if "Days_Since_Update" in current_df.columns:
        current_df["Days_Since_Update"] = current_df["Days_Since_Update"] * 1.40
        
    return current_df

def run_drift_check(platform: str):
    print(f"\n=== Running Evidently.ai Drift Check for {platform.upper()} ===")
    
    # Load data
    ref_df = load_reference_data(platform)
    cur_df = load_current_data(platform, ref_df)
    
    # Select subset of numeric features to monitor to keep reports concise and meaningful
    if platform == "gplay":
        monitor_features = [
            "Log_Price", "Log_Size_MB", "Days_Since_Release", "Days_Since_Update",
            "Update_Lag_Days", "Log_App_Age_Days", "Log_Days_Since_Update"
        ]
    else:
        monitor_features = [
            "Log_Price", "Log_Size_MB", "Days_Since_Release", "Days_Since_Update",
            "Update_Lag_Days", "Log_App_Age_Days", "Log_Days_Since_Update"
        ]
        
    # Keep only target columns and monitor features
    ref_sub = ref_df[[c for c in monitor_features if c in ref_df.columns]]
    cur_sub = cur_df[[c for c in monitor_features if c in cur_df.columns]]

    # Initialize Evidently Report
    report = Report(metrics=[
        DataDriftPreset(columns=list(ref_sub.columns))
    ])
    
    report.run(reference_data=ref_sub, current_data=cur_sub)
    
    # Save reports
    html_path = LOGS_DIR / f"drift_report_{platform}.html"
    json_path = LOGS_DIR / f"drift_report_{platform}.json"
    
    report.save_html(str(html_path))
    report.save_json(str(json_path))
    
    # Print high-level summary
    report_dict = json.loads(report.json())
    metrics = report_dict["metrics"][0]["result"]
    drift_share = metrics["share_of_drifted_columns"]
    number_drifted = metrics["number_of_drifted_columns"]
    total_monitored = metrics["number_of_columns"]
    
    print(f"Drift check complete!")
    print(f"  Monitored Columns: {total_monitored}")
    print(f"  Drifted Columns:   {number_drifted}")
    print(f"  Drift Share:       {drift_share * 100:.1f}%")
    print(f"  HTML report saved -> {html_path}")
    print(f"  JSON report saved -> {json_path}")

def main():
    try:
        run_drift_check("gplay")
        run_drift_check("apple")
    except Exception as e:
        print(f"Error running drift check: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
