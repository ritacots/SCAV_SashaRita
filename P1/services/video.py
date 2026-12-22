"""HTTP client for MP4 operations in the FFmpeg container."""
import httpx
from fastapi import UploadFile

from services.ffmpeg import request_ffmpeg


async def process_video(
    operation: str, file: UploadFile | None, options: dict, *, timeout=75,
) -> bytes:
    # file=None (/hls works on saved files): only the form fields are sent
    files = None
    if file is not None:
        files = {"file": ("input.mp4", file.file, "video/mp4")}
    response: httpx.Response = await request_ffmpeg(
        "POST", f"/video/{operation}", timeout=timeout,
        files=files, data=options,
        errors=dict.fromkeys(
            (400, 413, 504), "FFmpeg could not process the video",
        ),
        timeout_detail="Video processing timed out",
    )
    return response.content


async def get_encoders(*, timeout=15) -> dict:
    """Ask the FFmpeg container which video encoders it has."""
    response = await request_ffmpeg(
        "GET", "/video/encoders", timeout=timeout, errors={},
    )
    return response.json()
