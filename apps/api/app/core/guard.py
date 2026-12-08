"""Bound request resources for a single-instance CredIntel deployment.

Per-process quotas are intentional: run one worker. Use a shared gateway/Redis
limiter before scaling horizontally. No untrusted forwarded headers are read.
"""
from collections import OrderedDict
from time import monotonic
import asyncio
from starlette.responses import JSONResponse
from app.core.config import settings

class RequestGuard:
    def __init__(self, app):
        self.app = app
        self.buckets = OrderedDict()
        self.active_expensive = 0
        self.active_bodies = 0

    def take(self, key, limit, period):
        now = monotonic()
        old = self.buckets.get(key)
        if old is None or now - old[0] >= period:
            if old is None and len(self.buckets) >= 4096:
                for k, v in list(self.buckets.items()):
                    if now - v[0] >= v[2]:
                        self.buckets.pop(k, None)
                if len(self.buckets) >= 4096:
                    return False
            self.buckets[key] = (now, 1, period)
            return True
        if old[1] >= limit:
            return False
        self.buckets[key] = (old[0], old[1] + 1, period)
        return True

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path, method = scope.get("path", ""), scope.get("method", "")
        headers = dict(scope.get("headers", []))
        production = settings.ENVIRONMENT == "production"
        async def secured_send(message):
            if message["type"] == "http.response.start":
                h = list(message.get("headers", []))
                h.extend([(b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"), (b"referrer-policy", b"no-referrer"), (b"permissions-policy", b"camera=(), microphone=(), geolocation=()")])
                if path.startswith("/api/"):
                    h = [(k,v) for k,v in h if k.lower() != b"cache-control"]
                    h.append((b"cache-control", b"no-store"))
                if production:
                    h.extend([(b"strict-transport-security", b"max-age=31536000"), (b"content-security-policy", b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")])
                message["headers"] = h
            await send(message)

        async def reject(code, detail, retry=None):
            extra = {"Retry-After": str(retry)} if retry else None
            await JSONResponse({"detail": detail}, status_code=code, headers=extra)(scope, receive, secured_send)

        api = path.startswith("/api/")
        write = method in ("POST", "PUT", "PATCH", "DELETE")
        if api and production and write:
            origin = headers.get(b"origin", b"").decode("latin-1")
            if origin and origin != settings.PUBLIC_ORIGIN:
                return await reject(403, "Cross-origin write rejected.")
            if headers.get(b"sec-fetch-site") == b"cross-site":
                return await reject(403, "Cross-site write rejected.")

        group = None
        if path in ("/api/v1/auth/login", "/api/v1/auth/register") or (path == "/api/v1/auth/me" and method == "DELETE"):
            group = "auth"
        elif path in ("/api/v1/policies/upload", "/api/v1/policies/analyze-text"):
            group = "upload"
        elif (path.startswith(("/api/v1/tavily/", "/api/v1/gemini/")) and not path.endswith("/status")) or path in ("/api/v1/policies/ask", "/api/v1/policies/analyze-with-gemini", "/api/v1/policies/pros-cons"):
            group = "ai"
        expensive = group in ("upload", "ai")
        if api and production:
            ip = (scope.get("client") or ("unknown", 0))[0]
            if not self.take(("api", ip), 240, 60):
                return await reject(429, "Too many requests.", 60)
            if group:
                per_ip = {"auth": 12, "upload": 6, "ai": 20}[group]
                if not self.take((group, ip), per_ip, 60):
                    return await reject(429, "Request limit reached.", 60)
                if expensive and not self.take(("daily", group), settings.DAILY_EXPENSIVE_REQUEST_LIMIT, 86400):
                    return await reject(429, "Daily service quota reached.", 3600)
            if expensive and self.active_expensive >= 4:
                return await reject(503, "Service busy; retry shortly.", 5)

        # Reserve a bounded number of body readers before buffering any request.
        body_slot = api and write
        if body_slot and self.active_bodies >= 8:
            return await reject(503, "Service busy; retry shortly.", 5)
        if body_slot:
            self.active_bodies += 1
        try:
            await self._dispatch(scope, receive, secured_send, reject, api, write, expensive, production, path, headers)
        finally:
            if body_slot:
                self.active_bodies -= 1

    async def _dispatch(self, scope, receive, secured_send, reject, api, write, expensive, production, path, headers):
        # Enforce body size before multipart/JSON parsing, including chunked requests.
        if api and write:
            limit = 11 * 1024 * 1024 if path.endswith("/policies/upload") else 1024 * 1024
            try:
                declared = int(headers.get(b"content-length", b"0"))
            except ValueError:
                return await reject(400, "Invalid content length.")
            if declared < 0 or declared > limit:
                return await reject(413, "Request body too large.")
            parts = bytearray()
            deadline = monotonic() + 30
            while True:
                try:
                    message = await asyncio.wait_for(receive(), timeout=max(0.01, deadline - monotonic()))
                except TimeoutError:
                    return await reject(408, "Request upload timed out.")
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                if monotonic() > deadline:
                    return await reject(408, "Request upload timed out.")
                if len(parts) + len(chunk) > limit:
                    return await reject(413, "Request body too large.")
                parts.extend(chunk)
                if not message.get("more_body", False):
                    break
            original_receive = receive
            delivered = False
            async def bounded_receive():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {"type": "http.request", "body": bytes(parts), "more_body": False}
                return await original_receive()
            receive = bounded_receive

        if expensive:
            if production and self.active_expensive >= 4:
                return await reject(503, "Service busy; retry shortly.", 5)
            self.active_expensive += 1
        try:
            await self.app(scope, receive, secured_send)
        finally:
            if expensive:
                self.active_expensive -= 1
