import logging
from typing import Dict

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_orchestrator.api.routes import router
from ai_orchestrator.config import get_settings

# Configure INFO logging for our own package so background enrichment
# and forum crawler progress are visible in the server logs.
logging.getLogger("ai_orchestrator").setLevel(logging.INFO)

settings = get_settings()

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}
