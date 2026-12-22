import os

import httpx
from fastapi import HTTPException

FFMPEG_URL = os.environ.get("FFMPEG_URL", "http://ffmpeg:8001")


async def request_ffmpeg(
    method: str, path: str, *, timeout: float,
    errors: dict[int, str], timeout_detail: str = "FFmpeg service timed out",
    **kwargs,
) -> httpx.Response:
    """Send a request with the shared connection and HTTP error handling."""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.request(
                method, f"{FFMPEG_URL}{path}", **kwargs,
            )
    except httpx.TimeoutException as error:
        raise HTTPException(504, timeout_detail) from error
    except httpx.RequestError as error:
        raise HTTPException(502, "Cannot reach FFmpeg service") from error

    if response.status_code in errors:
        raise HTTPException(response.status_code, errors[response.status_code])
    if not response.is_success:
        raise HTTPException(502, "FFmpeg service returned an error")
    return response


async def process_image(
    operation: str,
    image_data: bytes,
    options: dict[str, str],
    *,
    timeout: float = 25,
) -> bytes:
    response = await request_ffmpeg(
        "POST", f"/{operation}", timeout=timeout,
        files={"file": ("input.png", image_data, "image/png")},
        data=options,
        errors={
            400: "FFmpeg could not process the image",
            504: "FFmpeg service timed out",
        },
    )
    return response.content
