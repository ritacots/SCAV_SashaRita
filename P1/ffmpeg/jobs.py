"""Background video jobs of the internal FFmpeg service (P2 ex 6).

POST /video/jobs saves the upload, checks that it is a video and starts
the work in a thread, so it answers at once with a job_id. The thread
writes everything the API needs in MEDIA_DIR/jobs/<job_id>/:
- status.json: operation, state (running, done or failed), stage,
  input duration, start and end time, result or error message.
- progress.txt: written by FFmpeg itself with "-progress" (see
  run_ffmpeg). The API reads out_time_us from it to show a percentage.
The API reads these files from the shared volume to answer
GET /video/jobs/<job_id>, so it does not need to call this service.

The commands are the same as /video/convert and /video/ladder + /hls:
we call their helpers, not copies of them.
"""
import json
import shutil
import threading
import time
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from video import (
    CONVERT_TIMEOUT, MEDIA_DIR, convert_options, encode_args, hls_video,
    make_ladder, probe_path, run_ffmpeg,
)

router = APIRouter(prefix="/video")

JOBS_DIR = MEDIA_DIR / "jobs"
# Formats ffprobe uses for single images ("png_pipe", "jpeg_pipe", ...,
# and "image2"). An image has a "video" stream, but it is not a video.
IMAGE_FORMAT_SUFFIX = "_pipe"


def write_status(job_dir: Path, status: dict):
    """Save status.json; a temporary name first, so the API never
    reads a half-written file (replace() is atomic)."""
    temporary = job_dir / "status.json.tmp"
    temporary.write_text(json.dumps(status))
    temporary.replace(job_dir / "status.json")


def check_video(source: Path) -> float | None:
    """Return the duration in seconds of a video file, or answer 400.

    The duration is what the API divides out_time by to get the
    percentage. It is None if the container does not say it.
    """
    metadata = probe_path(source, input_format=None)
    streams = metadata.get("streams", [])
    video = next(
        (s for s in streams if s.get("codec_type") == "video"
         and not s.get("disposition", {}).get("attached_pic")),
        None,
    )
    format_name = metadata.get("format", {}).get("format_name", "")
    if (video is None or format_name == "image2"
            or format_name.endswith(IMAGE_FORMAT_SUFFIX)):
        raise HTTPException(400, "No video stream found")
    duration = metadata.get("format", {}).get("duration")
    if duration in (None, "N/A"):
        return None
    return float(duration)


def convert_job(
    source: Path, job_dir: Path, codec: str, bitrate: int,
) -> dict:
    """Run the /convert command, save the file in the job folder and
    return what the page shows: codec, resolution, duration and size.
    """
    options = convert_options(codec, bitrate)
    output = job_dir / f"converted_{codec}.{options['container']}"
    run_ffmpeg(
        encode_args(source, output, "yuv420p", **options),
        CONVERT_TIMEOUT,
        job_dir / "progress.txt",
    )
    metadata = probe_path(output, input_format=None)
    video = next(
        s for s in metadata["streams"] if s["codec_type"] == "video"
    )
    audio = [
        s.get("codec_name") for s in metadata["streams"]
        if s["codec_type"] == "audio"
    ]
    duration = float(metadata["format"]["duration"])
    size = output.stat().st_size
    return {
        "codec": video.get("codec_name"),
        "audio_codecs": audio,
        "container": options["container"],
        "width": video.get("width"),
        "height": video.get("height"),
        "duration": round(duration, 3),
        "size": size,
        # Whole file (video + audio), in kbit/s
        "bitrate": round(8 * size / duration / 1000),
        # Relative to MEDIA_DIR: the API turns it into a /media URL
        "path": f"jobs/{job_dir.name}/{output.name}",
    }


def run_job(job_dir: Path, temporary, source: Path, status: dict):
    """Do the work of one job in a thread and save how it ended.

    Every error ends as state "failed" with a message, so the page never
    waits for a job that is not running any more. run_ffmpeg() raises
    HTTPException (400 FFmpeg error, 504 timeout); anything else is an
    unexpected error.
    """
    try:
        if status["operation"] == "convert":
            status["result"] = convert_job(
                source, job_dir, status["codec"], status["bitrate"],
            )
        else:
            # Same job_id for the ladder folder, so /player?job=<id>
            # and /video/hls work with it
            ladder = make_ladder(
                source, status["job_id"], job_dir / "progress.txt",
            )
            status["stage"] = "packaging"
            write_status(job_dir, status)
            ladder["hls"] = hls_video(status["job_id"])
            status["result"] = ladder
        status["state"] = "done"
    except HTTPException as error:
        status["state"] = "failed"
        status["error"] = error.detail
    except Exception:  # noqa: BLE001 - the job must always end
        status["state"] = "failed"
        status["error"] = "Unexpected error in the FFmpeg service"
    finally:
        temporary.cleanup()
        status["stage"] = status["state"]
        status["finished"] = time.time()
        write_status(job_dir, status)


@router.post("/jobs", status_code=202)
def start_job(
    file: UploadFile = File(...),
    operation: Literal["convert", "ladder"] = Form(...),
    codec: Literal["vp8", "vp9", "h265", "av1"] | None = Form(None),
    bitrate: int | None = Form(None, ge=100, le=20000),
):
    """Save the upload, check it and start the job in the background.

    The upload is copied to a TemporaryDirectory that the thread deletes
    when it ends (the request closes the upload before that). The
    uploaded filename is never used in a path.
    """
    if operation == "convert" and (codec is None or bitrate is None):
        raise HTTPException(422, "convert needs codec and bitrate")

    temporary = TemporaryDirectory()
    source = Path(temporary.name) / "input"
    try:
        # Stream the upload to disk: 1080p clips are too big for memory
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)
        # A file that is not a video is refused now, before the job
        duration = check_video(source)
    except Exception:
        temporary.cleanup()
        raise

    job_id = uuid.uuid4().hex
    job_dir = JOBS_DIR / job_id
    job_dir.mkdir(parents=True)
    status = {
        "job_id": job_id,
        "operation": operation,
        "codec": codec,
        "bitrate": bitrate,
        "state": "running",
        "stage": "encoding",
        "duration": duration,
        "started": time.time(),
        "finished": None,
        "result": None,
        "error": None,
    }
    write_status(job_dir, status)
    # daemon=True: a stopping service does not wait for the thread. The
    # API then sees that progress stopped and reports the job as failed.
    threading.Thread(
        target=run_job, args=(job_dir, temporary, source, status),
        daemon=True,
    ).start()
    return {"job_id": job_id}
