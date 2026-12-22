"""Video operations handled by the internal FFmpeg service."""
import json
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

router = APIRouter(prefix="/video")

CHROMA_FORMATS = {
    "4:4:4": "yuv444p",
    "4:2:2": "yuv422p",
    "4:2:0": "yuv420p",
}


def encode_video(
    file: UploadFile,
    pixel_format: str,
    filters: str | None = None,
    input_args: list[str] | None = None,
):
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input.mp4"
        output = Path(directory) / "output.mp4"
        source.write_bytes(file.file.read())

        filter_args = ["-vf", filters] if filters else []
        try:
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                    *(input_args or []),
                    "-f", "mov", "-i", str(source),
                    "-map", "0:v:0", "-map", "0:a?",
                    *filter_args,
                    "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                    "-pix_fmt", pixel_format, "-c:a", "aac",
                    "-movflags", "+faststart", str(output),
                ],
                check=True, capture_output=True, timeout=60,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(504, "Video processing timed out") from error
        except subprocess.CalledProcessError as error:
            raise HTTPException(400, "Invalid video or unsupported format") from error

        return Response(output.read_bytes(), media_type="video/mp4")


@router.post("/resize")
def resize_video(
    file: UploadFile = File(...),
    width: int = Form(..., ge=2, le=1920, multiple_of=2),
    height: int = Form(..., ge=2, le=1080, multiple_of=2),
):
    return encode_video(file, "yuv420p", f"scale={width}:{height},setsar=1")


@router.post("/chroma")
def chroma_video(
    file: UploadFile = File(...),
    mode: Literal["4:4:4", "4:2:2", "4:2:0"] = Form("4:2:0"),
):
    return encode_video(file, CHROMA_FORMATS[mode])


@router.post("/motion")
def motion_video(file: UploadFile = File(...)):
    """Draw the macroblock grid and the motion vectors on the video.

    The H.264 decoder must export the data before decoding (input options):
    - mvs: motion vectors, drawn by codecview mv=pf+bf+bb
      (P forward, B forward, B backward).
    - venc_params: per-macroblock encoding parameters, used by
      codecview block=1 to draw the macroblock grid.
    The old "-debug vis_mb_type" option no longer exists in FFmpeg 5.
    Source: https://ffmpeg.org/ffmpeg-filters.html#codecview
    """
    return encode_video(
        file,
        "yuv420p",
        "codecview=mv=pf+bf+bb:block=1",
        input_args=["-export_side_data", "+mvs+venc_params"],
    )


@router.post("/histogram")
def histogram_video(file: UploadFile = File(...)):
    """Return a video of the Y, U and V histograms of each frame.

    format=yuv420p makes sure the histogram filter receives YUV frames,
    because it draws the components of its input pixel format.
    By default it stacks Y (top), U (middle) and V (bottom): 256 x 636 pixels.
    Source: https://ffmpeg.org/ffmpeg-filters.html#histogram
    """
    return encode_video(file, "yuv420p", "format=yuv420p,histogram")


def probe_path(source: Path):
    """Read the streams and container metadata using ffprobe."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-f", "mov",
                "-show_streams", "-show_format", "-of", "json", str(source),
            ],
            check=True, capture_output=True, text=True, timeout=20,
        )
    except subprocess.TimeoutExpired as error:
        raise HTTPException(504, "Video analysis timed out") from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(400, "Invalid video or unsupported format") from error
    return json.loads(result.stdout)


def probe_video(file: UploadFile):
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input.mp4"
        source.write_bytes(file.file.read())
        return probe_path(source)


@router.post("/info")
def video_info(file: UploadFile = File(...)):
    metadata = probe_video(file)
    stream = next(
        (stream for stream in metadata["streams"] if stream["codec_type"] == "video"),
        None,
    )
    if stream is None:
        raise HTTPException(400, "No video stream found")

    rate = stream.get("avg_frame_rate", "0/0")
    try:
        fps = float(Fraction(rate))
    except (ValueError, ZeroDivisionError):
        fps = None

    bitrate = stream.get("bit_rate")
    duration = metadata.get("format", {}).get("duration")
    return {
        "codec": stream.get("codec_name"),
        "resolution": {"width": stream.get("width"), "height": stream.get("height")},
        "bitrate": int(bitrate) if bitrate not in (None, "N/A") else None,
        "fps": fps,
        "pixel_format": stream.get("pix_fmt"),
        "duration": float(duration) if duration not in (None, "N/A") else None,
    }


def to_number(value, kind):
    """Convert an ffprobe value to int or float, or None if it is missing."""
    if value in (None, "", "N/A"):
        return None
    return kind(value)


@router.post("/battle-info")
def battle_info(file: UploadFile = File(...)):
    """Return codec, resolution, bitrate, fps, pixel format and duration.

    ffprobe only reads the first video stream and the container duration.
    avg_frame_rate is a fraction such as "24/1", so it is converted to a float.
    If the stream has no bit_rate, the container bit_rate is used instead.
    """
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input.mp4"
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)
        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-f", "mov",
                    "-select_streams", "v:0",
                    "-show_entries",
                    "stream=codec_name,width,height,bit_rate,avg_frame_rate,pix_fmt"
                    ":format=duration,bit_rate",
                    "-of", "json", str(source),
                ],
                check=True, capture_output=True, text=True, timeout=20,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(504, "Video analysis timed out") from error
        except subprocess.CalledProcessError as error:
            raise HTTPException(400, "Invalid video or unsupported format") from error

    probe = json.loads(result.stdout)
    streams = probe.get("streams", [])
    if not streams:
        raise HTTPException(400, "No video stream found")
    stream = streams[0]
    container = probe.get("format", {})

    numerator, _, denominator = stream.get("avg_frame_rate", "0/0").partition("/")
    fps = None
    if denominator and float(denominator) != 0:
        fps = round(float(numerator) / float(denominator), 3)

    bitrate = to_number(stream.get("bit_rate"), int)
    if bitrate is None:
        bitrate = to_number(container.get("bit_rate"), int)

    return {
        "codec": stream.get("codec_name"),
        "resolution": {"width": stream.get("width"), "height": stream.get("height")},
        "bitrate": bitrate,
        "fps": fps,
        "pixel_format": stream.get("pix_fmt"),
        "duration": to_number(container.get("duration"), float),
    }


@router.post("/tracks")
def video_tracks(file: UploadFile = File(...)):
    metadata = probe_video(file)
    tracks = [
        {
            "index": stream["index"],
            "type": stream.get("codec_type"),
            "codec": stream.get("codec_name"),
        }
        for stream in metadata["streams"]
    ]
    return {"track_count": len(tracks), "tracks": tracks}


@router.post("/gop")
def video_gop(file: UploadFile = File(...)):
    """Return the I/P/B type and the size in bytes of every video frame.

    ffprobe decodes the video and lists the frames in display order.
    pkt_size is the size of the compressed frame in the file.
    """
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input.mp4"
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)
        try:
            result = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-f", "mov",
                    "-select_streams", "v:0",
                    "-show_entries", "frame=pict_type,pkt_size",
                    "-of", "json", str(source),
                ],
                check=True, capture_output=True, text=True, timeout=60,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(504, "Video analysis timed out") from error
        except subprocess.CalledProcessError as error:
            raise HTTPException(400, "Invalid video or unsupported format") from error

    frames = [
        {
            "index": index,
            "type": frame.get("pict_type", "?"),
            "size": int(frame.get("pkt_size", 0)),
        }
        for index, frame in enumerate(json.loads(result.stdout).get("frames", []))
    ]
    if not frames:
        raise HTTPException(400, "No video frames found")

    # Count and average size of each frame type
    summary = {}
    for frame_type in ("I", "P", "B"):
        sizes = [frame["size"] for frame in frames if frame["type"] == frame_type]
        summary[frame_type] = {
            "count": len(sizes),
            "average_size": round(sum(sizes) / len(sizes)) if sizes else 0,
        }

    return {
        "frame_count": len(frames),
        "total_size": sum(frame["size"] for frame in frames),
        "sequence": "".join(frame["type"] for frame in frames),
        "summary": summary,
        "frames": frames,
    }


@router.post("/package")
def package_video(
    file: UploadFile = File(...),
    start: float = Form(30, ge=0, le=3600),
):
    """Cut 20 seconds and encode three audio tracks in the same MP4."""
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input.mp4"
        output = Path(directory) / "bbb_20s.mp4"
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)

        metadata = probe_path(source)
        duration = metadata.get("format", {}).get("duration")
        if duration in (None, "N/A") or float(duration) < start + 20:
            raise HTTPException(400, "Video must contain 20 seconds after the start time")

        try:
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                    "-ss", str(start), "-f", "mov", "-i", str(source),
                    "-t", "20",
                    "-map", "0:v:0",
                    "-map", "0:a:0", "-map", "0:a:0", "-map", "0:a:0",
                    "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2,setsar=1",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                    "-pix_fmt", "yuv420p",
                    "-c:a:0", "aac", "-ac:a:0", "1", "-b:a:0", "128k",
                    "-c:a:1", "libmp3lame", "-ac:a:1", "2", "-b:a:1", "64k",
                    "-c:a:2", "ac3", "-ac:a:2", "2", "-b:a:2", "192k",
                    "-movflags", "+faststart", str(output),
                ],
                check=True, capture_output=True, timeout=60,
            )
        except subprocess.TimeoutExpired as error:
            raise HTTPException(504, "Video packaging timed out") from error
        except subprocess.CalledProcessError as error:
            raise HTTPException(400, "Video packaging requires video and audio streams") from error

        return Response(output.read_bytes(), media_type="video/mp4")
