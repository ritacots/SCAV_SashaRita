"""S1 tests migrated to the P1 structure.

Same assertions as S1/ex10/tests/test_first_seminar.py; only the imports
changed. The uint8 test was xfail in S1 and now passes (bug fixed in
services/minijpeg.py).
"""
import numpy as np
import pytest

from services import ffmpeg
from services.color import ColorTranslator
from services.dct import DCT
from services.dwt import DWT
from services.entropy import inverse_rle, inverse_zigzag, rle, zigzag
from services.metrics import psnr
from services.minijpeg import MiniJPEG


BLOCK = np.arange(64).reshape(8, 8)
ZIGZAG = [
    0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5,
    12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28,
    35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51,
    58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63,
]


@pytest.mark.parametrize(
    ("rgb", "yuv"),
    [((0, 0, 0), (16, 128, 128)), ((255, 255, 255), (235, 128, 128)),
     ((255, 0, 0), (82, 90, 240)), ((0, 255, 0), (145, 54, 34)),
     ((0, 0, 255), (41, 240, 110))],
)
def test_rgb_to_yuv(rgb, yuv):
    assert ColorTranslator.rgb_to_yuv(*rgb) == yuv


@pytest.mark.parametrize(
    ("yuv", "rgb"),
    [((16, 128, 128), (0, 0, 0)), ((235, 128, 128), (255, 255, 255)),
     ((82, 90, 240), (255, 1, 0)), ((145, 54, 34), (0, 255, 1)),
     ((41, 240, 110), (0, 0, 255)),
     ((0, 128, 128), (0, 0, 0)), ((255, 128, 128), (255, 255, 255))],
)
def test_yuv_to_rgb(yuv, rgb):
    assert ColorTranslator.yuv_to_rgb(*yuv) == rgb


def test_resize_builds_ffmpeg_command(monkeypatch):
    calls = []
    monkeypatch.setattr(ffmpeg.subprocess, "run", calls.append)

    ffmpeg.resize("input image.png", "output image.png", 4)

    assert calls == [[
        "ffmpeg", "-i", "input image.png", "-vf", "scale=iw/4:ih/4",
        "-update", "1", "output image.png",
    ]]


def test_zigzag():
    assert zigzag(BLOCK.tolist()) == ZIGZAG


def test_inverse_zigzag():
    assert inverse_zigzag(ZIGZAG) == BLOCK.tolist()


@pytest.mark.parametrize(
    ("values", "runs"),
    [([], []), ([2, 2, 1, 2, 2], [(2, 2), (1, 1), (2, 2)])],
)
def test_rle(values, runs):
    assert rle(values) == runs


@pytest.mark.parametrize(
    ("runs", "values"),
    [([], []), ([(-2, 2), (0, 1), (-2, 1)], [-2, -2, 0, -2])],
)
def test_inverse_rle(runs, values):
    assert inverse_rle(runs) == values


def test_dct_encode_constant_block():
    expected = np.zeros((8, 8))
    expected[0, 0] = 24
    np.testing.assert_allclose(DCT.encode(np.full((8, 8), 3)), expected, atol=1e-12)


def test_dct_decode_dc_coefficient():
    coefficients = np.zeros((8, 8))
    coefficients[0, 0] = 24
    np.testing.assert_allclose(DCT.decode(coefficients), np.full((8, 8), 3), atol=1e-12)


@pytest.mark.parametrize(
    ("quality", "first", "last"),
    [(10, 80, 255), (50, 16, 99), (90, 3, 20), (100, 1, 1)],
)
def test_quantization_table(quality, first, last):
    table = DCT.quantization_table(quality)
    assert table.shape == (8, 8)
    assert (table[0, 0], table[-1, -1]) == (first, last)
    assert np.all((1 <= table) & (table <= 255))


def test_quantize():
    coefficients = np.zeros((8, 8))
    coefficients[0, :3] = [31, -14, 3]
    expected = np.zeros((8, 8), dtype=int)
    expected[0, :3] = [2, -1, 0]
    actual = DCT.quantize(coefficients, 50)
    assert np.issubdtype(actual.dtype, np.integer)
    np.testing.assert_array_equal(actual, expected)


def test_dequantize():
    coefficients = np.zeros((8, 8), dtype=int)
    coefficients[0, :3] = [2, -1, 3]
    expected = np.zeros((8, 8), dtype=int)
    expected[0, :3] = [32, -11, 30]
    np.testing.assert_array_equal(DCT.dequantize(coefficients, 50), expected)


def test_minijpeg_encode_black_float_block():
    assert MiniJPEG.encode(np.zeros((8, 8), dtype=float), 50) == [(-64, 1), (0, 63)]


def test_minijpeg_encode_black_uint8_block():
    assert MiniJPEG.encode(np.zeros((8, 8), dtype=np.uint8), 50) == [(-64, 1), (0, 63)]


def test_minijpeg_decode_dc_block():
    decoded = MiniJPEG.decode([(4, 1), (0, 63)], 50)
    np.testing.assert_allclose(decoded, np.full((8, 8), 136), atol=1e-12)


def test_process_image_reconstructs_two_blocks():
    image = np.repeat(np.array([0, 128], dtype=np.uint8), 8)
    image = np.tile(image, (8, 1))
    decoded, run_count = MiniJPEG.process_image(image, 50)
    assert decoded.dtype == np.uint8
    np.testing.assert_array_equal(decoded, image)
    assert run_count == 3


def test_psnr_identical_is_infinite():
    image = np.array([[0, 255]], dtype=np.uint8)
    assert psnr(image, image) == float("inf")


def test_psnr_known_error():
    original = np.array([[0, 255]], dtype=np.uint8)
    decoded = np.array([[255, 0]], dtype=np.uint8)
    assert psnr(original, decoded) == pytest.approx(0)


def test_dwt_encode_known_haar_coefficients():
    approximation, details = DWT.encode(np.array([[1, 2], [3, 4]]))
    for band, expected in zip((approximation, *details), (5, -2, -1, 0), strict=True):
        np.testing.assert_allclose(band, [[expected]], atol=1e-12)


def test_dwt_decode_known_haar_coefficients():
    coefficients = (np.array([[5]]), (np.array([[-2]]), np.array([[-1]]), np.array([[0]])))
    np.testing.assert_allclose(DWT.decode(coefficients), [[1, 2], [3, 4]], atol=1e-12)
