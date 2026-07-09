from fastapi import APIRouter
from app.services.cache import cache
import time
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

router = APIRouter()

# Simple request counter and latency tracking variables
START_TIME = time.time()

@router.get("/health")
async def health():
    # Check cache status
    cache_ok = False
    if cache.enabled:
        try:
            cache.client.ping()
            cache_ok = True
        except Exception:
            pass
    
    # Check if models are loaded for both platforms
    models_ok = False
    try:
        from app.services.predictor import ViralPredictor
        # Check if singletons exist (avoid triggering load if not loaded yet)
        gplay_loaded = "gplay" in ViralPredictor._instances
        apple_loaded = "apple" in ViralPredictor._instances
        models_ok = gplay_loaded and apple_loaded
    except Exception:
        pass

    return {
        "status": "healthy",
        "uptime_seconds": int(time.time() - START_TIME),
        "redis_connection": "connected" if cache_ok else "disconnected/fallback",
        "models_preloaded": models_ok,
    }

@router.get("/metrics")
async def metrics():
    # Return Prometheus metrics
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
