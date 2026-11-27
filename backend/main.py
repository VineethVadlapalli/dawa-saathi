"""Dawa Saathi — FastAPI app: JSON API under /api, static frontend at /."""
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"

app = FastAPI(title="Dawa Saathi", docs_url="/api/docs", openapi_url="/api/openapi.json")


def sarvam_enabled() -> bool:
    return bool(os.environ.get("SARVAM_API_KEY", "").strip())


@app.get("/api/health")
def health():
    return {"ok": True, "sarvam": sarvam_enabled()}


# Static frontend last, so /api routes win.
app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
