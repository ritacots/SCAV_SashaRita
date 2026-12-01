"""Everything that calls FFmpeg lives here (S1 exercise 4).

In exercise 5 these calls will be sent to the FFmpeg container instead of
running a local ffmpeg binary, so only this module has to change.
"""
import subprocess


def resize(input_image, output_image, factor):
    """Downscale an image by `factor` in both dimensions using FFmpeg."""
    subprocess.run([
        "ffmpeg", "-i", input_image,
        "-vf", f"scale=iw/{factor}:ih/{factor}",
        "-update", "1", output_image,
    ])
