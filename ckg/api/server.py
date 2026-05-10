from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ckg.api import deps
from ckg.api.routes import architecture, c4, context, database, decisions, domain, releases, structure, sync

app = FastAPI(title="CKG API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://localhost:5173", "http://127.0.0.1:8000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(architecture.router)
app.include_router(context.router)
app.include_router(c4.router)
app.include_router(decisions.router)
app.include_router(structure.router)
app.include_router(database.router)
app.include_router(domain.router)
app.include_router(releases.router)
app.include_router(sync.router)


def create_app(db_path: str) -> FastAPI:
    deps.configure(db_path)

    dist_dir = os.path.join(os.path.dirname(__file__), "..", "ui", "dist")
    if os.path.isdir(dist_dir):
        from fastapi.staticfiles import StaticFiles
        app.mount("/", StaticFiles(directory=dist_dir, html=True), name="ui")

    return app
