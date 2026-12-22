"""Public video endpoints for S2."""
import json
import os
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from services.video import get_encoders, process_video

router = APIRouter(prefix="/video")
VIDEO_ROUTES = {
    "/video/resize", "/video/chroma", "/video/info", "/video/tracks", "/video/motion",
    "/video/histogram", "/video/gop", "/video/convert", "/video/ladder",
    "/video/hls", "/video/jobs", "/video/thumbnail",
}
# Output container of each /convert codec
CONVERT_CONTAINERS = {
    "vp8": "webm", "vp9": "webm", "h265": "mp4", "av1": "mp4",
}
# Seconds to wait for the FFmpeg service (it has its own, lower limit)
CONVERT_TIMEOUT = 320
# The FFmpeg service stops the ladder after 300 s
LADDER_TIMEOUT = 320
# Shared "media" volume, mounted read-only here and served at /media
MEDIA_DIR = os.environ.get("MEDIA_DIR", "/data")
# The FFmpeg service makes up to 3 runs of at most 30 s per version
# (4 versions), so it always answers before this limit
HLS_TIMEOUT = 400
# A job id is what /ladder returns: 32 lowercase hex digits (uuid4).
# Anything else ("../..", "/etc") is rejected with a 422.
JOB_ID_PATTERN = r"^[0-9a-f]{32}$"
VIDEO_MAX_BYTES = 32 * 1024 * 1024
PACKAGE_MAX_BYTES = 160 * 1024 * 1024


@router.post("/resize", response_class=Response)
async def resize_video(
    file: UploadFile = File(...),
    width: int = Form(..., ge=2, le=1920, multiple_of=2),
    height: int = Form(..., ge=2, le=1080, multiple_of=2),
):
    """Resize an MP4 to the requested even dimensions."""
    data = await process_video("resize", file, {"width": width, "height": height})
    return Response(
        data,
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="resized.mp4"'},
    )


@router.post("/chroma", response_class=Response)
async def chroma_video(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form("4:2:0"),
):
    """Convert the chroma sampling of an MP4."""
    data = await process_video("chroma", file, {"mode": mode})
    filename = f"chroma_{mode.replace(':', '')}.mp4"
    return Response(
        data,
        media_type="video/mp4",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/info")
async def video_info(file: UploadFile = File(...)):
    """Return video metadata as JSON."""
    data = await process_video("info", file, {})
    return json.loads(data)


@router.post("/thumbnail", response_class=Response)
async def video_thumbnail(
    file: UploadFile = File(...),
    timestamp: float = Form(..., ge=0, allow_inf_nan=False),
):
    """Return one JPEG frame at a timestamp in seconds."""
    data = await process_video(
        "thumbnail", file, {"timestamp": timestamp}, timeout=65,
    )
    return Response(
        data,
        media_type="image/jpeg",
        headers={
            "Content-Disposition": 'attachment; filename="thumbnail.jpg"'
        },
    )


@router.post("/tracks")
async def video_tracks(file: UploadFile = File(...)):
    """Return the number, type and codec of the MP4 tracks."""
    data = await process_video("tracks", file, {})
    return json.loads(data)


@router.post("/motion", response_class=Response)
async def motion_video(file: UploadFile = File(...)):
    """Return the video with the macroblock grid and motion vectors drawn on it."""
    data = await process_video("motion", file, {})
    return Response(
        data,
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="motion_vectors.mp4"'},
    )


@router.post("/gop")
async def video_gop(file: UploadFile = File(...)):
    """Return the I/P/B frame sequence and the size of each frame as JSON."""
    data = await process_video("gop", file, {})
    return json.loads(data)


@router.post("/histogram", response_class=Response)
async def histogram_video(file: UploadFile = File(...)):
    """Return a video showing the Y, U and V histograms of each frame."""
    data = await process_video("histogram", file, {})
    return Response(
        data,
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="yuv_histogram.mp4"'},
    )


@router.post("/convert", response_class=Response)
async def convert_video(
    file: UploadFile = File(...),
    codec: Literal["vp8", "vp9", "h265", "av1"] = Form(...),
    bitrate: int = Form(..., ge=100, le=20000, description="Video kbit/s"),
):
    """Convert any video to VP8/VP9 (WebM) or H.265/AV1 (MP4)."""
    data = await process_video(
        "convert", file, {"codec": codec, "bitrate": bitrate},
        timeout=CONVERT_TIMEOUT,
    )
    container = CONVERT_CONTAINERS[codec]
    filename = f"converted_{codec}.{container}"
    return Response(
        data,
        media_type=f"video/{container}",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/ladder")
async def ladder_video(file: UploadFile = File(...)):
    """Create 1080p, 720p, 480p and 360p H.264 + AAC versions (MP4).

    Versions taller than the source are skipped. The FFmpeg service
    saves them in the shared volume and returns their paths; we turn
    each path into a URL under /media, where the browser can play it.
    """
    data = await process_video("ladder", file, {}, timeout=LADDER_TIMEOUT)
    return ladder_urls(json.loads(data))


def ladder_urls(result: dict) -> dict:
    """Replace the path of each ladder version by its /media URL.

    Shared by /ladder and the background jobs (app/jobs.py).
    """
    for rendition in result["renditions"]:
        rendition["url"] = f"/media/{rendition.pop('path')}"
    return result


def hls_urls(result: dict) -> dict:
    """Replace the playlist paths of an /hls result by /media URLs and
    add the link to the web player. Shared by /hls and the jobs."""
    result["master_url"] = f"/media/{result.pop('master')}"
    for variant in result["variants"]:
        variant["url"] = f"/media/{variant.pop('playlist')}"
    result["player_url"] = f"/player?job={result['job_id']}"
    return result


@router.post("/hls")
async def hls_video(
    job_id: str = Form(
        ..., pattern=JOB_ID_PATTERN, description="job_id from /video/ladder",
    ),
):
    """Package the versions of a ladder as HLS (2 s segments, no encoding).

    The playlists and segments are saved next to the MP4 files and
    served at /media. Returns the URL of the master playlist, the values
    written in it for each version and a link to the web player.
    """
    # The volume is mounted here too (read-only), so a missing job is a
    # 404 without calling the FFmpeg service
    job_dir = Path(MEDIA_DIR) / "ladder" / job_id
    if not job_dir.is_dir() or not any(job_dir.glob("*p.mp4")):
        raise HTTPException(404, "Ladder job not found")

    data = await process_video(
        "hls", None, {"job_id": job_id}, timeout=HLS_TIMEOUT
    )
    return hls_urls(json.loads(data))


@router.get("/encoders")
async def video_encoders():
    """Return which of VP8, VP9, H.265 and AV1 FFmpeg can encode.

    There is no upload, so this route is not in VIDEO_ROUTES (the upload
    limits only check POST requests anyway).
    """
    return await get_encoders()


@router.post("/package", response_class=Response)
async def package_video(
    file: UploadFile = File(...),
    start: float = Form(30, ge=0, le=3600),
):
    """Create a 20-second MP4 with AAC mono, MP3 stereo and AC3 audio."""
    data = await process_video("package", file, {"start": start}, timeout=100)
    return Response(
        data,
        media_type="video/mp4",
        headers={"Content-Disposition": 'attachment; filename="bbb_20s.mp4"'},
    )
