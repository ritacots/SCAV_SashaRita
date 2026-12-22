"""Video operations handled by the internal FFmpeg service."""
import json
import os
import re
import shutil
import subprocess
import uuid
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

# Software encoders we look for, grouped by the codec they produce.
# Hardware encoders such as hevc_vaapi are left out: they need a GPU
# device that the container does not have.
CODEC_ENCODERS = {
    "VP8": ["libvpx"],
    "VP9": ["libvpx-vp9"],
    "H.265": ["libx265"],
    "AV1": ["libsvtav1", "libaom-av1", "librav1e"],
}


H264_ARGS = ["-c:v", "libx264", "-preset", "fast", "-crf", "23"]


def run_ffmpeg(
    args: list[str], timeout: int, progress: Path | None = None,
):
    """Run FFmpeg quietly with these arguments.

    Shared by encode_video() (one output) and /ladder (four outputs).
    A timeout becomes a 504 and an FFmpeg error a 400. Returns the
    finished process, so /hls can read what FFmpeg wrote to stdout.
    With progress, FFmpeg also writes "key=value" lines to that file
    about twice a second (out_time_us=..., speed=..., progress=...),
    which the background jobs of exercise 6 use to show a percentage.
    Option checked with "ffmpeg -h full" in this container.
    """
    progress_args = ["-progress", str(progress)] if progress else []
    try:
        return subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
                *progress_args, *args,
            ],
            check=True, capture_output=True, timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise HTTPException(504, "Video processing timed out") from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(
            400, "Invalid video or unsupported format"
        ) from error


def encode_args(
    source: Path,
    output: Path,
    pixel_format: str,
    filters: str | None = None,
    input_args: list[str] | None = None,
    *,
    input_format: str | None = "mov",
    video_args: list[str] | None = None,
    audio_codec: str = "aac",
    container: Literal["mp4", "webm"] = "mp4",
) -> list[str]:
    """Return the FFmpeg arguments of encode_video() for these files.

    Separate from encode_video() so the background jobs (exercise 6)
    run the same command on a file that is already on disk.
    """
    format_args = ["-f", input_format] if input_format else []
    filter_args = ["-vf", filters] if filters else []
    # +faststart moves the MP4 index to the start (MP4 only)
    mux_args = ["-movflags", "+faststart"] if container == "mp4" else []
    return [
        *(input_args or []),
        *format_args, "-i", str(source),
        "-map", "0:v:0", "-map", "0:a?",
        *filter_args,
        *(video_args or H264_ARGS),
        "-pix_fmt", pixel_format, "-c:a", audio_codec,
        *mux_args, str(output),
    ]


def encode_video(
    file: UploadFile,
    pixel_format: str,
    filters: str | None = None,
    input_args: list[str] | None = None,
    *,
    input_format: str | None = "mov",
    video_args: list[str] | None = None,
    audio_codec: str = "aac",
    container: Literal["mp4", "webm"] = "mp4",
    timeout: int = 60,
):
    """Encode the uploaded video with FFmpeg.

    The defaults give the S2 command (MP4 input, H.264 CRF 23, AAC, MP4
    output). /convert changes them:
    - input_format=None lets FFmpeg detect the input format, so any
      container works, not only MP4/MOV.
    - video_args replaces the H.264 encoder options.
    - container="webm" writes WebM (VP8/VP9) instead of MP4.
    """
    with TemporaryDirectory() as directory:
        # The uploaded filename is never used. Without "-f", FFmpeg
        # detects the format from the content, not from the extension.
        source = Path(directory) / "input"
        output = Path(directory) / f"output.{container}"
        # Stream the upload to disk: 1080p clips are too big for memory
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)

        run_ffmpeg(
            encode_args(
                source, output, pixel_format, filters, input_args,
                input_format=input_format, video_args=video_args,
                audio_codec=audio_codec, container=container,
            ),
            timeout,
        )

        return Response(
            output.read_bytes(), media_type=f"video/{container}"
        )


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


# Output container and encoder options of each /convert codec.
# Options checked with "ffmpeg -h encoder=<name>" in this container:
# - libvpx/libvpx-vp9: "-deadline good -cpu-used 4" is faster than the
#   default (cpu-used 1); row-mt encodes VP9 rows in parallel.
# - libx265: "-tag:v hvc1" so browsers can play H.265 in MP4.
# - libsvtav1: presets go from 0 (slowest) to 13 (fastest).
CONVERT_CODECS = {
    "vp8": ("webm", [
        "-c:v", "libvpx", "-deadline", "good", "-cpu-used", "4",
    ]),
    # VP9 in one pass with "-deadline good" overshot the bitrate (2578k
    # for 2000k): libvpx ignores lag-in-frames, overshoot-pct and maxrate
    # in one-pass VBR, and the keyframes at each scene cut cost extra.
    # Realtime mode has the most accurate one-pass rate control, CBR
    # holds the bitrate (see convert_video) and keyint_min = g gives
    # one keyframe every 240 frames instead of one per scene cut.
    # Measured at 2000k on the 1080p clip: 2065k, 18 s.
    "vp9": ("webm", [
        "-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "4",
        "-row-mt", "1", "-g", "240", "-keyint_min", "240",
    ]),
    "h265": ("mp4", [
        "-c:v", "libx265", "-preset", "fast", "-tag:v", "hvc1",
    ]),
    "av1": ("mp4", ["-c:v", "libsvtav1", "-preset", "8"]),
}
# Measured on the 20 s 1080p clip (20 MB): VP8 41 s, AV1 27 s,
# H.265 25 s, VP9 74 s with "good" (18 s now, with realtime).
# 300 s leaves room for a 32 MB upload and two conversions at the
# same time (VIDEO_ROUTES allows 2).
CONVERT_TIMEOUT = 300


def convert_options(codec: str, bitrate: int) -> dict:
    """Options of encode_args()/encode_video() for one /convert codec.

    WebM only accepts Opus or Vorbis audio, so VP8/VP9 use Opus and the
    MP4 outputs use AAC. The pad filter makes the size even, which
    4:2:0 needs. Shared by /convert and the background jobs.
    """
    container, codec_args = CONVERT_CODECS[codec]
    rate_args = ["-b:v", f"{bitrate}k"]
    if codec == "vp9":
        # CBR: minrate = maxrate = target, with a 2-second buffer
        rate_args += [
            "-minrate", f"{bitrate}k", "-maxrate", f"{bitrate}k",
            "-bufsize", f"{2 * bitrate}k",
        ]
    return {
        "filters": "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "input_format": None,
        "video_args": [*codec_args, *rate_args],
        "audio_codec": "libopus" if container == "webm" else "aac",
        "container": container,
    }


@router.post("/convert")
def convert_video(
    file: UploadFile = File(...),
    codec: Literal["vp8", "vp9", "h265", "av1"] = Form(...),
    bitrate: int = Form(..., ge=100, le=20000),
):
    """Convert any video to VP8, VP9, H.265 or AV1 at a bitrate in kbit/s.

    All the audio tracks are kept ("0:a?"). See convert_options().
    """
    return encode_video(
        file, "yuv420p", **convert_options(codec, bitrate),
        timeout=CONVERT_TIMEOUT,
    )


@router.get("/encoders")
def video_encoders():
    """Say which of VP8, VP9, H.265 and AV1 this FFmpeg can encode.

    "ffmpeg -encoders" prints a legend, a "------" line and then one
    encoder per line: " V....D libx264  libx264 H.264 ...". The second
    column is the encoder name. No input file is needed.
    """
    try:
        result = subprocess.run(
            ["ffmpeg", "-hide_banner", "-encoders"],
            check=True, capture_output=True, text=True, timeout=10,
        )
    except subprocess.TimeoutExpired as error:
        raise HTTPException(504, "Encoder listing timed out") from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(500, "FFmpeg could not list encoders") from error

    # Keep only the lines after the "------" separator
    _, _, table = result.stdout.partition("------")
    names = {
        line.split()[1] for line in table.splitlines()
        if len(line.split()) > 1
    }

    return {
        codec: {
            "available": any(name in names for name in encoders),
            "encoders": [name for name in encoders if name in names],
        }
        for codec, encoders in CODEC_ENCODERS.items()
    }


def probe_path(
    source: Path, input_format: str | None = "mov",
    *, frame_stream: int | None = None,
):
    """Read the streams and container metadata using ffprobe.

    input_format=None lets ffprobe detect the format (any container).
    frame_stream selects the timestamps of one video stream instead.
    """
    probe_args = ["-show_streams", "-show_format"]
    if frame_stream is not None:
        probe_args = [
            "-select_streams", str(frame_stream), "-show_frames",
            "-show_entries", "frame=best_effort_timestamp,pkt_duration",
        ]
    format_args = ["-f", input_format] if input_format else []
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", *format_args,
                *probe_args, "-of", "json", str(source),
            ],
            check=True, capture_output=True, text=True, timeout=20,
        )
    except subprocess.TimeoutExpired as error:
        raise HTTPException(504, "Video analysis timed out") from error
    except subprocess.CalledProcessError as error:
        raise HTTPException(400, "Invalid video or unsupported format") from error
    return json.loads(result.stdout)


def moving_video_stream(metadata: dict) -> dict:
    """Select a real video stream, excluding images and cover art."""
    video = next(
        (s for s in metadata.get("streams", [])
         if s.get("codec_type") == "video"
         and not s.get("disposition", {}).get("attached_pic")),
        None,
    )
    format_name = metadata.get("format", {}).get("format_name", "")
    if (video is None or format_name == "image2"
            or format_name.endswith("_pipe")):
        raise HTTPException(400, "No video stream found")
    return video


def probe_video(file: UploadFile):
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input.mp4"
        source.write_bytes(file.file.read())
        return probe_path(source)


@router.post("/thumbnail")
def video_thumbnail(
    file: UploadFile = File(...),
    timestamp: float = Form(..., ge=0, allow_inf_nan=False),
):
    """Extract one video frame as JPEG, keeping its original resolution."""
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input"
        output = Path(directory) / "thumbnail.jpg"
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)

        metadata = probe_path(source, input_format=None)
        stream = moving_video_stream(metadata)

        # Use the actual presentation timestamps, in source time-base
        # ticks. The requested time is relative to the container start.
        time_base = Fraction(stream["time_base"])
        start = metadata.get("format", {}).get("start_time", "0")
        start = "0" if start == "N/A" else start
        tick = (Fraction(str(timestamp)) + Fraction(start)) / time_base
        frames = probe_path(
            source, input_format=None, frame_stream=stream["index"],
        ).get("frames", [])
        timed = [
            (i, int(frame["best_effort_timestamp"]), frame)
            for i, frame in enumerate(frames)
            if frame.get("best_effort_timestamp") not in (None, "N/A")
        ]
        available = [entry for entry in timed if entry[1] <= tick]
        if not available:
            raise HTTPException(400, "Timestamp outside video duration")
        index, pts, frame = available[-1]
        if index == timed[-1][0]:
            # Audio can continue after the final video frame has ended.
            duration = frame.get("pkt_duration")
            if duration not in (None, "N/A", 0, "0"):
                end = pts + int(duration)
            else:
                duration = stream.get("duration")
                if duration in (None, "N/A"):
                    raise HTTPException(400, "Unknown video duration")
                end = timed[0][1] + Fraction(duration) / time_base
            if tick >= end:
                raise HTTPException(400, "Timestamp outside video duration")

        # FFmpeg's frame-number selector avoids rounding at exact frame
        # boundaries, including streams with sub-microsecond time bases.
        run_ffmpeg(
            ["-i", str(source), "-map", f"0:{stream['index']}",
             "-an", "-vf", f"select=eq(n\\,{index})", "-frames:v", "1",
             "-c:v", "mjpeg", "-q:v", "2", "-update", "1", str(output)],
            timeout=20,
        )
        if not output.exists():
            raise HTTPException(400, "No video frame at this timestamp")

        return Response(output.read_bytes(), media_type="image/jpeg")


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


# Folder of the shared "media" volume (see compose.yaml). The API serves
# it read-only at /media, so exercises 5 and 6 can use the files.
MEDIA_DIR = Path(os.environ.get("MEDIA_DIR", "/data"))

# (name, height, video kbit/s) of each H.264 version, from big to small.
# Based on Apple's HLS Authoring Specification, item 1.25:
# https://developer.apple.com/documentation/http-live-streaming/hls-authoring-specification-for-apple-devices  # noqa: E501
# The reasons for each value are in P2/README.md (exercise 4).
LADDER = [
    ("1080p", 1080, 5000),
    ("720p", 720, 2800),
    ("480p", 480, 1400),
    ("360p", 360, 800),
]
# One keyframe every 2 seconds in every version (Apple item 1.13), so
# the HLS segments of exercise 5 start at the same time in all of them.
KEYFRAME_SECONDS = 2
AUDIO_ARGS = ["-c:a", "aac", "-b:a", "128k", "-ac", "2"]
# Measured on the 20 s 1080p clip (20 MB): 14-17 s for the 4 versions
# (3 runs, upload included). A 32 MB upload at a low bitrate can be
# several minutes of 1080p video, and VIDEO_ROUTES allows 2 at a time,
# so 300 s leaves a wide margin.
LADDER_TIMEOUT = 300


def source_bitrate(metadata: dict) -> int | None:
    """Return the video bitrate of the source in kbit/s, if known.

    MKV and WebM often have no bit_rate in the video stream. Then we use
    the bitrate of the whole file (video + audio), and None if there is
    none either.
    """
    stream = next(
        s for s in metadata["streams"] if s["codec_type"] == "video"
    )
    for value in (
        stream.get("bit_rate"),
        metadata.get("format", {}).get("bit_rate"),
    ):
        if value not in (None, "N/A"):
            return int(value) // 1000
    return None


def ladder_versions(height: int, bitrate: int | None):
    """Choose the versions for a source of this height and bitrate.

    Versions taller than the source are skipped (no upscaling). A source
    smaller than 360p gets one version at its own height, made even.
    No version gets more bitrate than the source has.
    """
    versions = [rung for rung in LADDER if rung[1] <= height]
    if not versions:
        even = height - height % 2
        versions = [(f"{even}p", even, LADDER[-1][2])]
    return [
        (name, rung_height, min(rate, bitrate) if bitrate else rate)
        for name, rung_height, rate in versions
    ]


def version_args(index: int, rate: int, output: Path) -> list[str]:
    """Output options of one version: H.264 + AAC in MP4.

    Capped VBR: the average is the target and the peak is at most 10%
    higher (Apple items 1.26 and 1.27 compare both with the playlist).
    -force_key_frames puts a keyframe every 2 s of video time, so the
    same frames are keyframes in all versions; forced-idr makes them
    IDR frames (a segment can start there) and sc_threshold 0 stops
    x264 from adding keyframes at scene cuts.
    Options checked with "ffmpeg -h encoder=libx264" in this container.
    """
    return [
        "-map", f"[v{index}]", "-map", "0:a:0?",
        "-c:v", "libx264", "-preset", "fast", "-profile:v", "high",
        "-b:v", f"{rate}k", "-maxrate", f"{rate * 11 // 10}k",
        "-bufsize", f"{2 * rate}k",
        "-force_key_frames", f"expr:gte(t,n_forced*{KEYFRAME_SECONDS})",
        "-forced-idr", "1", "-sc_threshold", "0",
        *AUDIO_ARGS, "-movflags", "+faststart", str(output),
    ]


@router.post("/ladder")
def ladder_video(file: UploadFile = File(...)):
    """Create the 1080p, 720p, 480p and 360p H.264 versions of a video.

    The files are saved in MEDIA_DIR/ladder/<job_id>/<name>.mp4. The
    job_id is random: the uploaded filename is never used in a path.
    """
    job_id = uuid.uuid4().hex
    with TemporaryDirectory() as directory:
        source = Path(directory) / "input"
        # Stream the upload to disk: 1080p clips are too big for memory
        with source.open("wb") as target:
            shutil.copyfileobj(file.file, target)
        return make_ladder(source, job_id)


def make_ladder(
    source: Path, job_id: str, progress: Path | None = None,
) -> dict:
    """Encode the ladder versions of a video file that is on disk.

    Shared by /ladder and the background jobs (exercise 6), which pass
    a progress file. One FFmpeg run decodes the video once and "split"
    sends the frames to one scale filter per version, so all versions
    have the same frames and timestamps.
    """
    job_dir = MEDIA_DIR / "ladder" / job_id
    metadata = probe_path(source, input_format=None)
    stream = next(
        (s for s in metadata["streams"] if s["codec_type"] == "video"),
        None,
    )
    if stream is None:
        raise HTTPException(400, "No video stream found")
    versions = ladder_versions(
        int(stream["height"]), source_bitrate(metadata)
    )

    # "[0:v:0]split=4[s0][s1]..." and then one
    # "[s0]scale=-2:1080,setsar=1,format=yuv420p[v0]" per version.
    # -2 keeps the aspect ratio and makes the width even.
    labels = "".join(f"[s{i}]" for i in range(len(versions)))
    graph = [f"[0:v:0]split={len(versions)}{labels}"] + [
        f"[s{i}]scale=-2:{height},setsar=1,format=yuv420p[v{i}]"
        for i, (_, height, _) in enumerate(versions)
    ]
    outputs = []
    for i, (name, _, rate) in enumerate(versions):
        outputs += version_args(i, rate, job_dir / f"{name}.mp4")

    job_dir.mkdir(parents=True)
    try:
        run_ffmpeg(
            ["-i", str(source), "-filter_complex", ";".join(graph),
             *outputs],
            LADDER_TIMEOUT,
            progress,
        )
    except HTTPException:
        # Do not leave half-written versions in the volume
        shutil.rmtree(job_dir, ignore_errors=True)
        raise

    renditions = []
    for name, height, rate in versions:
        output = job_dir / f"{name}.mp4"
        video = next(
            s for s in probe_path(output)["streams"]
            if s["codec_type"] == "video"
        )
        renditions.append({
            "name": name,
            "width": video["width"],
            "height": video["height"],
            "bitrate": rate,
            "size": output.stat().st_size,
            # Relative to MEDIA_DIR: the API turns it into a /media URL
            "path": f"ladder/{job_id}/{name}.mp4",
        })
    return {"job_id": job_id, "renditions": renditions}


# HLS packaging of a ladder (/hls). The segments last as long as the
# keyframe interval of the ladder, so every segment starts with an IDR.
HLS_SEGMENT_SECONDS = KEYFRAME_SECONDS
# Copying (no encoding) the 20 s 1080p version takes well under 1 s.
# Each FFmpeg run gets 30 s, which also covers a 32 MB upload of
# several minutes.
HLS_TIMEOUT = 30
# A job id is what /ladder makes: uuid4().hex, 32 lowercase hex digits.
# Checking it before building a path stops ids like "../../etc".
JOB_ID = re.compile(r"[0-9a-f]{32}")
# Versions saved by /ladder: "1080p.mp4", "720p.mp4", ..., "240p.mp4"
VERSION_FILE = re.compile(r"(\d+)p\.mp4")
# Object type of each AAC profile, for the "mp4a.40.<type>" codec name
# (RFC 6381 section 3.3): https://datatracker.ietf.org/doc/html/rfc6381#section-3.3  # noqa: E501
AAC_OBJECT_TYPES = {"LC": 2, "HE-AAC": 5, "HE-AACv2": 29}


def h264_codec(source: Path) -> str:
    """Return the codec name of the H.264 stream, e.g. "avc1.640028".

    The three hex bytes are profile_idc, the constraint flags and
    level_idc: the first three bytes of the SPS (RFC 6381 section 3.3).
    ffprobe 5.1 gives the profile and the level but not the constraint
    flags, so we copy the first frame as a raw H.264 stream (Annex B)
    and read the SPS after its "00 00 01" start code.
    """
    result = run_ffmpeg(
        ["-i", str(source), "-map", "0:v:0", "-c:v", "copy",
         "-frames:v", "1", "-f", "h264", "pipe:1"],
        HLS_TIMEOUT,
    )
    for match in re.finditer(rb"\x00\x00\x01(.)", result.stdout, re.S):
        # The low 5 bits of the NAL header are the type; 7 is an SPS
        if match.group(1)[0] & 0x1F == 7:
            start = match.end()
            profile, flags, level = result.stdout[start:start + 3]
            return f"avc1.{profile:02x}{flags:02x}{level:02x}"
    raise HTTPException(400, "No H.264 SPS found")


def read_segments(playlist: Path):
    """Return the target duration and (bytes, seconds) of each segment.

    A media playlist has "#EXT-X-TARGETDURATION:2", then for each
    segment an "#EXTINF:2.000000," line followed by its file name.
    """
    target, seconds, segments = 0, 0.0, []
    for line in playlist.read_text().splitlines():
        if line.startswith("#EXT-X-TARGETDURATION:"):
            target = int(line.split(":")[1])
        elif line.startswith("#EXTINF:"):
            seconds = float(line.split(":")[1].split(",")[0])
        elif line and not line.startswith("#"):
            size = (playlist.parent / line).stat().st_size
            segments.append((size, seconds))
    return target, segments


def peak_bandwidth(target: int, segments: list) -> int:
    """Peak bit rate in bit/s, as BANDWIDTH is defined in RFC 8216.

    "The largest bit rate of any contiguous set of segments whose total
    duration is between 0.5 and 1.5 times the target duration", where
    the bit rate of a set is its size divided by its duration:
    https://datatracker.ietf.org/doc/html/rfc8216#section-4.3.4.2
    With 2 s segments this is the bit rate of the biggest segment, but
    a very short last segment does not count on its own.
    """
    peak = 0.0
    for first in range(len(segments)):
        bits, duration = 0, 0.0
        for size, seconds in segments[first:]:
            bits += 8 * size
            duration += seconds
            if duration > 1.5 * target:
                break
            if duration >= 0.5 * target:
                peak = max(peak, bits / duration)
    return round(peak)


def package_version(job_dir: Path, source: Path) -> dict:
    """Write the HLS playlist and segments of one version (no encoding).

    "-c copy" copies the H.264 and AAC packets into MPEG-TS segments.
    The hls muxer can only cut at a keyframe, and the ladder has one
    every 2 s, so all the segments are 2 s long and start with an IDR.
    Options checked with "ffmpeg -h muxer=hls" in this container.
    """
    name = source.stem
    playlist = job_dir / f"{name}.m3u8"
    run_ffmpeg(
        [
            # -y: calling /hls again on the same job replaces the files
            "-y", "-i", str(source), "-map", "0:v:0", "-map", "0:a:0?",
            "-c", "copy", "-f", "hls",
            "-hls_time", str(HLS_SEGMENT_SECONDS),
            "-hls_playlist_type", "vod", "-hls_list_size", "0",
            "-hls_flags", "independent_segments",
            "-hls_segment_filename", str(job_dir / f"{name}_%03d.ts"),
            str(playlist),
        ],
        HLS_TIMEOUT,
    )

    streams = probe_path(source)["streams"]
    video = next(s for s in streams if s["codec_type"] == "video")
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    codecs = [h264_codec(source)]
    if audio is not None:
        object_type = AAC_OBJECT_TYPES.get(audio.get("profile"), 2)
        codecs.append(f"mp4a.40.{object_type}")

    target, segments = read_segments(playlist)
    total_bits = 8 * sum(size for size, _ in segments)
    total_seconds = sum(seconds for _, seconds in segments)
    average = round(total_bits / total_seconds)
    return {
        "name": name,
        # A clip shorter than half a segment has no RFC 8216 window
        "bandwidth": peak_bandwidth(target, segments) or average,
        "average_bandwidth": average,
        "resolution": f"{video['width']}x{video['height']}",
        "codecs": ",".join(codecs),
        "frame_rate": round(float(Fraction(video["avg_frame_rate"])), 3),
        "segments": len(segments),
        "duration": round(total_seconds, 3),
        "playlist": f"ladder/{job_dir.name}/{playlist.name}",
    }


def master_playlist(variants: list) -> str:
    """Write the master playlist text with the measured values.

    BANDWIDTH is the peak and AVERAGE-BANDWIDTH the average bit rate of
    the segments (with the MPEG-TS overhead), RESOLUTION, FRAME-RATE
    and CODECS come from the files (RFC 8216 section 4.3.4.2). Every
    segment starts with an IDR, so the playlist also says
    EXT-X-INDEPENDENT-SEGMENTS. Version 6 is what FFmpeg writes in the
    media playlists.
    """
    lines = ["#EXTM3U", "#EXT-X-VERSION:6", "#EXT-X-INDEPENDENT-SEGMENTS"]
    for variant in variants:
        lines.append(
            "#EXT-X-STREAM-INF:"
            f"BANDWIDTH={variant['bandwidth']},"
            f"AVERAGE-BANDWIDTH={variant['average_bandwidth']},"
            f"RESOLUTION={variant['resolution']},"
            f"FRAME-RATE={variant['frame_rate']:.3f},"
            f"CODECS=\"{variant['codecs']}\""
        )
        lines.append(Path(variant["playlist"]).name)
    return "\n".join(lines) + "\n"


@router.post("/hls")
def hls_video(job_id: str = Form(...)):
    """Package the versions of a /ladder job as HLS, without encoding.

    Writes <name>.m3u8 and <name>_000.ts, ... for each version and
    master.m3u8 in MEDIA_DIR/ladder/<job_id>/, next to the MP4 files.
    """
    job_dir = MEDIA_DIR / "ladder" / job_id
    sources = []
    if JOB_ID.fullmatch(job_id) and job_dir.is_dir():
        sources = [
            path for path in job_dir.iterdir()
            if VERSION_FILE.fullmatch(path.name)
        ]
    if not sources:
        raise HTTPException(404, "Ladder job not found")
    # Same order as /ladder: from the tallest version to the smallest
    sources.sort(key=lambda path: int(path.name[:-5]), reverse=True)

    variants = [package_version(job_dir, source) for source in sources]
    # Write to a temporary name first, so a player never reads half a
    # master playlist
    temporary = job_dir / "master.m3u8.tmp"
    temporary.write_text(master_playlist(variants))
    temporary.replace(job_dir / "master.m3u8")
    return {
        "job_id": job_id,
        "master": f"ladder/{job_id}/master.m3u8",
        "variants": variants,
    }
