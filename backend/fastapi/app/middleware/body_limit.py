from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_TOO_LARGE_RESPONSE = JSONResponse(
    status_code=413, content={"detail": "Request body exceeds maximum allowed size"}
)


class RequestBodyLimitMiddleware:
    """Enforce a maximum HTTP request body size before multipart or JSON parsing.

    Two-phase enforcement:
    1. Fast path: reject via Content-Length header before the body is read.
    2. Streaming guard: for chunked/streaming requests, track bytes received
       and return a 413 response in-band by intercepting the outgoing ``send``
       so the middleware itself writes the error response rather than propagating
       an exception through Starlette's internals.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Phase 1 — Content-Length fast reject
        for name, value in scope.get("headers", []):
            if name.lower() == b"content-length":
                try:
                    content_length = int(value.decode("ascii"))
                except (UnicodeDecodeError, ValueError):
                    response = JSONResponse(
                        status_code=400,
                        content={"detail": "Invalid Content-Length header"},
                    )
                    await response(scope, receive, send)
                    return

                if content_length > self.max_bytes:
                    await _TOO_LARGE_RESPONSE(scope, receive, send)
                    return
                break

        # Phase 2 — streaming guard: once limit is crossed, suppress further body
        # chunks and intercept the application's response to write 413 instead.
        state = {"bytes_received": 0, "too_large": False, "response_started": False}

        async def limited_receive() -> Message:
            message = await receive()
            if message["type"] == "http.request" and not state["too_large"]:
                state["bytes_received"] += len(message.get("body", b""))
                if state["bytes_received"] > self.max_bytes:
                    state["too_large"] = True
                    # Return empty terminal chunk so app-layer parsers finish quickly
                    return {"type": "http.request", "body": b"", "more_body": False}
            return message

        async def guarded_send(message: Message) -> None:
            if state["too_large"] and not state["response_started"]:
                if message.get("type") == "http.response.start":
                    state["response_started"] = True
                    await _TOO_LARGE_RESPONSE(scope, receive, send)
                # Discard any further sends from the now-superseded app response
                return
            await send(message)

        await self.app(scope, limited_receive, guarded_send)
