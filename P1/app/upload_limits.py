from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse


IMAGE_ROUTES = {"/image/resize", "/image/chroma", "/jpeg/encode", "/battle"}


class UploadLimits:
    """Bound the request body and the number of active image requests."""

    def __init__(self, app, *, max_bytes=8 * 1024 * 1024, max_active=4):
        self.app = app
        self.max_bytes = max_bytes
        self.max_active = max_active
        self.active = 0

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"] not in IMAGE_ROUTES
        ):
            await self.app(scope, receive, send)
            return

        headers = dict(scope["headers"])
        length = headers.get(b"content-length", b"")
        if length.isdigit() and int(length) > self.max_bytes:
            response = JSONResponse({"detail": "Upload is too large"}, status_code=413)
            await response(scope, receive, send)
            return

        if self.active >= self.max_active:
            response = JSONResponse(
                {"detail": "Image processing is busy"},
                status_code=503,
                headers={"Retry-After": "1"},
            )
            await response(scope, receive, send)
            return

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise HTTPException(413, "Upload is too large")
            return message

        self.active += 1
        try:
            await self.app(scope, limited_receive, send)
        finally:
            self.active -= 1
