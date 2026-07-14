from __future__ import annotations

import time
from collections import defaultdict, deque
from typing import Deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import settings
from app.utils.dependencies import client_ip


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app) -> None:
        super().__init__(app)
        self._hits: dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next) -> Response:
        if not settings.rate_limit_enabled:
            return await call_next(request)

        limit, window = self._policy_for(request)
        key = f"{client_ip(request) or 'unknown'}:{request.url.path}"
        now = time.monotonic()
        hits = self._hits[key]
        while hits and now - hits[0] > window:
            hits.popleft()

        if len(hits) >= limit:
            retry_after = max(1, int(window - (now - hits[0])))
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Muitas requisicoes. Tente novamente em instantes.",
                    "code": "rate_limited",
                    "request_id": getattr(request.state, "request_id", None),
                },
                headers={"Retry-After": str(retry_after)},
            )

        hits.append(now)
        return await call_next(request)

    @staticmethod
    def _policy_for(request: Request) -> tuple[int, int]:
        if request.url.path == "/auth/login" and request.method.upper() == "POST":
            return settings.login_rate_limit_requests, settings.login_rate_limit_window_seconds
        return settings.rate_limit_requests, settings.rate_limit_window_seconds
