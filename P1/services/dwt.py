"""Haar wavelet transform (S1 exercise 9)."""
import pywt


class DWT:
    """One-level 2D Haar DWT."""

    @staticmethod
    def encode(matrix):
        """Return (LL, (LH, HL, HH))."""
        return pywt.dwt2(matrix, "haar")

    @staticmethod
    def decode(coefficients):
        """Rebuild the image from the four sub-bands."""
        return pywt.idwt2(coefficients, "haar")
