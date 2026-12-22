"""Background video jobs with progress, for the web page (P2 ex 6).

POST /video/jobs sends the upload to the FFmpeg service, which starts
the job and answers at once with a job_id. GET /video/jobs/<job_id>
reads the files the FFmpeg service writes in the shared volume
(MEDIA_DIR/jobs/<job_id>/status.json and progress.txt, see
ffmpeg/jobs.py) and answers with the state and the real percentage.

The upload limits (32 MB, 2 video operations at a time) also cover the
jobs: "/video/jobs" is in VIDEO_ROUTES, and running_jobs() makes a
running job keep its slot after its request has ended.
"""
import json
import time
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi import Path as PathParam

from app import video
from app.video import JOB_ID_PATTERN, hls_urls, ladder_urls
from services.video import process_video

router = APIRouter(prefix="/video/jobs", tags=["jobs"])

# Seconds to wait for the FFmpeg service to save and check the upload
# (a 32 MB file is copied and probed in about 1 s)
JOB_START_TIMEOUT = 60
# FFmpeg writes progress.txt about twice a second while it encodes. If
# nothing changes for this long, FFmpeg or its container stopped.
STALE_SECONDS = 60
# A job never runs longer than the FFmpeg timeout of its encode (300 s)
# plus the HLS packaging of a ladder (at most 3 runs of 30 s for each of
# the 4 versions = 360 s). After that it is reported as failed.
JOB_DEADLINE = 300 + 360
# Jobs started by this API that may still be running. They use one of
# the 2 video slots until they end (see running_jobs).
RUNNING_JOBS = set()


def read_progress(path: Path) -> dict:
    """Return the last out_time_us and speed that FFmpeg wrote.

    "-progress" adds a block of "key=value" lines about twice a second,
    for example "out_time_us=3000000", "speed=8.83x" and
    "progress=continue" ("end" in the last block). Only the end of the
    file is read: the last complete block is there.
    """
    values = {}
    try:
        with path.open("rb") as file:
            file.seek(0, 2)
            file.seek(max(0, file.tell() - 4096))
            text = file.read().decode("ascii", errors="ignore")
    except FileNotFoundError:
        return values
    for line in text.splitlines():
        key, _, value = line.partition("=")
        # out_time_us is "N/A" before the first frame is written
        if key == "out_time_us" and value.strip().isdigit():
            values["seconds"] = int(value) / 1_000_000
        elif key == "speed" and value.strip().endswith("x"):
            values["speed"] = value.strip()
    return values


def check_job_deadline(status: dict, job_dir: Path, now: float):
    """Mark jobs failed if their progress has stopped or time ran out."""
    if status["state"] != "running":
        return
    changes = [(job_dir / "status.json").stat().st_mtime]
    progress_file = job_dir / "progress.txt"
    if progress_file.exists():
        changes.append(progress_file.stat().st_mtime)
    if now - max(changes) > STALE_SECONDS:
        status["state"] = "failed"
        status["error"] = "FFmpeg stopped sending progress"
    elif now - status["started"] > JOB_DEADLINE:
        status["state"] = "failed"
        status["error"] = "The job took too long"


def job_percent(status: dict, progress: dict) -> float | None:
    """Report 100% only after encoding or while packaging HLS."""
    if status["state"] == "done" or status["stage"] == "packaging":
        return 100.0
    if status["duration"] and "seconds" in progress:
        ratio = progress["seconds"] / status["duration"]
        # Cap at 99.9% until the encode completes.
        return round(min(max(ratio, 0), 0.999) * 100, 1)
    return None


def job_status(job_id: str) -> dict:
    """Return the state of a job, built from the files of its folder.

    A job whose status.json still says "running" is reported as failed
    when FFmpeg stopped writing progress (STALE_SECONDS) or when it is
    older than JOB_DEADLINE, so the page never waits forever (for
    example if the FFmpeg container was restarted during the job).
    """
    job_dir = Path(video.MEDIA_DIR) / "jobs" / job_id
    try:
        status = json.loads((job_dir / "status.json").read_text())
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(404, "Job not found") from error

    now = time.time()
    progress_file = job_dir / "progress.txt"
    progress = read_progress(progress_file)
    check_job_deadline(status, job_dir, now)
    percent = job_percent(status, progress)

    result = status["result"]
    if status["state"] == "done" and result is not None:
        if status["operation"] == "convert":
            result["url"] = f"/media/{result.pop('path')}"
        else:
            ladder_urls(result)
            hls_urls(result["hls"])

    return {
        "job_id": status["job_id"],
        "operation": status["operation"],
        "codec": status["codec"],
        "bitrate": status["bitrate"],
        "state": status["state"],
        "stage": status["stage"] if status["state"] == "running"
        else status["state"],
        "percent": percent,
        "encoded_seconds": progress.get("seconds"),
        "duration": status["duration"],
        "speed": progress.get("speed"),
        "elapsed": round((status["finished"] or now) - status["started"], 1),
        "error": status["error"],
        "result": result if status["state"] == "done" else None,
    }


def running_jobs() -> int:
    """Count the jobs started here that are still running.

    Used by the upload limits of the video routes (app/main.py): jobs
    that have ended (done, failed or stopped) are forgotten here.
    """
    for job_id in list(RUNNING_JOBS):
        try:
            state = job_status(job_id)["state"]
        except HTTPException:
            state = "failed"
        if state != "running":
            RUNNING_JOBS.discard(job_id)
    return len(RUNNING_JOBS)


@router.post("", status_code=202)
async def start_job(
    file: UploadFile = File(...),
    operation: Literal["convert", "ladder"] = Form(...),
    codec: Literal["vp8", "vp9", "h265", "av1"] | None = Form(
        None, description="convert only",
    ),
    bitrate: int | None = Form(
        None, ge=100, le=20000, description="convert only: video kbit/s",
    ),
):
    """Start a convert or ladder job in the background.

    convert: same output as /video/convert (codec and bitrate needed).
    ladder: same versions as /video/ladder, then the HLS of /video/hls.
    Answers 202 with the job_id; follow it with GET /video/jobs/<id>.
    A file that is not a video is refused here with a 400.
    """
    options = {"operation": operation}
    if operation == "convert":
        if codec is None or bitrate is None:
            raise HTTPException(422, "convert needs codec and bitrate")
        options |= {"codec": codec, "bitrate": bitrate}

    data = await process_video(
        "jobs", file, options, timeout=JOB_START_TIMEOUT,
    )
    job_id = json.loads(data)["job_id"]
    RUNNING_JOBS.add(job_id)
    return {"job_id": job_id, "status_url": f"/video/jobs/{job_id}"}


@router.get("/{job_id}")
def get_job(job_id: str = PathParam(..., pattern=JOB_ID_PATTERN)):
    """State, real FFmpeg progress (%) and, at the end, the result.

    state is "running", "done" or "failed" (with an error message).
    stage is "encoding" or, for a ladder, "packaging" (HLS).
    """
    return job_status(job_id)
