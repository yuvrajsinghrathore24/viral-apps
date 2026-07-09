from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import PredictRequest
from app.tasks.celery_tasks import run_prediction

router = APIRouter()

@router.post("/predict")
async def predict(req: PredictRequest, sync: bool = Query(False, description="Run synchronously for testing/debugging (no Celery required)")):
    try:
        platform = req.platform
        app_id = req.app_id
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if sync:
        # Run synchronously on the main thread (useful for testing/development)
        print(f"Running prediction synchronously for: {platform} - {app_id}")
        try:
            # Call Celery task function directly
            result = run_prediction(platform, app_id, req.review_count)
            return {"status": "success", "result": result}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")
    else:
        # Run asynchronously via Celery
        try:
            task = run_prediction.delay(platform, app_id, req.review_count)
            return {"task_id": task.id, "status": "enqueued"}
        except Exception as e:
            # Fallback warning if Redis is down
            raise HTTPException(
                status_code=503, 
                detail=f"Task queue unavailable (is Redis running?): {str(e)}"
            )

@router.get("/status/{task_id}")
async def status(task_id: str):
    from celery.result import AsyncResult
    try:
        result = AsyncResult(task_id)
        if result.state == "SUCCESS":
            return {"status": "success", "result": result.get()}
        elif result.state == "FAILURE":
            return {"status": "failed", "error": str(result.info)}
        elif result.state == "PENDING":
            return {"status": "pending"}
        else:
            return {"status": result.state.lower()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
