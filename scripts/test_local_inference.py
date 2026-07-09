import sys
import os
from pathlib import Path

# Add backend directory to path so we can import app modules
BACKEND_DIR = Path("backend")
sys.path.append(str(BACKEND_DIR.absolute()))

from app.tasks.celery_tasks import run_prediction

def test_platform(platform: str, app_id: str):
    print("=" * 60)
    print(f"Testing local synchronous inference for {platform.upper()}: {app_id}")
    print("=" * 60)
    try:
        # Run prediction synchronously (calls scraper, builder, predictor, sentiment)
        result = run_prediction(platform, app_id, review_count=15)
        print("Success! Inference output:")
        print(f"  App Name:       {result['app_name']}")
        print(f"  Developer:      {result['app_metadata']['developer']}")
        print(f"  Install Tier:   {result['ml_prediction']['tier_label']}")
        print(f"  Will hit 1M+:   {result['ml_prediction']['will_hit_1m']}")
        print(f"  Confidence:     {result['ml_prediction']['confidence']}%")
        print(f"  Sentiments:     {result['sentiment']}")
        print(f"  Top Features:   {result['ml_prediction']['top_features']}")
        print(f"  Reviews Fetched:{len(result['reviews'])}")
    except Exception as e:
        print(f"Failed: {e}")
        import traceback
        traceback.print_exc()

def main():
    # 1. Test Google Play Store (WhatsApp)
    test_platform("gplay", "com.whatsapp")
    
    # 2. Test Apple App Store (WhatsApp)
    test_platform("apple", "310633997")

if __name__ == "__main__":
    main()
