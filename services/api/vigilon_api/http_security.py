from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_API_BODY = 16 * 1024


class LimitApiBody:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if (
            scope["type"] != "http"
            or not scope["path"].startswith("/api/v1/")
            or scope["path"] in {"/api/v1/monitor/image", "/api/v1/monitor/video"}
            or scope["method"] not in {"POST", "PUT", "PATCH", "DELETE"}
        ):
            await self.app(scope, receive, send)
            return

        body = bytearray()
        while True:
            chunk = await receive()
            if chunk["type"] == "http.disconnect":
                return
            content = chunk.get("body", b"")
            if len(content) > MAX_API_BODY - len(body):
                response = JSONResponse({"detail": "Request body is too large"}, status_code=413)
                await response(scope, receive, send)
                return
            body.extend(content)
            if not chunk.get("more_body"):
                break

        buffered = bytes(body)

        async def replay() -> Message:
            nonlocal buffered
            if buffered is None:
                return await receive()
            message = {"type": "http.request", "body": buffered, "more_body": False}
            buffered = None
            return message

        await self.app(scope, replay, send)
