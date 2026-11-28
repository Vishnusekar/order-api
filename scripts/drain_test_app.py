import asyncio
import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from app.main import app

pod_name = os.environ.get("POD_NAME", "unknown")
hold_seconds = 18


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def log_event(event, **details):
    print(
        json.dumps({"event": event, "pod": pod_name, "timestamp": timestamp(), **details}),
        flush=True,
    )


class DrainTestMiddleware:
    def __init__(self, application):
        self.application = application

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.application(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        request_id = headers.get(b"x-drain-test-id", b"").decode("ascii", "replace")
        if request_id and scope.get("path") == "/orders":
            body_messages = []
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    log_event("request_disconnected", request_id=request_id)
                    return
                body_messages.append(message)
                if message["type"] == "http.request" and not message.get("more_body", False):
                    break

            async def replay_receive():
                if body_messages:
                    return body_messages.pop(0)
                return await receive()

            log_event(
                "request_started",
                request_id=request_id,
                hold_seconds=hold_seconds,
                body_bytes=sum(len(message.get("body", b"")) for message in body_messages),
            )
            try:
                await asyncio.sleep(hold_seconds)
                await self.application(scope, replay_receive, send)
            except Exception:
                log_event("request_failed", request_id=request_id)
                raise
            log_event("request_completed", request_id=request_id)
            return

        async def send_with_pod_header(message):
            if message["type"] == "http.response.start":
                response_headers = list(message.get("headers", []))
                response_headers.append(
                    (b"x-drain-test-pod", pod_name.encode("ascii", "replace"))
                )
                message = {**message, "headers": response_headers}
            await send(message)

        await self.application(scope, receive, send_with_pod_header)


original_lifespan = app.router.lifespan_context


@asynccontextmanager
async def test_lifespan(application):
    log_event("application_startup")
    async with original_lifespan(application):
        yield
    log_event("application_shutdown")


app.router.lifespan_context = test_lifespan
app.add_middleware(DrainTestMiddleware)
