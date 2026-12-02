import os
from io import BytesIO

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


requires_ffmpeg = pytest.mark.skipif(
    not os.environ.get("FFMPEG_URL"),
    reason="Run with Docker Compose to test the FFmpeg service",
)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def image_upload():
    # A reproducible image with enough detail for both codecs and all chroma modes.
    pixels = np.random.default_rng(7).integers(
        0, 256, size=(64, 96, 3), dtype=np.uint8
    )
    buffer = BytesIO()
    Image.fromarray(pixels).save(buffer, format="PNG")
    return {"file": ("sample.png", buffer.getvalue(), "image/png")}


def assert_png(response, size):
    assert response.status_code == 200, response.text
    assert response.headers["content-type"] == "image/png"
    with Image.open(BytesIO(response.content)) as image:
        assert image.format == "PNG"
        assert image.size == size
        image.load()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_rgb_to_yuv(client):
    response = client.post("/color/rgb-to-yuv", json={"r": 255, "g": 0, "b": 0})
    assert response.status_code == 200
    assert response.json() == {"y": 82, "u": 90, "v": 240}


def test_rgb_to_yuv_rejects_out_of_range_value(client):
    response = client.post("/color/rgb-to-yuv", json={"r": 256, "g": 0, "b": 0})
    assert response.status_code == 422


@requires_ffmpeg
def test_resize(client, image_upload):
    response = client.post("/image/resize", files=image_upload, data={"factor": "4"})
    assert_png(response, (24, 16))


@requires_ffmpeg
@pytest.mark.parametrize("mode", ["4:4:4", "4:2:2", "4:2:0"])
def test_chroma(client, image_upload, mode):
    response = client.post("/image/chroma", files=image_upload, data={"mode": mode})
    assert_png(response, (96, 64))


def test_jpeg_encode(client, image_upload):
    response = client.post("/jpeg/encode", files=image_upload, data={"quality": "50"})
    assert response.status_code == 200
    result = response.json()
    assert (result["width"], result["height"]) == (96, 64)
    assert result["quality"] == 50
    assert result["original_size"] == 96 * 64
    assert result["compressed_size"] > 0
    assert result["compression_ratio"] == round(
        result["original_size"] / result["compressed_size"], 2
    )
    assert result["psnr_db"] > 0


def test_jpeg_encode_rejects_non_image(client):
    response = client.post("/jpeg/encode", files={"file": ("text.txt", b"hello")})
    assert response.status_code == 400


@requires_ffmpeg
def test_battle(client, image_upload):
    target = 1600
    response = client.post("/battle", files=image_upload, data={"target_bytes": target})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["target_bytes"] == target
    for codec in ("jpeg", "jpeg2000"):
        metrics = result[codec]
        assert metrics["size_bytes"] > 0
        assert abs(metrics["size_bytes"] - target) <= target * 0.25
        assert metrics["psnr_db"] > 0
        assert 0 < metrics["ssim"] <= 1


@pytest.mark.parametrize(
    ("route", "data"),
    [
        ("/image/resize", {"factor": "0"}),
        ("/image/chroma", {"mode": "4:1:1"}),
        ("/jpeg/encode", {"quality": "101"}),
        ("/battle", {"target_bytes": "0"}),
    ],
)
def test_image_endpoint_rejects_invalid_option(client, image_upload, route, data):
    response = client.post(route, files=image_upload, data=data)
    assert response.status_code == 422
