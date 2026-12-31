from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import settings

MAX_BODY = 1_048_576
MAX_UPLOAD = 11 * MAX_BODY


async def security_middleware(request: Request, call_next):
    origin = request.headers.get("origin")
    allowed = {settings.frontend_url, str(request.base_url).rstrip("/")}
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if origin and origin not in allowed:
            return JSONResponse({"detail": "Origin not allowed"}, 403)
        limit = MAX_UPLOAD if request.url.path == "/api/v1/documents" else MAX_BODY
        if len(await request.body()) > limit:
            return JSONResponse({"detail": "Request too large"}, 413)
    response = await call_next(request)
    response.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                             "Referrer-Policy": "no-referrer"})
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if settings.secure_cookies:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response
