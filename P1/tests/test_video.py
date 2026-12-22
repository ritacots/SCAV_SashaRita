from fastapi.testclient import TestClient
import pytest
import json

from app.main import app
from app import video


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


def test_video_battle_info(monkeypatch):
    metadata = {
        "codec": "h264",
        "resolution": {"width": 1280, "height": 720},
        "bitrate": 1500000,
        "fps": 30.0,
        "pixel_format": "yuv420p",
        "duration": 20.0,
    }

    async def process_video(operation, file, options):
        assert operation == "battle-info"
        assert await file.read() == b"sample video"
        assert options == {}
        return json.dumps(metadata).encode()

    monkeypatch.setattr(video, "process_video", process_video)
    with TestClient(app) as client:
        response = client.post(
            "/video/battle-info",
            files={"file": ("sample.mp4", b"sample video", "video/mp4")},
        )
    assert response.status_code == 200
    assert response.json() == metadata


def test_video_battle_info_requires_file():
    with TestClient(app) as client:
        response = client.post("/video/battle-info")
    assert response.status_code == 422
