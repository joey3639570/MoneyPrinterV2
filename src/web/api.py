from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import sys

# Ensure src is in python path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(ROOT_DIR)

from src.cache import get_accounts
from src.tasks.media_tasks import generate_youtube_video_task, generate_twitter_post_task
from src.tasks.celery_app import celery_app
from celery.result import AsyncResult

app = FastAPI(title="MoneyPrinterV2 Web API")

class GenerateRequest(BaseModel):
    account_uuid: str

@app.get("/api/accounts")
def list_accounts():
    """Lists all configured Twitter and YouTube accounts."""
    try:
        yt_accounts = get_accounts("youtube")
        tw_accounts = get_accounts("twitter")
        return {"youtube": yt_accounts, "twitter": tw_accounts}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/generate/youtube")
def trigger_youtube_generation(req: GenerateRequest):
    """Triggers a celery task to generate and upload a YouTube Short."""
    task = generate_youtube_video_task.delay(req.account_uuid)
    return {"message": "Task queued successfully", "task_id": task.id}

@app.post("/api/generate/twitter")
def trigger_twitter_generation(req: GenerateRequest):
    """Triggers a celery task to generate and post a Tweet."""
    task = generate_twitter_post_task.delay(req.account_uuid)
    return {"message": "Task queued successfully", "task_id": task.id}

@app.get("/api/tasks/{task_id}")
def get_task_status(task_id: str):
    """Gets the status of a Celery Task."""
    task_result = AsyncResult(task_id, app=celery_app)
    response = {
        "task_id": task_id,
        "status": task_result.status,
    }
    
    # Catch progress updates if the task sends 'meta' data
    if task_result.info:
        if isinstance(task_result.info, dict):
            response.update(task_result.info)
        elif isinstance(task_result.info, Exception):
            response["error"] = str(task_result.info)
        else:
            response["result"] = str(task_result.info)
            
    return response

# Serve static frontend
static_path = os.path.join(os.path.dirname(__file__), "static")
if not os.path.isdir(static_path):
    os.makedirs(static_path)

app.mount("/static", StaticFiles(directory=static_path), name="static")

@app.get("/")
def serve_index():
    index_file = os.path.join(static_path, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Frontend not found. Place index.html in src/web/static/"}
