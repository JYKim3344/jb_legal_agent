import logging
import threading
from contextlib import asynccontextmanager
from dotenv import load_dotenv

# Load env variables before importing other local modules
load_dotenv()

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from finance_ai.orchestrator import graph
from finance_ai.daemons import freshness

# Setup basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample law API IDs for watching:
# 001540 (Capital Markets Act), etc.
WATCH_LAW_IDS = ["001540"]

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Start freshness daemon in a background thread
    logger.info("Starting Freshness Daemon in background thread...")
    daemon_thread = threading.Thread(
        target=freshness.run_daemon,
        args=(WATCH_LAW_IDS,),
        daemon=True
    )
    daemon_thread.start()
    logger.info("Freshness Daemon thread started successfully.")
    yield
    # Shutdown
    logger.info("Stopping Application Server...")

app = FastAPI(
    title="Korean Financial Law Regulatory Assistant API",
    description="API server to query compliance regulatory pipeline using LangGraph",
    version="1.0.0",
    lifespan=lifespan
)

class ComplianceRequest(BaseModel):
    query: str

class ComplianceResponse(BaseModel):
    status: str
    report: str | None = None
    disclaimer_injected: bool | None = None
    message: str | None = None

@app.post("/compliance", response_model=ComplianceResponse)
def handle_compliance_query(payload: ComplianceRequest):
    logger.info(f"Received query: {payload.query}")
    try:
        result = graph.run(payload.query)
        logger.info(f"Pipeline executed successfully with status: {result.get('status')}")
        return result
    except Exception as e:
        logger.error(f"Error executing graph pipeline: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

@app.get("/health")
def health_check():
    return {"status": "healthy"}

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
def read_root():
    import os
    index_path = os.path.join("static", "index.html")
    if not os.path.exists(index_path):
        return HTMLResponse(content="<h1>Frontend is building... Please refresh in a moment.</h1>", status_code=200)
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read(), status_code=200)

