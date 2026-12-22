"""P1 - JPEG as a Service: FastAPI entry point."""
import math
import json
import mimetypes
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.jobs import router as jobs_router, running_jobs
from app.upload_limits import UploadLimits
from app.video import router as video_router, VIDEO_ROUTES, VIDEO_MAX_BYTES, PACKAGE_MAX_BYTES
from app.video import MEDIA_DIR
from services import ffmpeg, image_ops
from services.color import ColorTranslator
from services.metrics import psnr
from services.minijpeg import MiniJPEG

# FastAPI generates the interactive docs at /docs automatically
app = FastAPI(title="practice1 - JPEG as a Service")
app.add_middleware(UploadLimits)
app.add_middleware(
    UploadLimits,
    routes=VIDEO_ROUTES,
    max_bytes=VIDEO_MAX_BYTES,
    max_active=2,
    busy_detail="Video processing is busy",
    # Background jobs (/video/jobs) keep their slot while they run
    also_active=running_jobs,
)
app.add_middleware(
    UploadLimits,
    routes={"/video/package"},
    max_bytes=PACKAGE_MAX_BYTES,
    max_active=1,
    busy_detail="Video packaging is busy",
)
app.include_router(video_router)
app.include_router(jobs_router)
# HLS files made by /video/hls. StaticFiles takes the content type from
# the mimetypes table, and the system table can map ".ts" to a Qt
# translation file, so we set both types ourselves (RFC 8216 section 4
# for the playlists): https://datatracker.ietf.org/doc/html/rfc8216#section-4  # noqa: E501
mimetypes.add_type("application/vnd.apple.mpegurl", ".m3u8")
mimetypes.add_type("video/mp2t", ".ts")
# Videos made by /video/ladder (shared volume, read-only in this
# container). check_dir=False: the app also starts without the volume.
app.mount(
    "/media", StaticFiles(directory=MEDIA_DIR, check_dir=False),
    name="media",
)
PLAYER_PAGE = Path(__file__).with_name("player.html")
GUI_PAGE = Path(__file__).with_name("index.html")


@app.get("/", include_in_schema=False)
def gui():
    """Monster API web page (P2 exercise 6): upload, convert or make a
    ladder, follow the progress and play the result."""
    return FileResponse(GUI_PAGE, media_type="text/html")


@app.get("/player", include_in_schema=False)
def hls_player():
    """Web page that plays the HLS version of a ladder with hls.js."""
    return FileResponse(PLAYER_PAGE, media_type="text/html")


# ---------- JSON models ----------

class RGB(BaseModel):
    """One RGB pixel. Values outside 0-255 are rejected with a 422."""
    r: int = Field(ge=0, le=255, examples=[255])
    g: int = Field(ge=0, le=255, examples=[0])
    b: int = Field(ge=0, le=255, examples=[0])


class YUV(BaseModel):
    """One YUV pixel (BT.601)."""
    y: int
    u: int
    v: int


# ---------- helpers ----------

async def read_image(file):
    """Read an uploaded file and open it as an image, or answer 400."""
    data = await file.read()
    try:
        return await run_in_threadpool(image_ops.load_image, data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


async def prepare_ffmpeg_input(file: UploadFile) -> bytes:
    image = await read_image(file)
    return await run_in_threadpool(image_ops.to_clean_png, image)



# ---------- endpoints ----------

@app.get("/health")
def health():
    """Liveness check: returns ok if the API is up."""
    return {"status": "ok"}


@app.post("/color/rgb-to-yuv", response_model=YUV)
def rgb_to_yuv(pixel: RGB):
    """JSON in, JSON out: convert one RGB pixel to YUV."""
    y, u, v = ColorTranslator.rgb_to_yuv(pixel.r, pixel.g, pixel.b)
    return YUV(y=y, u=u, v=v)


@app.post("/image/resize", response_class=Response)
async def resize_image(
    file: UploadFile = File(...),
    factor: int = Form(2, ge=1, le=16, description="Divide width and height by this"),
):
    """Upload an image, get it back resized as PNG."""
    data = await prepare_ffmpeg_input(file)
    png = await ffmpeg.process_image("resize", data, {"factor": str(factor)})
    return Response(content=png, media_type="image/png")


@app.post("/image/chroma", response_class=Response)
async def chroma(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form("4:2:0"),
):
    """Upload an image, choose the chroma subsampling, get it back as PNG."""
    data = await prepare_ffmpeg_input(file)
    png = await ffmpeg.process_image("chroma", data, {"mode": mode})
    return Response(content=png, media_type="image/png")


@app.post("/jpeg/encode")
async def jpeg_encode(
    file: UploadFile = File(...),
    quality: int = Form(50, ge=1, le=100),
):
    """Run our mini-JPEG on the image (grayscale) and return size + PSNR."""
    image = await read_image(file)
    matrix = image_ops.to_gray_matrix(image)
    if matrix.size == 0:
        raise HTTPException(status_code=400, detail="Image must be at least 8x8")

    reconstructed, rle_runs = await run_in_threadpool(
        MiniJPEG.process_image, matrix, quality
    )
    value = psnr(matrix, reconstructed)

    return {
        "width": matrix.shape[1],
        "height": matrix.shape[0],
        "quality": quality,
        "original_size": int(matrix.size),  # 1 byte per gray pixel
        "compressed_size": rle_runs,         # number of RLE (value, count) pairs, as in S1
        "compression_ratio": round(matrix.size / rle_runs, 2),
        # JSON has no "infinity", so a perfect reconstruction returns null
        "psnr_db": None if math.isinf(value) else round(value, 2),
    }

@app.post("/battle")
async def battle(
    file: UploadFile = File(...),
    target_bytes: int = Form(..., gt=0),
):
    """Compare JPEG and JPEG2000 near a target file size."""
    data = await prepare_ffmpeg_input(file)
    result = await ffmpeg.process_image(
        "battle",
        data,
        {"target_bytes": str(target_bytes)},
        timeout=65,
    )
    return json.loads(result)
