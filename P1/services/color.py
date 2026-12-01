"""Colour space conversions (BT.601), migrated from S1 exercise 2."""


class ColorTranslator:
    """RGB <-> YUV conversion for a single pixel."""

    @staticmethod
    def rgb_to_yuv(r, g, b):
        """Convert an RGB pixel (0-255) to YUV (BT.601, studio range)."""
        y = 0.257 * r + 0.504 * g + 0.098 * b + 16
        u = -0.148 * r - 0.291 * g + 0.439 * b + 128
        v = 0.439 * r - 0.368 * g - 0.071 * b + 128
        return round(y), round(u), round(v)

    @staticmethod
    def yuv_to_rgb(y, u, v):
        """Convert a YUV pixel back to RGB, clipping to [0, 255]."""
        r = 1.164 * (y - 16) + 1.596 * (v - 128)
        g = 1.164 * (y - 16) - 0.813 * (v - 128) - 0.391 * (u - 128)
        b = 1.164 * (y - 16) + 2.018 * (u - 128)

        r = max(0, min(255, round(r)))
        g = max(0, min(255, round(g)))
        b = max(0, min(255, round(b)))
        return r, g, b
