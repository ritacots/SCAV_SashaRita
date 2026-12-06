"""Image operations done with Pillow/numpy inside the API container.

Exercise 4 uses these functions. In exercise 5, resize and chroma move to
the FFmpeg container (services/ffmpeg.py).
"""
import io

import numpy as np
from PIL import Image, UnidentifiedImageError

CHROMA_MODES = ("4:4:4", "4:2:2", "4:2:0")
MAX_IMAGE_PIXELS = 4_000_000


def load_image(data):
    """Open uploaded bytes as a Pillow image, or raise ValueError."""
    try:
        image = Image.open(io.BytesIO(data))
        if image.width * image.height > MAX_IMAGE_PIXELS:
            raise ValueError(f"Image must have at most {MAX_IMAGE_PIXELS:,} pixels")
        image.load()  # force decoding now so corrupt files fail here
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("The file is not a valid image") from error
    return image


def to_png_bytes(image):
    """Encode a Pillow image as PNG and return the bytes."""
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def to_clean_png(image):
    """Build the FFmpeg input from decoded pixels, without upload metadata."""
    mode = "RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB"
    pixels = image.convert(mode)
    pixels.info.clear()
    return to_png_bytes(pixels)


def resize(image, factor):
    """Downscale by `factor` in both dimensions (like scale=iw/f:ih/f)."""
    width = max(1, image.width // factor)
    height = max(1, image.height // factor)
    return image.resize((width, height), Image.Resampling.BICUBIC)


def chroma_subsample(image, mode):
    """Simulate 4:4:4 / 4:2:2 / 4:2:0 and return an RGB image.

    The luma (Y) stays at full resolution. Cb and Cr are averaged over
    2x1 (4:2:2) or 2x2 (4:2:0) blocks and then repeated back to full size,
    so we can see the colour loss in a normal PNG.
    """
    if mode not in CHROMA_MODES:
        raise ValueError(f"mode must be one of {CHROMA_MODES}")

    ycbcr = np.array(image.convert("RGB").convert("YCbCr"), dtype=float)
    height, width, _ = ycbcr.shape
    step_x, step_y = {"4:4:4": (1, 1), "4:2:2": (2, 1), "4:2:0": (2, 2)}[mode]

    # Crop to a multiple of the block size so the reshape works
    h = height - height % step_y
    w = width - width % step_x
    ycbcr = ycbcr[:h, :w]

    for channel in (1, 2):  # 1 = Cb, 2 = Cr
        plane = ycbcr[:, :, channel]
        # Average each step_y x step_x block (= subsampling)
        small = plane.reshape(h // step_y, step_y, w // step_x, step_x).mean(axis=(1, 3))
        # Repeat each value to go back to full size (= upsampling)
        ycbcr[:, :, channel] = np.repeat(np.repeat(small, step_y, axis=0), step_x, axis=1)

    result = Image.fromarray(np.clip(np.round(ycbcr), 0, 255).astype(np.uint8), mode="YCbCr")
    return result.convert("RGB")


def to_gray_matrix(image):
    """Grayscale numpy matrix cropped to a multiple of 8 (mini-JPEG blocks)."""
    matrix = np.array(image.convert("L"))
    height, width = matrix.shape
    return matrix[: height - height % 8, : width - width % 8]
