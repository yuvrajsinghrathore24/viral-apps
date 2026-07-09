import time
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from app.api.routes import predict, health
from prometheus_client import Counter, Histogram

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="PlayPredict AI Backend",
    description="Ensemble predictive pipeline for App success and sentiment analysis",
    version="1.0.0"
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.on_event("startup")
def on_startup():
    from app.services.database import init_db
    init_db()

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, restrict this to the frontend domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus Metrics Middleware
REQUEST_COUNT = Counter(
    "api_requests_total", 
    "Total number of API requests received", 
    ["method", "endpoint", "http_status"]
)
REQUEST_LATENCY = Histogram(
    "api_request_duration_seconds", 
    "Latencies of HTTP requests in seconds", 
    ["method", "endpoint"]
)

@app.middleware("http")
async def monitor_requests(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    
    # Exclude health and metrics from tracking to keep graphs clean
    endpoint = request.url.path
    if endpoint not in ("/metrics", "/health"):
        duration = time.time() - start_time
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=endpoint,
            http_status=response.status_code
        ).inc()
        REQUEST_LATENCY.labels(
            method=request.method,
            endpoint=endpoint
        ).observe(duration)
        
    return response

# Register routers
app.include_router(predict.router, prefix="/api", tags=["Prediction"])
app.include_router(health.router, tags=["Health"])

@app.get("/")
async def root():
    return {
        "message": "Welcome to PlayPredict AI API",
        "docs_url": "/docs",
        "health_url": "/health"
    }
