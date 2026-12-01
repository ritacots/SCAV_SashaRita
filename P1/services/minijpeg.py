"""Our mini-JPEG codec (S1 exercise 8): DCT -> quantize -> zigzag -> RLE."""
import numpy as np

from services.dct import DCT
from services.entropy import inverse_rle, inverse_zigzag, rle, zigzag


class MiniJPEG:
    """Encode/decode 8x8 grayscale blocks and whole images."""

    @staticmethod
    def encode(block, quality):
        """Compress one 8x8 block into a list of (value, count) runs."""
        # Cast to float first: with uint8, "block - 128" wraps around
        # (0 - 128 = 128). This was the xfail bug in S1.
        block = np.asarray(block, dtype=float)
        # Shift [0, 255] to [-128, 127] before the DCT
        coefficients = DCT.encode(block - 128)
        quantized = DCT.quantize(coefficients, quality)
        return rle(zigzag(quantized.tolist()))

    @staticmethod
    def decode(compressed, quality):
        """Rebuild an 8x8 block from its runs."""
        matrix = inverse_zigzag(inverse_rle(compressed))
        dequantized = DCT.dequantize(np.array(matrix), quality)
        return DCT.decode(dequantized) + 128  # undo the shift

    @staticmethod
    def process_image(matrix, quality):
        """Encode and decode a whole grayscale image block by block.

        Returns the reconstructed image (uint8) and the number of RLE runs,
        which we use as the compressed size.
        """
        height, width = matrix.shape
        reconstructed = np.zeros(matrix.shape)
        size = 0

        for i in range(0, height, 8):
            for j in range(0, width, 8):
                block = matrix[i:i + 8, j:j + 8].astype(float)
                compressed = MiniJPEG.encode(block, quality)
                reconstructed[i:i + 8, j:j + 8] = MiniJPEG.decode(compressed, quality)
                size += len(compressed)

        return np.clip(np.round(reconstructed), 0, 255).astype(np.uint8), size
