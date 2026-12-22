"""Live thumbnail regressions. Run with the API and local FFmpeg ready."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


URL = "http://localhost:8000/video/thumbnail"


def ffmpeg(*args):
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args],
        check=True,
    )


def check(source, timestamp, status, color=None):
    output = source.parent / "response"
    code = subprocess.check_output(
        ["curl", "-sS", "-o", str(output), "-w", "%{http_code}",
         "-F", f"file=@{source}", "-F", f"timestamp={timestamp}", URL],
        text=True,
    )
    assert int(code) == status, (source.name, timestamp, code)
    if color is not None:
        with Image.open(output) as image:
            assert image.format == "JPEG", (source.name, image.format)
            pixel = image.convert("RGB").getpixel((32, 32))
        assert all(abs(a - b) < 10 for a, b in zip(pixel, color)), pixel
        print(source.name, timestamp, code, pixel)
    else:
        print(source.name, timestamp, code)


with TemporaryDirectory() as directory:
    path = Path(directory)
    ffmpeg(
        "-f", "lavfi", "-i", "color=red:s=64x64:r=25:d=1",
        "-vf", "drawbox=color=blue:t=fill:enable='gte(n,1)'",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(path / "offgrid.mp4"),
    )
    ffmpeg(
        "-f", "lavfi", "-i", "color=red:s=64x64:r=1/2:d=4",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path / "slow.mp4"),
    )
    ffmpeg(
        "-f", "lavfi", "-i", "color=yellow:s=64x64", "-frames:v", "1",
        str(path / "cover.jpg"),
    )
    ffmpeg(
        "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
        "-i", str(path / "cover.jpg"), "-map", "0:a", "-map", "1:v",
        "-c:a", "aac", "-c:v", "copy", "-disposition:v", "attached_pic",
        str(path / "audio.m4a"),
    )
    ffmpeg(
        "-f", "lavfi", "-i", "sine=frequency=440:duration=8",
        "-itsoffset", "2", "-f", "lavfi", "-i",
        "color=red:s=64x64:r=25:d=4", "-map", "1:v", "-map", "0:a",
        "-c:v", "libx264", "-c:a", "aac", str(path / "delayed.mp4"),
    )
    ffmpeg(
        "-i", str(path / "offgrid.mp4"), "-c", "copy",
        "-video_track_timescale", "1000000000", str(path / "precise.mp4"),
    )
    ffmpeg(
        "-f", "lavfi", "-i", "color=red:s=64x64:r=25:d=1",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=4",
        "-c:v", "libx264", "-c:a", "aac", str(path / "trailing.mkv"),
    )
    red = (255, 0, 0)
    blue = (0, 0, 255)
    check(path / "audio.m4a", 0, 400)
    check(path / "cover.jpg", 0, 400)
    check(path / "offgrid.mp4", 0, 200, red)
    check(path / "offgrid.mp4", 0.01, 200, red)
    check(path / "offgrid.mp4", 0.03999, 200, red)
    check(path / "offgrid.mp4", 0.04, 200, blue)
    check(path / "slow.mp4", 3.5, 200, red)
    check(path / "slow.mp4", 4, 400)
    check(path / "slow.mp4", -1, 422)
    check(path / "delayed.mp4", 0, 400)
    check(path / "delayed.mp4", 2, 200, red)
    check(path / "delayed.mp4", 5, 200, red)
    check(path / "delayed.mp4", 6, 400)
    check(path / "precise.mp4", 0, 200, red)
    check(path / "precise.mp4", 0.01, 200, red)
    check(path / "precise.mp4", 0.04, 200, blue)
    check(path / "trailing.mkv", 0.5, 200, red)
    check(path / "trailing.mkv", 2, 400)
