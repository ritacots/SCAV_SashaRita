"""Tests of the background jobs and the web page (P2 exercise 6)."""
import json
import os
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app import jobs, video
from app.main import app
from services import video as services_video

JOB_ID = "0123456789abcdef0123456789abcdef"
OTHER_ID = "fedcba9876543210fedcba9876543210"


@pytest.fixture(autouse=True)
def no_running_jobs():
    """Every test starts and ends without running jobs."""
    jobs.RUNNING_JOBS.clear()
    yield
    jobs.RUNNING_JOBS.clear()


def write_job(tmp_path, job_id=JOB_ID, progress=None, **changes):
    """Write MEDIA_DIR/jobs/<job_id>/status.json (and progress.txt) as
    the FFmpeg service does, in a temporary MEDIA_DIR."""
    status = {
        "job_id": job_id, "operation": "convert", "codec": "vp9",
        "bitrate": 1500, "state": "running", "stage": "encoding",
        "duration": 20.0, "started": time.time() - 5, "finished": None,
        "result": None, "error": None,
    }
    status.update(changes)
    job_dir = tmp_path / "jobs" / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    (job_dir / "status.json").write_text(json.dumps(status))
    if progress is not None:
        (job_dir / "progress.txt").write_text(progress)
    return job_dir


def progress_block(seconds, speed="2.50x", end=False):
    """One block of "ffmpeg -progress" output."""
    micro = "N/A" if seconds is None else str(int(seconds * 1_000_000))
    return (
        f"frame=1\nout_time_us={micro}\nout_time_ms={micro}\n"
        f"speed={speed}\nprogress={'end' if end else 'continue'}\n"
    )


def get_status(monkeypatch, tmp_path, job_id=JOB_ID):
    monkeypatch.setattr(video, "MEDIA_DIR", str(tmp_path))
    with TestClient(app) as client:
        return client.get(f"/video/jobs/{job_id}")


# ---------- the page ----------

def test_gui_page():
    with TestClient(app) as client:
        response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    page = response.text
    assert "Monster API" in page
    # The page uses the job routes and the same 32 MB limit as the API
    assert '"/video/jobs"' in page
    assert video.VIDEO_MAX_BYTES == 32 * 1024 * 1024
    assert "const MAX_BYTES = 32 * 1024 * 1024;" in page
    assert "embed=1" in page


def test_player_has_embed_mode():
    with TestClient(app) as client:
        page = client.get("/player").text
    assert 'params.get("embed") === "1"' in page


# ---------- POST /video/jobs ----------

@pytest.mark.parametrize(
    "data, options",
    [
        ({"operation": "convert", "codec": "vp9", "bitrate": 1500},
         {"operation": "convert", "codec": "vp9", "bitrate": 1500}),
        # codec and bitrate are not sent for a ladder
        ({"operation": "ladder", "codec": "av1", "bitrate": 900},
         {"operation": "ladder"}),
    ],
)
def test_start_job(monkeypatch, data, options):
    async def process_video(operation, file, sent, *, timeout):
        assert operation == "jobs"
        assert await file.read() == b"sample video"
        assert sent == options
        assert timeout == jobs.JOB_START_TIMEOUT
        return json.dumps({"job_id": JOB_ID}).encode()

    monkeypatch.setattr(jobs, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/jobs",
            files={"file": ("clip.mkv", b"sample video", "video/mkv")},
            data=data,
        )
    assert response.status_code == 202
    assert response.json() == {
        "job_id": JOB_ID, "status_url": f"/video/jobs/{JOB_ID}",
    }
    assert jobs.RUNNING_JOBS == {JOB_ID}


@pytest.mark.parametrize(
    "data",
    [
        {},  # operation missing
        {"operation": "resize"},  # operation not offered
        {"operation": "convert", "bitrate": 1500},  # codec missing
        {"operation": "convert", "codec": "vp9"},  # bitrate missing
        {"operation": "convert", "codec": "h264", "bitrate": 1500},
        {"operation": "convert", "codec": "vp9", "bitrate": 99},
        {"operation": "convert", "codec": "vp9", "bitrate": 20001},
    ],
)
def test_start_job_rejects_invalid_options(monkeypatch, data):
    async def process_video(*args, **kwargs):
        raise AssertionError("FFmpeg must not be called")

    monkeypatch.setattr(jobs, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/jobs",
            files={"file": ("clip.mp4", b"sample video", "video/mp4")},
            data=data,
        )
    assert response.status_code == 422
    assert not jobs.RUNNING_JOBS


def test_start_job_requires_file():
    with TestClient(app) as client:
        response = client.post("/video/jobs", data={"operation": "ladder"})
    assert response.status_code == 422


def use_ffmpeg_transport(monkeypatch, handler):
    """Make services.video talk to a fake FFmpeg service."""
    real_client = httpx.AsyncClient

    def fake_client(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(services_video.httpx, "AsyncClient", fake_client)


def raise_connect_error(request):
    raise httpx.ConnectError("container is down")


@pytest.mark.parametrize(
    "handler, status",
    [
        # Not a video: the FFmpeg service refuses it before the job
        (lambda request: httpx.Response(400), 400),
        (raise_connect_error, 502),
    ],
)
def test_start_job_errors(monkeypatch, handler, status):
    use_ffmpeg_transport(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.post(
            "/video/jobs",
            files={"file": ("notes.txt", b"not a video", "text/plain")},
            data={"operation": "ladder"},
        )
    assert response.status_code == status
    # No job was started, so no video slot is used
    assert not jobs.RUNNING_JOBS


def test_start_job_forwards_form(monkeypatch):
    def handler(request):
        assert request.url.path == "/video/jobs"
        body = request.content
        assert b'name="operation"\r\n\r\nconvert' in body
        assert b'name="codec"\r\n\r\nav1' in body
        assert b'name="bitrate"\r\n\r\n800' in body
        assert b"sample video" in body
        return httpx.Response(202, json={"job_id": JOB_ID})

    use_ffmpeg_transport(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.post(
            "/video/jobs",
            files={"file": ("clip.mp4", b"sample video", "video/mp4")},
            data={"operation": "convert", "codec": "av1", "bitrate": 800},
        )
    assert response.status_code == 202


def test_jobs_route_has_upload_limits():
    assert "/video/jobs" in video.VIDEO_ROUTES


# ---------- GET /video/jobs/<job_id> ----------

def test_job_status_running(monkeypatch, tmp_path):
    progress = progress_block(None) + progress_block(2) + progress_block(5)
    write_job(tmp_path, progress=progress)
    response = get_status(monkeypatch, tmp_path)
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "running"
    assert body["stage"] == "encoding"
    # 5 s of a 20 s video encoded
    assert body["percent"] == 25.0
    assert body["encoded_seconds"] == 5.0
    assert body["speed"] == "2.50x"
    assert body["result"] is None
    assert 4 <= body["elapsed"] <= 7


def test_job_status_reads_only_the_end(monkeypatch, tmp_path):
    # A long progress file: the last block is the one that counts
    blocks = "".join(progress_block(i / 10) for i in range(150))
    write_job(tmp_path, progress=blocks + progress_block(15, "1.10x"))
    body = get_status(monkeypatch, tmp_path).json()
    assert body["percent"] == 75.0
    assert body["speed"] == "1.10x"


@pytest.mark.parametrize(
    "progress, changes, percent",
    [
        (None, {}, None),  # FFmpeg has not written anything yet
        (progress_block(None), {}, None),  # no frame encoded yet
        (progress_block(5), {"duration": None}, None),  # duration unknown
        # Never 100% before the job says it is done
        (progress_block(20, end=True), {}, 99.9),
        (progress_block(20, end=True), {"stage": "packaging"}, 100.0),
    ],
)
def test_job_status_percent(monkeypatch, tmp_path, progress, changes,
                            percent):
    write_job(tmp_path, progress=progress, **changes)
    assert get_status(monkeypatch, tmp_path).json()["percent"] == percent


def test_job_status_done_convert(monkeypatch, tmp_path):
    result = {
        "codec": "vp9", "audio_codecs": ["opus"], "container": "webm",
        "width": 1920, "height": 1080, "duration": 20.0, "size": 5000000,
        "bitrate": 2000, "path": f"jobs/{JOB_ID}/converted_vp9.webm",
    }
    write_job(
        tmp_path, progress=progress_block(20, end=True), state="done",
        stage="done", finished=time.time(), result=result,
    )
    body = get_status(monkeypatch, tmp_path).json()
    assert body["state"] == "done"
    assert body["percent"] == 100.0
    assert body["result"]["url"] == (
        f"/media/jobs/{JOB_ID}/converted_vp9.webm"
    )
    assert "path" not in body["result"]
    assert body["result"]["width"] == 1920


def test_job_status_done_ladder(monkeypatch, tmp_path):
    result = {
        "job_id": JOB_ID,
        "renditions": [{"name": "720p", "width": 1280, "height": 720,
                        "bitrate": 2800, "size": 1000,
                        "path": f"ladder/{JOB_ID}/720p.mp4"}],
        "hls": {"job_id": JOB_ID, "master": f"ladder/{JOB_ID}/master.m3u8",
                "variants": [{"name": "720p", "bandwidth": 3400000,
                              "segments": 10, "duration": 20.0,
                              "playlist": f"ladder/{JOB_ID}/720p.m3u8"}]},
    }
    write_job(
        tmp_path, operation="ladder", codec=None, bitrate=None,
        state="done", stage="done", finished=time.time(), result=result,
    )
    body = get_status(monkeypatch, tmp_path).json()
    ladder = body["result"]
    assert ladder["renditions"][0]["url"] == f"/media/ladder/{JOB_ID}/720p.mp4"
    assert ladder["hls"]["master_url"] == (
        f"/media/ladder/{JOB_ID}/master.m3u8"
    )
    assert ladder["hls"]["variants"][0]["url"] == (
        f"/media/ladder/{JOB_ID}/720p.m3u8"
    )
    assert ladder["hls"]["player_url"] == f"/player?job={JOB_ID}"


def test_job_status_failed(monkeypatch, tmp_path):
    write_job(
        tmp_path, progress=progress_block(8), state="failed",
        stage="failed", finished=time.time(),
        error="Invalid video or unsupported format",
    )
    body = get_status(monkeypatch, tmp_path).json()
    assert body["state"] == "failed"
    assert body["stage"] == "failed"
    assert body["error"] == "Invalid video or unsupported format"
    assert body["result"] is None


def test_job_without_progress_for_too_long_fails(monkeypatch, tmp_path):
    # status.json says "running", but FFmpeg wrote nothing for 61 s (for
    # example, the FFmpeg container was restarted during the job)
    job_dir = write_job(tmp_path, progress=progress_block(10))
    old = time.time() - jobs.STALE_SECONDS - 1
    for name in ("status.json", "progress.txt"):
        os.utime(job_dir / name, (old, old))
    body = get_status(monkeypatch, tmp_path).json()
    assert body["state"] == "failed"
    assert body["error"] == "FFmpeg stopped sending progress"


def test_job_after_deadline_fails(monkeypatch, tmp_path):
    write_job(
        tmp_path, progress=progress_block(10),
        started=time.time() - jobs.JOB_DEADLINE - 1,
    )
    body = get_status(monkeypatch, tmp_path).json()
    assert body["state"] == "failed"
    assert body["error"] == "The job took too long"


def test_unknown_job(monkeypatch, tmp_path):
    response = get_status(monkeypatch, tmp_path)
    assert response.status_code == 404
    assert response.json() == {"detail": "Job not found"}


@pytest.mark.parametrize(
    "job_id", ["abc123", JOB_ID.upper(), JOB_ID + "0", "..%2F..%2Fetc"],
)
def test_job_status_rejects_invalid_id(monkeypatch, tmp_path, job_id):
    response = get_status(monkeypatch, tmp_path, job_id)
    assert response.status_code in (404, 422)
    if "%2F" not in job_id:
        assert response.status_code == 422


# ---------- the 2 video slots ----------

def test_running_jobs_forgets_ended_jobs(monkeypatch, tmp_path):
    monkeypatch.setattr(video, "MEDIA_DIR", str(tmp_path))
    write_job(tmp_path, JOB_ID, progress=progress_block(5))
    write_job(tmp_path, OTHER_ID, state="done", stage="done",
              finished=time.time())
    jobs.RUNNING_JOBS.update({JOB_ID, OTHER_ID, "f" * 32})
    # OTHER_ID is done and "fff..." has no folder: only JOB_ID is running
    assert jobs.running_jobs() == 1
    assert jobs.RUNNING_JOBS == {JOB_ID}


@pytest.mark.parametrize("running, status", [(1, 200), (2, 503)])
def test_running_jobs_use_video_slots(monkeypatch, tmp_path, running,
                                      status):
    monkeypatch.setattr(video, "MEDIA_DIR", str(tmp_path))
    for job_id in [JOB_ID, OTHER_ID][:running]:
        write_job(tmp_path, job_id, progress=progress_block(5))
        jobs.RUNNING_JOBS.add(job_id)

    async def process_video(operation, file, options, *, timeout):
        return b"converted video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/convert",
            files={"file": ("clip.mp4", b"sample video", "video/mp4")},
            data={"codec": "vp9", "bitrate": 1500},
        )
    # 2 running jobs fill the 2 video slots, also for synchronous routes
    assert response.status_code == status
    if status == 503:
        assert response.json() == {"detail": "Video processing is busy"}
        assert response.headers["retry-after"] == "1"


def test_media_serves_webm(monkeypatch, tmp_path):
    job_dir = write_job(tmp_path)
    (job_dir / "converted_vp9.webm").write_bytes(b"webm")
    media = next(r for r in app.routes if getattr(r, "name", "") == "media")
    monkeypatch.setattr(media.app, "all_directories", [str(tmp_path)])
    with TestClient(app) as client:
        response = client.get(f"/media/jobs/{JOB_ID}/converted_vp9.webm")
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/webm"
