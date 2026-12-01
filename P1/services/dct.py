"""2D DCT and quantization (S1 exercise 6)."""
import numpy as np
from scipy.fft import dctn, idctn


class DCT:
    """DCT-II on 8x8 blocks plus JPEG-style quantization."""

    # Standard JPEG luminance quantization table (quality 50)
    Q = np.array([
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99],
    ])

    @staticmethod
    def encode(matrix):
        """Forward 2D DCT (type II, orthonormal)."""
        return dctn(matrix, type=2, norm="ortho")

    @staticmethod
    def decode(matrix):
        """Inverse 2D DCT."""
        return idctn(matrix, type=2, norm="ortho")

    @staticmethod
    def quantization_table(quality):
        """Scale Q for a quality in [1, 100] (IJG formula)."""
        if quality < 50:
            scale = 5000 // quality
        else:
            scale = 200 - 2 * quality
        return np.clip((DCT.Q * scale + 50) // 100, 1, 255)

    @staticmethod
    def quantize(matrix, quality):
        """Divide by the table and round to integers."""
        return np.round(matrix / DCT.quantization_table(quality)).astype(int)

    @staticmethod
    def dequantize(matrix, quality):
        """Multiply back by the table."""
        return matrix * DCT.quantization_table(quality)
