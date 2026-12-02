import os

import httpx
from fastapi import HTTPException, UploadFile

FFMPEG_URL = os.environ.get("FFMPEG_URL", "http://ffmpeg:8001")


async def process_image(
    operation: str,
    file: UploadFile,
    options: dict[str, str],
    *,
    timeout: float = 25,
) -> bytes:
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{FFMPEG_URL}/{operation}",
                files={
                    "file": ("input", await file.read(), "application/octet-stream"),
                },
                data=options,
            )
    except httpx.TimeoutException as error:
        raise HTTPException(504, "FFmpeg service timed out") from error
    except httpx.RequestError as error:
        raise HTTPException(502, "Cannot reach FFmpeg service") from error

    if response.status_code == 400:
        raise HTTPException(400, "FFmpeg could not process the image")
    if response.status_code == 504:
        raise HTTPException(504, "FFmpeg service timed out")
    if not response.is_success:
        raise HTTPException(502, "FFmpeg service returned an error")

    return response.content