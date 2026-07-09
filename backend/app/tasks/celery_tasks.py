import os
from dotenv import load_dotenv
load_dotenv()

from celery import Celery
from celery.signals import worker_init

REDIS_BROKER  = os.getenv("REDIS_BROKER", "redis://localhost:6379/0")
REDIS_BACKEND = os.getenv("REDIS_BACKEND", "redis://localhost:6379/1")

celery_app = Celery(
    "viralapp",
    broker=REDIS_BROKER,
    backend=REDIS_BACKEND
)

@worker_init.connect
def preload_models(**kwargs):
    print("Pre-loading models at Celery worker initialization...")
    try:
        from app.services.predictor import ViralPredictor
        from app.services.sentiment import get_sentiment_pipeline
        ViralPredictor("gplay")
        ViralPredictor("apple")
        get_sentiment_pipeline() # Pre-load RoBERTa model into RAM
        print("All models preloaded successfully!")
    except Exception as e:
        print(f"Error preloading models during worker init: {e}")

@celery_app.task(bind=True, time_limit=120, name="run_prediction")
def run_prediction(self, platform: str, app_id: str, review_count: int = 200):
    # Avoid circular imports by importing inside task
    from app.services.cache import cache
    from app.services import scraper
    from app.services import feature_builder
    from app.services.predictor import ViralPredictor
    from app.services import sentiment

    # Platform must be gplay or apple
    platform = platform.lower()
    if platform not in ("gplay", "apple"):
        raise ValueError(f"Unsupported platform: {platform}")

    cache_key = f"{platform}:{app_id}"
    cached_res = cache.get(cache_key)
    if cached_res:
        print(f"Cache hit for key: {cache_key}")
        return cached_res

    # 1. Fetch metadata and reviews from the store
    if platform == "gplay":
        meta = scraper.get_gplay_metadata(app_id)
        reviews = scraper.get_gplay_reviews(app_id, count=review_count)
        features = feature_builder.build_gplay_features(meta)
        dev_id = str(meta.get("developerId", ""))
        app_name = meta.get("title", "")
    else:
        meta = scraper.get_apple_metadata(app_id)
        reviews = scraper.get_apple_reviews(app_id)
        features = feature_builder.build_apple_features(meta)
        dev_id = features.get("developerId", "")
        app_name = meta.get("title", "")

    # 2. Predict using ensemble singleton
    predictor = ViralPredictor(platform)
    ml_result = predictor.predict(app_name, features, developer_id=dev_id)

    # 3. Analyze review sentiments
    review_texts = [r["content"] for r in reviews if r.get("content")]
    sent_result = sentiment.analyze_reviews(review_texts)

    # 4. Assemble final package
    result = {
        "platform":      platform,
        "app_id":        app_id,
        "app_name":      app_name,
        "app_metadata":  {
            "title":          app_name,
            "icon":           meta.get("icon", ""),
            "developer":      meta.get("developer", ""),
            "genre":          meta.get("genre", ""),
            "rating":         meta.get("score", meta.get("rating", 0)),
            "reviews_count":  len(reviews),
            "price":          meta.get("priceText", "Free") if platform == "gplay" else f"${meta.get('price', 0)}",
        },
        "ml_prediction": ml_result,
        "sentiment":     sent_result,
        "reviews":       reviews[:20],  # Return first 20 reviews for display
    }

    # 3.5 Log prediction to PostgreSQL
    try:
        from app.services.database import log_prediction
        log_prediction(app_id, app_name, platform, ml_result, sent_result)
    except Exception as e:
        print(f"[DATABASE WARNING] Failed to log prediction automatically: {e}")

    # Cache result for 1 hour (3600 seconds)
    cache.set(cache_key, result, ttl=3600)
    return result
