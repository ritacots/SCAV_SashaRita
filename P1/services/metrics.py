"""Image quality metrics (S1 exercise 8). SSIM is added in exercise 6."""
import numpy as np


def psnr(original, reconstructed):
    """Peak signal-to-noise ratio in dB for 8-bit images."""
    mse = np.mean((original.astype(float) - reconstructed.astype(float)) ** 2)
    if mse == 0:
        return float("inf")
    return 10 * np.log10(255 ** 2 / mse)
