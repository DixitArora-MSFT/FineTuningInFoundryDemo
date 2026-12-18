import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.agent import run_agent
from app.config import settings


ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT.parent
app = FastAPI(title="BFSI Fine-Tuning Demo")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


class CompareRequest(BaseModel):
    message: str = Field(min_length=5, max_length=1000)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/api/config")
def config() -> dict:
    return {
        "base_model": settings.base_deployment,
        "fine_tuned_model": settings.fine_tuned_deployment or None,
        "fine_tuned_ready": bool(settings.fine_tuned_deployment),
    }


@app.get("/api/metrics")
def metrics() -> dict:
    files = {
        "base": PROJECT_ROOT / "artifacts" / "baseline_results_v3.json",
        "fine_tuned": PROJECT_ROOT / "artifacts" / "fine_tuned_results.json",
    }
    return {
        name: json.loads(path.read_text(encoding="utf-8"))["summary"]
        for name, path in files.items()
        if path.exists()
    }


@app.post("/api/compare")
def compare(request: CompareRequest) -> dict:
    try:
        base = run_agent(settings.base_deployment, request.message)
        tuned = (
            run_agent(settings.fine_tuned_deployment, request.message)
            if settings.fine_tuned_deployment
            else None
        )
        return {"base": base, "fine_tuned": tuned}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
