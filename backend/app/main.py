from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router
from app.core.config import settings
from app.middleware.security import security_middleware

app = FastAPI(title="HRMS API", version="0.1.0")
app.middleware("http")(security_middleware)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url], allow_credentials=True,
                   allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Content-Type", "X-CSRF-Token"])
app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
