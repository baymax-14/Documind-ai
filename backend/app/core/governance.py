"""In-memory sliding window rate limiting."""

import time
from typing import Dict, List, Tuple, Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class SlidingWindowRateLimiter:
    """In-memory sliding window rate limiter per client IP."""

    def __init__(self, default_limit: int = 60, window_seconds: int = 60):
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        self._history: Dict[str, List[float]] = {}
        self._last_sweep = time.time()

    def check_rate_limit(
        self, client_id: str, limit: Optional[int] = None
    ) -> Tuple[bool, int, int]:
        """Check if request is allowed under the rate limit.

        Returns:
            Tuple[is_allowed, remaining_requests, reset_after_seconds]
        """
        now = time.time()
        max_limit = limit if limit is not None else self.default_limit
        cutoff = now - self.window_seconds

        # Once per window, forget clients with no recent requests so the map cannot grow forever
        if now - self._last_sweep > self.window_seconds:
            self._history = {k: v for k, v in self._history.items() if v and v[-1] > cutoff}
            self._last_sweep = now

        timestamps = [t for t in self._history.get(client_id, []) if t > cutoff]
        self._history[client_id] = timestamps

        current_count = len(timestamps)
        remaining = max(0, max_limit - current_count)
        reset_after = (
            int(self.window_seconds - (now - timestamps[0]))
            if timestamps
            else self.window_seconds
        )

        if current_count >= max_limit:
            return False, 0, max(1, reset_after)

        # Record this request
        timestamps.append(now)
        return True, remaining - 1, max(1, reset_after)


# Global rate limiter instance
global_rate_limiter = SlidingWindowRateLimiter(default_limit=60, window_seconds=60)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI/Starlette middleware enforcing tenant rate limits and attaching telemetry headers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        # Bypass health check, OpenAPI schema, and API documentation endpoints from rate limiting
        path = request.url.path
        if any(exempt in path for exempt in ("/health", "/docs", "/openapi.json", "/redoc")):
            return await call_next(request)

        # Key by client IP only: a client-chosen header would let anyone reset their own limit.
        # shortcut: behind a reverse proxy every client shares the proxy's IP, trust X-Forwarded-For from it then
        client_ip = request.client.host if request.client else "127.0.0.1"

        # Stricter rate limits for generative endpoints
        limit = 20 if "/chat" in path or "/workflows" in path else 60

        is_allowed, remaining, reset_after = global_rate_limiter.check_rate_limit(
            client_ip, limit=limit
        )

        if not is_allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "detail": f"Too many requests. Limit is {limit} requests per minute.",
                    "reset_after_seconds": reset_after,
                },
                headers={
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(reset_after),
                    "Retry-After": str(reset_after),
                },
            )

        response: Response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(reset_after)
        return response
