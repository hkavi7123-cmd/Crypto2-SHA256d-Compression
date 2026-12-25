"""FastAPI Backend Application Entrypoint for Crypto2 SHA-256d Research & Mining Platform."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.routes import router

app = FastAPI(
    title="Crypto2 SHA-256d Platform API",
    description="REST API for SHA-256d Computational Compression Research (Stages 1–100), Blockchain Validation, and Mining Engine",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "Crypto2 SHA-256d Platform API",
        "version": "2.0.0",
        "docs_url": "/docs",
    }
