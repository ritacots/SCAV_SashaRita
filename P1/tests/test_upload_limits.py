from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from app.upload_limits import UploadLimits
from services import ffmpeg, image_ops


def test_request_size_limit_with_small_fixture():
    client = TestClient(UploadLimits(app, max_bytes=8))
    for content in (b"example data", iter([b"example ", b"data"])):
        response = client.post(
            "/image/resize",
            content=content,
            headers={"content-type": "multipart/form-data; boundary=example"},
        )
        assert response.status_code == 413


def test_busy_response_keeps_health_available():
    limited = UploadLimits(app, max_active=1)
    limited.active = 1  # Model a slot occupied by a normal image request.
    client = TestClient(limited)

    response = client.post("/image/resize")
    assert response.status_code == 503
    assert response.headers["retry-after"] == "1"
    assert client.get("/health").status_code == 200


def test_image_dimensions_checked_before_processing(monkeypatch):
    buffer = BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format="PNG")
    monkeypatch.setattr(image_ops, "MAX_IMAGE_PIXELS", 8)

    with pytest.raises(ValueError, match="at most"):
        image_ops.load_image(buffer.getvalue())


def test_resize_forwards_decoded_png(monkeypatch):
    buffer = BytesIO()
    Image.new("RGB", (16, 16)).save(buffer, format="JPEG")

    async def process_image(operation, data, options):
        assert operation == "resize"
        assert options == {"factor": "2"}
        with Image.open(BytesIO(data)) as image:
            assert image.format == "PNG"
            assert image.size == (16, 16)
        return data

    monkeypatch.setattr(ffmpeg, "process_image", process_image)
    response = TestClient(app).post(
        "/image/resize",
        files={"file": ("sample photo.jpg", buffer.getvalue(), "image/jpeg")},
    )
    assert response.status_code == 200


@pytest.mark.parametrize(
    ("route", "options"),
    [
        ("/image/resize", {}),
        ("/image/chroma", {}),
        ("/jpeg/encode", {}),
        ("/battle", {"target_bytes": "1000"}),
    ],
)
def test_image_routes_reject_non_image_upload(route, options):
    response = TestClient(app).post(
        route,
        files={"file": ("notes.txt", b"sample text", "text/plain")},
        data=options,
    )
    assert response.status_code == 400
