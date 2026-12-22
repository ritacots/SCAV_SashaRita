import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
from battle import run_battle
from video import CHROMA_FORMATS, router as video_router
from jobs import router as jobs_router

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

app = FastAPI(title="Internal FFmpeg service")
app.include_router(video_router)
# Background jobs with progress (P2 exercise 6)
app.include_router(jobs_router)

def process_image(file: UploadFile, filters: str) -> Response:
    with TemporaryDirectory() as directory:
        input_path = Path(directory) / "input"
        output_path = Path(directory) / "output.png"
        input_path.write_bytes(file.file.read())

        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-nostdin",
            "-filter_threads", "1",
            "-i", str(input_path),
            "-vf", filters,
            "-frames:v", "1",
            "-update", "1",
            str(output_path),
        ]

        try:
            subprocess.run(command, check=True, capture_output=True, timeout=20)
        except subprocess.TimeoutExpired as error:
            raise HTTPException(504, "FFmpeg processing timed out") from error
        except subprocess.CalledProcessError as error:
            raise HTTPException(400, "FFmpeg could not process the image") from error

        return Response(output_path.read_bytes(), media_type="image/png")


@app.post("/resize")
def resize(
    file: UploadFile = File(...),
    factor: int = Form(2, ge=1, le=16),
):
    filters = f"scale=max(1\\,trunc(iw/{factor})):max(1\\,trunc(ih/{factor}))"
    return process_image(file, filters)


@app.post("/chroma")
def chroma(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form("4:2:0"),
):
    filters = f"format={CHROMA_FORMATS[mode]},format=rgb24"
    return process_image(file, filters)

@app.post("/battle")
def battle(
    file: UploadFile = File(...),
    target_bytes: int = Form(..., gt=0),
):
    try:
        return run_battle(file.file.read(), target_bytes)
    except (TimeoutError, subprocess.TimeoutExpired) as error:
        raise HTTPException(504, "Battle timed out") from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(400, "FFmpeg could not process the image") from error
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
