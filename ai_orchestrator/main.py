from fastapi import FastAPI

from ai_orchestrator.api.routes import router
from ai_orchestrator.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)
app.include_router(router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}

