"""Portfolio deployment: real API and same-origin static frontend."""

from collections import deque
from pathlib import Path
from time import monotonic

from fastapi.staticfiles import StaticFiles
from starlette.responses import JSONResponse

from fitadapt.api.app import create_app

MAX_BODY = 256 * 1024
MAX_REQUESTS = 30
WINDOW = 60
requests: deque[float] = deque()


class DemoLimits:
    """Bound public demo POST traffic per worker, without trusting client headers."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        now = monotonic()
        while requests and requests[0] <= now - WINDOW:
            requests.popleft()
        if len(requests) >= MAX_REQUESTS:
            await JSONResponse(
                {"detail": "Demo is busy. Try again in a minute."},
                status_code=429,
                headers={"Retry-After": "60"},
            )(scope, receive, send)
            return
        requests.append(now)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_BODY:
                await JSONResponse({"detail": "Demo request exceeds 256 KiB."}, status_code=413)(
                    scope, receive, send
                )
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)


app = create_app()
app.add_middleware(DemoLimits)
app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parents[1] / "web" / "dist", html=True),
    name="web",
)
