"""HTTP client for MP4 operations in the FFmpeg container."""
import httpx
from fastapi import HTTPException, UploadFile

from services.ffmpeg import FFMPEG_URL


async def process_video(
    operation: str, file: UploadFile | None, options: dict, *, timeout=75,
) -> bytes:
    # file=None (/hls works on saved files): only the form fields are sent
    files = None
    if file is not None:
        files = {"file": ("input.mp4", file.file, "video/mp4")}
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{FFMPEG_URL}/video/{operation}",
                files=files,
                data=options,
            )
    except httpx.TimeoutException as error:
        raise HTTPException(504, "Video processing timed out") from error
    except httpx.RequestError as error:
        raise HTTPException(502, "Cannot reach FFmpeg service") from error

    if response.status_code in (400, 413, 504):
        raise HTTPException(response.status_code, "FFmpeg could not process the video")
    if not response.is_success:
        raise HTTPException(502, "FFmpeg service returned an error")

    return response.content


async def get_encoders(*, timeout=15) -> dict:
    """Ask the FFmpeg container which video encoders it has.

    This is a GET with no upload, so it does not use process_video.
    """
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(f"{FFMPEG_URL}/video/encoders")
    except httpx.TimeoutException as error:
        raise HTTPException(504, "FFmpeg service timed out") from error
    except httpx.RequestError as error:
        # Container stopped, restarting or not resolvable by name
        raise HTTPException(502, "Cannot reach FFmpeg service") from error

    if not response.is_success:
        raise HTTPException(502, "FFmpeg service returned an error")
    return response.json()
