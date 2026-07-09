import numpy as np
import pandas as pd
from datetime import datetime

def parse_date(date_val):
    if not date_val:
        return datetime.utcnow()
    if isinstance(date_val, datetime):
        return date_val
    if isinstance(date_val, (int, float)):
        try:
            return datetime.fromtimestamp(date_val / 1000.0)
        except Exception:
            return datetime.utcnow()
    
    # Try parsing string formats
    now = datetime.utcnow()
    for fmt in ("%b %d, %Y", "%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%d %b %Y"):
        try:
            return datetime.strptime(str(date_val).strip(), fmt)
        except ValueError:
            pass
    return now

def price_tier(p):
    if p == 0:
        return "free"
    elif p <= 0.99:
        return "under_1"
    elif p <= 2.99:
        return "budget"
    elif p <= 9.99:
        return "mid"
    else:
        return "premium"

def size_bin(mb):
    if pd.isna(mb) or mb <= 0:
        return "unknown"
    elif mb < 10:
        return "tiny"
    elif mb < 50:
        return "small"
    elif mb < 150:
        return "medium"
    elif mb < 500:
        return "large"
    else:
        return "huge"

def build_gplay_features(meta: dict) -> dict:
    """Transform Google Play scraper meta -> dict of features."""
    price = meta.get("price", 0)
    if price is None:
        price = 0
    elif isinstance(price, str):
        # strip currency symbols
        try:
            price = float("".join(c for c in price if c.isdigit() or c == "."))
        except ValueError:
            price = 0

    # Size in MB
    size_str = meta.get("size", "0")
    size_mb = 0.0
    if size_str:
        # e.g., "15M", "3.2G", "45k" or bytes
        if isinstance(size_str, (int, float)):
            size_mb = float(size_str) / (1024 * 1024)
        else:
            size_str = str(size_str).upper()
            try:
                num_part = "".join(c for c in size_str if c.isdigit() or c == ".")
                val = float(num_part) if num_part else 0
                if "G" in size_str:
                    size_mb = val * 1024
                elif "M" in size_str:
                    size_mb = val
                elif "K" in size_str:
                    size_mb = val / 1024
                else:
                    size_mb = val / (1024 * 1024)  # assume bytes
            except ValueError:
                size_mb = 15.0  # fallback

    now = datetime.utcnow()
    released = parse_date(meta.get("released"))
    updated = parse_date(meta.get("updated"))
    
    days_rel = max((now - released).days, 0)
    days_upd = max((now - updated).days, 0)
    
    name = str(meta.get("title", ""))
    content_rating_ord = {
        "Everyone": 0, "Everyone 10+": 1,
        "Teen": 2, "Mature 17+": 3, "Adults only 18+": 4
    }.get(meta.get("contentRating", "Everyone"), 0)

    # Monetisation score
    ad_supported = int(bool(meta.get("adSupported", False)))
    in_app_purchases = int(bool(meta.get("offersIAP", False) or meta.get("inAppProducts", False)))
    monetisation_score = ad_supported + in_app_purchases

    features = {
        "Category":               meta.get("genre", "Tools"),
        "Content Rating":         meta.get("contentRating", "Everyone"),
        "Price_Tier":             price_tier(price),
        "Size_Bin":               size_bin(size_mb),
        "Is_Free":                int(price == 0),
        "Log_Price":              np.log1p(price),
        "Log_Size_MB":            np.log1p(size_mb),
        "Min_Android_Num":        float(str(meta.get("androidVersion", "5")).split(".")[0].split("-")[0] or 5),
        "Content_Rating_Ord":     content_rating_ord,
        "Monetisation_Score":     monetisation_score,
        "Is_USD":                 int(meta.get("currency", "USD") == "USD"),
        "Name_Word_Count":        len(name.split()),
        "Name_Char_Len":          len(name),
        "Name_Has_Pro":           int(bool(pd.Series([name]).str.contains(r"\bPro\b", case=False).iloc[0])),
        "Name_Has_Free":          int(bool(pd.Series([name]).str.contains(r"\bFree\b", case=False).iloc[0])),
        "Name_Has_Lite":          int(bool(pd.Series([name]).str.contains(r"\bLite\b", case=False).iloc[0])),
        "Name_Has_Plus":          int(bool(pd.Series([name]).str.contains(r"\bPlus\b|\+", case=False).iloc[0])),
        "Name_Has_Premium":       int(bool(pd.Series([name]).str.contains(r"\bPremium\b", case=False).iloc[0])),
        "Name_Has_Number":        int(any(c.isdigit() for c in name)),
        "Name_Has_Emoji":         int(bool(pd.Series([name]).str.contains("[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF]").iloc[0])),
        "Days_Since_Release":     days_rel,
        "Days_Since_Update":      days_upd,
        "Update_Lag_Days":        max(days_upd - days_rel, 0),
        "Log_App_Age_Days":       np.log1p(days_rel),
        "Log_Days_Since_Update":  np.log1p(days_upd),
        "Release_Year":           released.year,
        "Release_Quarter":        (released.month - 1) // 3 + 1,
        "Recently_Updated":       int(days_upd <= 180),
        "Is_Zombie":              int(days_upd > 730),
        "Dev_App_Count":          0,  # We will fill developer stats from scraping or defaults
        "Log_Dev_App_Count":      0,
        "Ad Supported":           ad_supported,
        "In App Purchases":       in_app_purchases,
        "Editors Choice":         int(bool(meta.get("editorsChoice", False))),
        "Dev_OOF_MedianInstalls": 0,  # Will be filled by predictor lookup
    }
    return features

def build_apple_features(meta: dict) -> dict:
    """Transform Apple scraper meta -> dict of features."""
    price = meta.get("price", 0)
    if price is None:
        price = 0
    
    size_bytes = meta.get("size", 0) or 0
    size_mb = float(size_bytes) / (1024 * 1024)

    now = datetime.utcnow()
    released = parse_date(meta.get("released"))
    updated = parse_date(meta.get("updated"))
    
    days_rel = max((now - released).days, 0)
    days_upd = max((now - updated).days, 0)
    
    name = str(meta.get("title", ""))
    content_rating = meta.get("contentRating", "4+")
    content_rating_ord = {
        "4+": 0, "9+": 1, "12+": 2, "17+": 3
    }.get(content_rating, 0)

    features = {
        "Primary_Genre":          meta.get("genre", "Games"),
        "Content_Rating":         content_rating,
        "Price_Tier":             price_tier(price),
        "Size_Bin":               size_bin(size_mb),
        "Is_Free":                int(price == 0),
        "Log_Price":              np.log1p(price),
        "Log_Size_MB":            np.log1p(size_mb),
        "Required_IOS_Num":       float(str(meta.get("requiredOsVersion", "12")).split(".")[0] or 12),
        "Content_Rating_Ord":     content_rating_ord,
        "Name_Word_Count":        len(name.split()),
        "Name_Char_Len":          len(name),
        "Name_Has_Pro":           int(bool(pd.Series([name]).str.contains(r"\bPro\b", case=False).iloc[0])),
        "Name_Has_Free":          int(bool(pd.Series([name]).str.contains(r"\bFree\b", case=False).iloc[0])),
        "Name_Has_Lite":          int(bool(pd.Series([name]).str.contains(r"\bLite\b", case=False).iloc[0])),
        "Name_Has_Plus":          int(bool(pd.Series([name]).str.contains(r"\bPlus\b|\+", case=False).iloc[0])),
        "Name_Has_Premium":       int(bool(pd.Series([name]).str.contains(r"\bPremium\b", case=False).iloc[0])),
        "Name_Has_Number":        int(any(c.isdigit() for c in name)),
        "Days_Since_Release":     days_rel,
        "Days_Since_Update":      days_upd,
        "Update_Lag_Days":        max(days_upd - days_rel, 0),
        "Log_App_Age_Days":       np.log1p(days_rel),
        "Log_Days_Since_Update":  np.log1p(days_upd),
        "Release_Year":           released.year,
        "Release_Quarter":        (released.month - 1) // 3 + 1,
        "Recently_Updated":       int(days_upd <= 180),
        "Is_Zombie":              int(days_upd > 730),
        "Dev_App_Count":          0,
        "Log_Dev_App_Count":      0,
        "Dev_OOF_MedianProxy":    0,  # Will be filled by predictor lookup
    }
    return features
