# S1 – Build your own JPEG
**Alexandra Anashkina & Rita Cots**

## Exercice 1 - Install FFmpeg
Both screenshots of **`ffmpeg -version`** and **`ffmpeg -codecs`** are in the folder ex1 of the repository.

## Exercice 2 - RGB ↔  YUV
We used the formulas from the theory to implement each function `rgb_to_yuv()` and `yuv_to_rgb()` (BT.601), see `first_seminar.py`. 

Both methods round the result to integers and clip it to the valid range, since pixels are stored as 8-bit values.

**Round-trip results (RGB → YUV → RGB):**

| Original RGB | YUV | Recovered RGB | Exact? |
|---|---|---|---|
| (255, 0, 0) | (82, 90, 240) | (255, 1, 0) | No |
| (0, 255, 0) | (145, 54, 34) | (0, 255, 1) | No |
| (0, 0, 255) | (41, 240, 110)| (0, 0, 255) | Yes|

**Do we get exactly the same values? Why / why not?**

Not always. Red and green come back with an error of 1, but blue comes back exactly. This happens because:
1. YUV values are rounded to whole numbers, so decimals are lost (e.g. Y = 81.535 → 82).
2. The formulas use coefficients with only 3 decimals, so the inverse isn't perfect.
3. Y only uses values 16-235 instead of 0-255, so some colours can't be told apart.

The error is too small to see, but it shows that the conversion already loses a little information.

## Exercice 3 - The chroma lie
We chose the image from https://r0k.us/graphics/kodak/, `kodim23.png`(768x512).
### 3.1 File sizes per chroma subsampling
**Commands:**
```bash
ffmpeg -i kodim23.png -pix_fmt yuv444p -f rawvideo out_444.yuv
ffmpeg -i kodim23.png -pix_fmt yuv422p -f rawvideo out_422.yuv
ffmpeg -i kodim23.png -pix_fmt yuv420p -f rawvideo out_420.yuv
ffmpeg -i kodim23.png -pix_fmt yuv411p -f rawvideo out_411.yuv
```
| Format | File size (kB)| Ratio vs 4:4:4 |
|---|---|---|
| 4:4:4 | 1152 | 1.00 |
| 4:2:2 | 768 | 0.67 |
| 4:2:0 | 576 | 0.50 |
| 4:1:1 | 576 | 0.50 |

**Comparing file sizes:** The more we reduce the colour information, the smaller the file gets. 4:4:4 keeps all the colour and is the biggest. 4:2:2 keeps half the colour and is 33% smaller. 4:2:0 and 4:1:1 are both half the size of the original. Both keep only 1/4 of the colour (U, V) information, just in a different way: 4:2:0 halves the colour both horizontally and vertically (2×2), while 4:1:1 cuts it to a quarter horizontally only (4×1). The amount of data is the same, but the shape is different.

### 3.2 Blur experiment
Filters ´format´ and ´gblur´ form the FFmpeg filters documentation https://ffmpeg.org/ffmpeg-filters.html
**Commands:**
```bash
# Blur only the chroma (U, V)
ffmpeg -i kodim23.png -filter_complex "format=yuv444p,extractplanes=y+u+v[y][u][v];[u]boxblur=10[ub];[v]boxblur=10[vb];[y][ub][vb]mergeplanes=0x001020:yuv444p" chroma_blur.png

# Blur only the luma (Y)
ffmpeg -i kodim23.png -filter_complex "format=yuv444p,extractplanes=y+u+v[y][u][v];[y]boxblur=10[yb];[yb][u][v]mergeplanes=0x001020:yuv444p" luma_blur.png
```

The resulting png images are `luma_blur.png` and `chroma_blur.png`. The luma blur is much more noticeable. The whole image looks out of focus: we lose all the details, like the feathers, the eyes and the lines on the parrot's face. But the colours are still strong and in the right place. With the chroma blur, the image still looks almost the same as the original. All the details are kept. We only notice a soft red blurry part around the red parrot's head.

Every video codec do this because our eyes are much more sensitive to brightness (Y) than to colour (U,V). That's why we can reduce the colour information a lot and barely notice it, while reducing the brightness changes the image complitely. This is used to save space.

## Exercice 4 - Resize with FFmpeg

### 4.1 Resize the image

We used the `scale` filter to reduce the width (iw) and height (ih) of `kodim23.png`.

**Commands:**
```bash
ffmpeg -i kodim23.png -vf scale=iw/2:ih/2 -update 1 ex4/half.png
ffmpeg -i kodim23.png -vf scale=iw/4:ih/4 -update 1 ex4/quarter.png
ffmpeg -i kodim23.png -vf scale=iw/8:ih/8 -update 1 ex4/eighth.png
```

All the resulting images and ffprobe screenshots are saved in the [ex4](ex4/) folder.

| Image | Resolution | File size (KB) | ffprobe |
|---|---|---|---|
| [half.png](ex4/half.png) | 384x256 | 155 | [Screenshot](ex4/ffprobe_half.png) |
| [quarter.png](ex4/quarter.png) | 192x128 | 43 | [Screenshot](ex4/ffprobe_quarter.png) |
| [eighth.png](ex4/eighth.png) | 96x64 | 13 | [Screenshot](ex4/ffprobe_eighth.png) |

We checked the resolutions using `ffprobe`. As we reduce the resolution, the file size gets smaller and we lose details.

We use `-update 1` to avoid the warning about image sequences, since we only want one image.

### 4.2 Automating the resize

We implemented the method `resize()` inside our class `ColorTranslator`, in [first_seminar.py](first_seminar.py).

We used `subprocess.run()` to call FFmpeg from Python. The method receives the input image, the output image and the resizing factor.

We tested it with a factor of 2 and checked the resulting image:

```bash
python3 first_seminar.py
ffprobe ex4/test.png
```

The resulting resolution is 384x256, as expected.

The [resulting image](ex4/test.png) and the [ffprobe screenshot](ex4/ffprobe_test.png) are saved in the ex4 folder.

### 4.3 Comparing scaling algorithms

The default scaling algorithm in FFmpeg is bicubic. We chose nearest neighbor as the alternative algorithm.

**Command:**
```bash
ffmpeg -i kodim23.png -sws_flags neighbor -vf scale=iw/2:ih/2 -update 1 ex4/neighbor.png
```

Bicubic uses neighbouring pixels to calculate new pixel values, while nearest neighbor selects the closest pixel. Bicubic usually gives smoother results, while nearest neighbor can produce more jagged edges. However, we could not notice any significant visual differences between the two images.

Both images have the same resolution (384x256), but different file sizes.

| Algorithm | Image | File size (KB) |
|---|---|---|
| Bicubic | [half.png](ex4/half.png) | 155 |
| Nearest neighbor | [neighbor.png](ex4/neighbor.png) | 173 |

**Sources:**
- [FFmpeg - Scale filter](https://ffmpeg.org/ffmpeg-filters.html#scale)
- [FFmpeg - Scaling algorithms](https://ffmpeg.org/ffmpeg-scaler.html)
- [FFmpeg - Image2 format (-update option)](https://ffmpeg.org/ffmpeg-formats.html#image2-2)
- [FFmpeg - ffprobe documentation](https://ffmpeg.org/ffprobe.html)
- [Python - subprocess.run()](https://docs.python.org/3/library/subprocess.html#subprocess.run)
## Exercice 5 - Zigzag

We implemented two methods in [first_seminar.py](first_seminar.py):

- `zigzag()`: reads an 8x8 matrix in zigzag order and returns a list of 64 values.
- `inverse_zigzag()`: reconstructs the original matrix from the list.

We tested both methods using an 8x8 matrix with values from 0 to 63. The list contains 64 values and the comparison between the original and reconstructed matrix returns `True`.

[Results screenshot](ex5/zigzag_test.png)

**Why zigzag order?**

It orders DCT coefficients approximately from low to high frequencies, grouping zeros towards the end and making RLE compression more efficient.

**Sources:**
- [Queen's University - JPEG Encoding](https://watkins.cs.queensu.ca/~jstewart/457/notes/30/30-jpeg-encoding.html)

## Exercice 6 - DCT and Quantization

We created a class `DCT` in [first_seminar.py](first_seminar.py) with the following methods:

- `encode()`: applies the DCT-II.
- `decode()`: applies the inverse DCT.
- `quantization_table()`: adjusts the JPEG luminance quantization table according to the quality factor.
- `quantize()`: quantizes the DCT coefficients.
- `dequantize()`: reverses the scaling applied during quantization.

We used the standard JPEG 8x8 luminance quantization matrix (Q). This matrix is adjusted according to the quality factor. Lower quality factors produce larger values in Q, causing more DCT coefficients to become zero after quantization.

We used the same 8x8 matrix as in exercise 5.

The comparison between the original and decoded matrix returns `True`.

We tested three different quality factors:

| Quality | Zeros | Non-zero coefficients |
|---|---|---|
| 90 | 58 | 6 |
| 50 | 60 | 4 |
| 10 | 62 | 2 |

As the quality decreases, more coefficients become zero, including high-frequency coefficients. This allows better compression but causes a loss of information.

[Results screenshot](ex6/dct_test.png)

We also tested dequantization and inverse DCT with a quality factor of 50. The reconstructed matrix is similar to the original but not identical, showing that quantization is a lossy process.

[Reconstructed matrix](ex6/dequantization_test.png)

**Sources:**
- [SciPy - DCT](https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.dctn.html)
- [SciPy - Inverse DCT](https://docs.scipy.org/doc/scipy/reference/generated/scipy.fft.idctn.html)
- [JPEG luminance quantization table](https://www.bitsgalore.org/2024/10/30/jpeg-quality-estimation-using-simple-least-squares-matching-of-quantization-tables/)
- [Libjpeg - Quality scaling](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/main/src/jcparam.c)
