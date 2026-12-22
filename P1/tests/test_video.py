from fastapi.testclient import TestClient
from fastapi import HTTPException
import pytest
import json

import httpx

from app.main import app
from app import video
from services import video as services_video


def test_video_thumbnail(monkeypatch):
    async def process_video(operation, file, options, *, timeout):
        assert operation == "thumbnail"
        assert await file.read() == b"sample video"
        assert options == {"timestamp": 5.0}
        assert timeout == 65
        return b"jpeg data"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"timestamp": 5},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert response.content == b"jpeg data"


@pytest.mark.parametrize("timestamp", ["-1", "nan", "inf", ""])
def test_video_thumbnail_rejects_invalid_timestamp(timestamp):
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"timestamp": timestamp},
        )
    assert response.status_code == 422


def test_video_thumbnail_requires_file():
    with TestClient(app) as client:
        response = client.post("/video/thumbnail", data={"timestamp": 5})
    assert response.status_code == 422


@pytest.mark.parametrize("timestamp", [5, 20, 21])
def test_video_thumbnail_returns_worker_error(monkeypatch, timestamp):
    async def process_video(operation, file, options, *, timeout):
        raise HTTPException(400, "FFmpeg could not process the video")

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/thumbnail",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"timestamp": timestamp},
        )
    assert response.status_code == 400


def test_video_resize(monkeypatch):
    async def process_video(operation, file, options):
        assert operation == "resize"
        assert await file.read() == b"sample video"
        assert options == {"width": 320, "height": 180}
        return b"resized video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/resize",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"width": 320, "height": 180},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"resized video"


def test_video_resize_rejects_odd_dimensions():
    with TestClient(app) as client:
        response = client.post(
            "/video/resize",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"width": 319, "height": 180},
        )
    assert response.status_code == 422


@pytest.mark.parametrize("mode", ["4:4:4", "4:2:2", "4:2:0"])
def test_video_chroma(monkeypatch, mode):
    async def process_video(operation, file, options):
        assert operation == "chroma"
        assert await file.read() == b"sample video"
        assert options == {"mode": mode}
        return b"converted video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/chroma",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"mode": mode},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"converted video"


def test_video_chroma_rejects_invalid_mode():
    with TestClient(app) as client:
        response = client.post(
            "/video/chroma",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"mode": "4:1:1"},
        )
    assert response.status_code == 422


def test_video_info(monkeypatch):
    metadata = {
        "codec": "h264",
        "resolution": {"width": 640, "height": 360},
        "bitrate": 600000,
        "fps": 24.0,
        "pixel_format": "yuv420p",
        "duration": 20.0,
    }

    async def process_video(operation, file, options):
        assert operation == "info"
        assert await file.read() == b"sample video"
        assert options == {}
        return json.dumps(metadata).encode()

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/info",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 200
    assert response.json() == metadata


def test_video_package(monkeypatch):
    async def process_video(operation, file, options, *, timeout):
        assert operation == "package"
        assert await file.read() == b"sample video"
        assert options == {"start": 30.0}
        assert timeout == 100
        return b"packaged video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/package",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"start": 30},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"packaged video"


def test_video_package_rejects_negative_start():
    with TestClient(app) as client:
        response = client.post(
            "/video/package",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data={"start": -1},
        )
    assert response.status_code == 422


def test_video_motion(monkeypatch):
    async def process_video(operation, file, options):
        assert operation == "motion"
        assert await file.read() == b"sample video"
        assert options == {}
        return b"motion video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/motion",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"motion video"


def test_video_histogram(monkeypatch):
    async def process_video(operation, file, options):
        assert operation == "histogram"
        assert await file.read() == b"sample video"
        assert options == {}
        return b"histogram video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/histogram",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == "video/mp4"
    assert response.content == b"histogram video"


def test_video_gop(monkeypatch):
    result = {
        "frame_count": 3,
        "total_size": 6000,
        "sequence": "IBP",
        "summary": {
            "I": {"count": 1, "average_size": 4000},
            "P": {"count": 1, "average_size": 1500},
            "B": {"count": 1, "average_size": 500},
        },
        "frames": [
            {"index": 0, "type": "I", "size": 4000},
            {"index": 1, "type": "B", "size": 500},
            {"index": 2, "type": "P", "size": 1500},
        ],
    }

    async def process_video(operation, file, options):
        assert operation == "gop"
        assert await file.read() == b"sample video"
        assert options == {}
        return json.dumps(result).encode()

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/gop",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 200
    assert response.json() == result


def test_video_tracks(monkeypatch):
    metadata = {
        "track_count": 4,
        "tracks": [
            {"index": 0, "type": "video", "codec": "h264"},
            {"index": 1, "type": "audio", "codec": "aac"},
            {"index": 2, "type": "audio", "codec": "mp3"},
            {"index": 3, "type": "audio", "codec": "ac3"},
        ],
    }

    async def process_video(operation, file, options):
        assert operation == "tracks"
        assert await file.read() == b"sample video"
        assert options == {}
        return json.dumps(metadata).encode()

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/tracks",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 200
    assert response.json() == metadata


ENCODERS = {
    "VP8": {"available": True, "encoders": ["libvpx"]},
    "VP9": {"available": True, "encoders": ["libvpx-vp9"]},
    "H.265": {"available": True, "encoders": ["libx265"]},
    "AV1": {"available": False, "encoders": []},
}


def test_video_encoders(monkeypatch):
    async def get_encoders():
        return ENCODERS

    monkeypatch.setattr(video, "get_encoders", get_encoders)
    with TestClient(app) as client:
        response = client.get("/video/encoders")
    assert response.status_code == 200
    assert response.json() == ENCODERS


def test_video_encoders_rejects_post():
    with TestClient(app) as client:
        response = client.post("/video/encoders")
    assert response.status_code == 405


def use_ffmpeg_transport(monkeypatch, handler):
    """Make services.video talk to a fake FFmpeg service."""
    real_client = httpx.AsyncClient

    def fake_client(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(services_video.httpx, "AsyncClient", fake_client)


def test_get_encoders_forwards_json(monkeypatch):
    def handler(request):
        assert request.method == "GET"
        assert request.url.path == "/video/encoders"
        return httpx.Response(200, json=ENCODERS)

    use_ffmpeg_transport(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.get("/video/encoders")
    assert response.status_code == 200
    assert response.json() == ENCODERS


@pytest.mark.parametrize(
    "error, status",
    [
        (httpx.ConnectError("container is down"), 502),
        (httpx.ReadTimeout("too slow"), 504),
    ],
)
def test_video_encoders_ffmpeg_unavailable(monkeypatch, error, status):
    def handler(request):
        raise error

    use_ffmpeg_transport(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.get("/video/encoders")
    assert response.status_code == status


def test_video_encoders_ffmpeg_error(monkeypatch):
    use_ffmpeg_transport(monkeypatch, lambda request: httpx.Response(500))
    with TestClient(app) as client:
        response = client.get("/video/encoders")
    assert response.status_code == 502
    assert response.json() == {"detail": "FFmpeg service returned an error"}


@pytest.mark.parametrize(
    "codec, media_type, extension",
    [
        ("vp8", "video/webm", "webm"),
        ("vp9", "video/webm", "webm"),
        ("h265", "video/mp4", "mp4"),
        ("av1", "video/mp4", "mp4"),
    ],
)
def test_video_convert(monkeypatch, codec, media_type, extension):
    async def process_video(operation, file, options, *, timeout):
        assert operation == "convert"
        assert await file.read() == b"sample video"
        assert options == {"codec": codec, "bitrate": 1500}
        assert timeout == video.CONVERT_TIMEOUT
        return b"converted video"

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/convert",
            files={"file": ("sample.mkv", b"sample video", "video/mkv")},
            data={"codec": codec, "bitrate": 1500},
        )
    assert response.status_code == 200
    assert response.headers["content-type"] == media_type
    assert response.headers["content-disposition"] == (
        f'attachment; filename="converted_{codec}.{extension}"'
    )
    assert response.content == b"converted video"


@pytest.mark.parametrize(
    "data",
    [
        {"codec": "h264", "bitrate": 1500},  # codec not offered
        {"codec": "av1", "bitrate": 99},  # bitrate too low
        {"codec": "av1", "bitrate": 20001},  # bitrate too high
        {"codec": "av1", "bitrate": "fast"},  # bitrate not a number
        {"bitrate": 1500},  # codec missing
        {"codec": "av1"},  # bitrate missing
    ],
)
def test_video_convert_rejects_invalid_options(data):
    with TestClient(app) as client:
        response = client.post(
            "/video/convert",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
            data=data,
        )
    assert response.status_code == 422


def test_video_convert_requires_file():
    with TestClient(app) as client:
        response = client.post(
            "/video/convert", data={"codec": "vp9", "bitrate": 1500}
        )
    assert response.status_code == 422


LADDER_RESULT = {
    "job_id": "abc123",
    "renditions": [
        {"name": "720p", "width": 1280, "height": 720, "bitrate": 2800,
         "size": 1000, "path": "ladder/abc123/720p.mp4"},
        {"name": "360p", "width": 640, "height": 360, "bitrate": 800,
         "size": 300, "path": "ladder/abc123/360p.mp4"},
    ],
}


def test_video_ladder(monkeypatch):
    async def process_video(operation, file, options, *, timeout):
        assert operation == "ladder"
        assert await file.read() == b"sample video"
        assert options == {}
        assert timeout == video.LADDER_TIMEOUT
        return json.dumps(LADDER_RESULT).encode()

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/ladder",
            files={"file": ("sample.webm", b"sample video", "video/webm")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"] == "abc123"
    # Each path becomes a /media URL and is not sent itself
    assert [r["url"] for r in body["renditions"]] == [
        "/media/ladder/abc123/720p.mp4",
        "/media/ladder/abc123/360p.mp4",
    ]
    assert all("path" not in r for r in body["renditions"])
    assert body["renditions"][0]["width"] == 1280


def test_video_ladder_requires_file():
    with TestClient(app) as client:
        response = client.post("/video/ladder")
    assert response.status_code == 422


def test_video_ladder_ffmpeg_error(monkeypatch):
    def handler(request):
        assert request.url.path == "/video/ladder"
        return httpx.Response(500)

    use_ffmpeg_transport(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.post(
            "/video/ladder",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 502


def test_video_ladder_has_upload_limits():
    assert "/video/ladder" in video.VIDEO_ROUTES


JOB_ID = "0123456789abcdef0123456789abcdef"
HLS_RESULT = {
    "job_id": JOB_ID,
    "master": f"ladder/{JOB_ID}/master.m3u8",
    "variants": [
        {"name": "720p", "bandwidth": 3400000,
         "average_bandwidth": 2800000, "resolution": "1280x720",
         "codecs": "avc1.64001f,mp4a.40.2", "frame_rate": 24.0,
         "segments": 10, "duration": 20.0,
         "playlist": f"ladder/{JOB_ID}/720p.m3u8"},
    ],
}


def make_ladder_job(monkeypatch, tmp_path):
    """Create MEDIA_DIR/ladder/<JOB_ID>/720p.mp4 in a temporary folder."""
    job_dir = tmp_path / "ladder" / JOB_ID
    job_dir.mkdir(parents=True)
    (job_dir / "720p.mp4").write_bytes(b"fake mp4")
    monkeypatch.setattr(video, "MEDIA_DIR", str(tmp_path))
    return job_dir


def test_video_hls(monkeypatch, tmp_path):
    make_ladder_job(monkeypatch, tmp_path)

    async def process_video(operation, file, options, *, timeout):
        assert operation == "hls"
        # No upload: the FFmpeg service reads the saved ladder
        assert file is None
        assert options == {"job_id": JOB_ID}
        assert timeout == video.HLS_TIMEOUT
        return json.dumps(HLS_RESULT).encode()

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post("/video/hls", data={"job_id": JOB_ID})
    assert response.status_code == 200
    body = response.json()
    assert body["master_url"] == f"/media/ladder/{JOB_ID}/master.m3u8"
    assert body["variants"][0]["url"] == f"/media/ladder/{JOB_ID}/720p.m3u8"
    assert "playlist" not in body["variants"][0]
    assert "master" not in body
    assert body["player_url"] == f"/player?job={JOB_ID}"
    assert body["variants"][0]["bandwidth"] == 3400000


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"job_id": "../../etc"},
        {"job_id": "abc123"},
        {"job_id": JOB_ID.upper()},
        {"job_id": JOB_ID + "0"},
        {"job_id": JOB_ID[:-1] + "/"},
    ],
)
def test_video_hls_rejects_invalid_job_id(monkeypatch, data):
    async def process_video(*args, **kwargs):
        raise AssertionError("FFmpeg must not be called")

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post("/video/hls", data=data)
    assert response.status_code == 422


@pytest.mark.parametrize("with_folder", [False, True])
def test_video_hls_unknown_job(monkeypatch, tmp_path, with_folder):
    # A valid id without a folder, or a folder without ladder versions
    monkeypatch.setattr(video, "MEDIA_DIR", str(tmp_path))
    if with_folder:
        (tmp_path / "ladder" / JOB_ID).mkdir(parents=True)

    async def process_video(*args, **kwargs):
        raise AssertionError("FFmpeg must not be called")

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post("/video/hls", data={"job_id": JOB_ID})
    assert response.status_code == 404
    assert response.json() == {"detail": "Ladder job not found"}


def test_video_hls_sends_job_id_without_file(monkeypatch, tmp_path):
    make_ladder_job(monkeypatch, tmp_path)

    def handler(request):
        assert request.url.path == "/video/hls"
        # A plain form, not a multipart upload
        assert request.headers["content-type"] == (
            "application/x-www-form-urlencoded"
        )
        assert request.content == f"job_id={JOB_ID}".encode()
        return httpx.Response(200, json=HLS_RESULT)

    use_ffmpeg_transport(monkeypatch, handler)
    with TestClient(app) as client:
        response = client.post("/video/hls", data={"job_id": JOB_ID})
    assert response.status_code == 200
    assert response.json()["variants"][0]["codecs"] == (
        "avc1.64001f,mp4a.40.2"
    )


def test_video_hls_has_upload_limits():
    assert "/video/hls" in video.VIDEO_ROUTES


@pytest.mark.parametrize(
    "name, media_type",
    [
        ("master.m3u8", "application/vnd.apple.mpegurl"),
        ("720p_000.ts", "video/mp2t"),
    ],
)
def test_media_serves_hls_types(monkeypatch, tmp_path, name, media_type):
    job_dir = make_ladder_job(monkeypatch, tmp_path)
    (job_dir / name).write_bytes(b"data")
    # Point the /media mount at the temporary folder
    media = next(r for r in app.routes if getattr(r, "name", "") == "media")
    monkeypatch.setattr(media.app, "all_directories", [str(tmp_path)])
    with TestClient(app) as client:
        response = client.get(f"/media/ladder/{JOB_ID}/{name}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(media_type)
    assert response.content == b"data"


def test_player_page():
    with TestClient(app) as client:
        response = client.get("/player")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    page = response.text
    assert "hls.js@1.7.5" in page
    assert "master.m3u8" in page
    assert "maxBufferLength" in page
