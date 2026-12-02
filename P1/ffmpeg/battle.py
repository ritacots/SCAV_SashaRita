import math
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

METRIC_FILTERS = (
    "[0:v]format=gray,split[test_psnr][test_ssim];"
    "[1:v]format=gray,split[ref_psnr][ref_ssim];"
    "[test_psnr][ref_psnr]psnr[psnr];"
    "[test_ssim][ref_ssim]ssim[ssim]"
)


def run_ffmpeg(args, deadline):
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError("Battle timed out")

    return subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-nostdin", "-y",
            "-filter_threads", "1", "-filter_complex_threads", "1",
            *args,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=remaining,
    )


def compare(original, compressed, deadline):
    result = run_ffmpeg(
        [
            "-i", str(compressed), "-i", str(original),
            "-filter_complex", METRIC_FILTERS,
            "-map", "[psnr]", "-map", "[ssim]", "-f", "null", "-",
        ],
        deadline,
    )

    psnr_match = re.search(r"\baverage:(\S+)", result.stderr)
    ssim_match = re.search(r"\bAll:(\S+)", result.stderr)
    if psnr_match is None or ssim_match is None:
        raise ValueError("Could not measure PSNR and SSIM for this image")

    psnr = float(psnr_match.group(1))
    ssim = float(ssim_match.group(1))
    if not math.isfinite(ssim):
        raise ValueError("Could not measure SSIM for this image")

    return {
        "psnr_db": round(psnr, 2) if math.isfinite(psnr) else None,
        "ssim": round(ssim, 6),
    }


def encode_near_target(
    original, output, codec_args, setting, low, high, target_bytes, deadline
):
    trial = output.with_name(f"trial{output.suffix}")
    tested_sizes = {}
    best_gap = math.inf

    def try_setting(value):
        nonlocal best_gap
        if value in tested_sizes:
            return tested_sizes[value]

        run_ffmpeg(
            [
                "-loglevel", "error", "-i", str(original),
                *codec_args, setting, str(value),
                "-frames:v", "1", "-update", "1", str(trial),
            ],
            deadline,
        )
        size = trial.stat().st_size
        tested_sizes[value] = size

        gap = abs(size - target_bytes)
        if gap < best_gap:
            best_gap = gap
            trial.replace(output)

        return size

    # Try the extremes, then narrow the search toward the target.
    try_setting(high)
    try_setting(low)

    while low <= high:
        value = (low + high) // 2
        size = try_setting(value)

        if size == target_bytes:
            break
        if size > target_bytes:
            low = value + 1  # Increase compression.
        else:
            high = value - 1

    return output.stat().st_size


def run_battle(image_bytes, target_bytes):
    deadline = monotonic() + 55

    with TemporaryDirectory() as directory:
        folder = Path(directory)
        upload = folder / "upload"
        original = folder / "original.png"
        upload.write_bytes(image_bytes)

        run_ffmpeg(
            [
                "-loglevel", "error", "-i", str(upload),
                "-vf", "format=gray",
                "-frames:v", "1", "-update", "1", str(original),
            ],
            deadline,
        )

        codecs = [
            ("jpeg", ".jpg", ["-c:v", "mjpeg", "-pix_fmt", "yuvj444p"], "-q:v", 2, 31),
            ("jpeg2000", ".jp2", ["-c:v", "jpeg2000", "-pred", "0"], "-layer_rates", 1, 1024),
        ]

        results = {"target_bytes": target_bytes}
        for name, suffix, args, setting, low, high in codecs:
            output = folder / f"{name}{suffix}"
            size = encode_near_target(
                original, output, args, setting, low, high, target_bytes, deadline
            )
            results[name] = {
                "size_bytes": size,
                **compare(original, output, deadline),
            }

        return results