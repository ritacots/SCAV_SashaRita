# S1 – Build your own JPEG
**Alexandra Anashkina & Rita Cots**

## Exercise 1 - Install FFmpeg

Both screenshots of `ffmpeg -version` and `ffmpeg -codecs` are in the [ex1](ex1/) folder of the repository.

- [FFmpeg version](ex1/ffmpegversion%20.png)
- [FFmpeg codecs](ex1/ffmpegcodecs.png)

## Exercise 2 - RGB ↔ YUV

We used the formulas from the theory to implement each function `rgb_to_yuv()` and `yuv_to_rgb()` (BT.601) inside the `ColorTranslator` class in [first_seminar.py](first_seminar.py).

Both methods round the results to integers. The `yuv_to_rgb()` method also clips the values to the valid range [0, 255], since RGB pixels are stored as 8-bit values.

**Round-trip results (RGB → YUV → RGB):**

| Original RGB | YUV | Recovered RGB | Exact? |
|---|---|---|---|
| (255, 0, 0) | (82, 90, 240) | (255, 1, 0) | No |
| (0, 255, 0) | (145, 54, 34) | (0, 255, 1) | No |
| (0, 0, 255) | (41, 240, 110) | (0, 0, 255) | Yes |

**Do we get exactly the same values? Why / why not?**

Not always. Red and green come back with an error of 1, but blue comes back exactly. This happens because:

1. YUV values are rounded to whole numbers, so decimals are lost (e.g. Y = 81.535 → 82).
2. The formulas use coefficients with only 3 decimals, so the inverse isn't perfect.
3. Y only uses values 16-235 instead of 0-255, which also contributes to rounding errors.

The error is too small to see, but it shows that the conversion already loses a little information.

**Sources:**
- SCAV lecture slides: T1 - JPEG and JPEG 2000, BT.601 conversion formulas.

## Exercise 3 - The chroma lie

We chose the image [kodim23.png](kodim23.png) (768x512) from the [Kodak image dataset](https://r0k.us/graphics/kodak/).

###  File sizes per chroma subsampling

**Commands:**

```bash
ffmpeg -i kodim23.png -pix_fmt yuv444p -f rawvideo out_444.yuv
ffmpeg -i kodim23.png -pix_fmt yuv422p -f rawvideo out_422.yuv
ffmpeg -i kodim23.png -pix_fmt yuv420p -f rawvideo out_420.yuv
ffmpeg -i kodim23.png -pix_fmt yuv411p -f rawvideo out_411.yuv
```

| Format | File size (KiB) | Ratio vs 4:4:4 |
|---|---|---|
| 4:4:4 | 1152 | 1.00 |
| 4:2:2 | 768 | 0.67 |
| 4:2:0 | 576 | 0.50 |
| 4:1:1 | 576 | 0.50 |

**Comparing file sizes:** The more we reduce the colour information, the smaller the file gets. 4:4:4 keeps all the colour and is the biggest. 4:2:2 keeps half the colour and is 33% smaller. 4:2:0 and 4:1:1 are both half the size of the original. Both keep only 1/4 of the colour (U, V) information, just in a different way: 4:2:0 halves the colour both horizontally and vertically (2×2), while 4:1:1 cuts it to a quarter horizontally only (4×1). The amount of data is the same, but the shape is different.

### Blur experiment

We used the filters `format`, `extractplanes`, `boxblur` and `mergeplanes` from the FFmpeg filters documentation.

**Commands:**

```bash
# Blur only the chroma (U, V)
ffmpeg -i kodim23.png -filter_complex "format=yuv444p,extractplanes=y+u+v[y][u][v];[u]boxblur=10[ub];[v]boxblur=10[vb];[y][ub][vb]mergeplanes=0x001020:yuv444p" chroma_blur.png

# Blur only the luma (Y)
ffmpeg -i kodim23.png -filter_complex "format=yuv444p,extractplanes=y+u+v[y][u][v];[y]boxblur=10[yb];[yb][u][v]mergeplanes=0x001020:yuv444p" luma_blur.png
```

The resulting images are saved in the [ex3](ex3/) folder.

- [Original image](kodim23.png)
- [Chroma blur](ex3/chroma_blur.png)
- [Luma blur](ex3/luma_blur.png)

The luma blur is much more noticeable. The whole image looks out of focus: we lose all the details, like the feathers, the eyes and the lines on the parrot's face. But the colours are still strong and in the right place. With the chroma blur, the image still looks almost the same as the original. All the details are kept. We only notice a soft red blurry part around the red parrot's head.

Many video codecs take advantage of this because our eyes are much more sensitive to brightness (Y) than to colour (U, V). That's why we can reduce the colour information a lot and barely notice it, while blurring the brightness changes the image completely. This is used to save space.

**Sources:**
- [Kodak image dataset](https://r0k.us/graphics/kodak/)
- [FFmpeg - Filters documentation](https://ffmpeg.org/ffmpeg-filters.html)
## Exercise 4 - Resize with FFmpeg

### Resize the image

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

### Automating the resize

We implemented the method `resize()` inside our class `ColorTranslator`, in [first_seminar.py](first_seminar.py).

We used `subprocess.run()` to call FFmpeg from Python. The method receives the input image, the output image and the resizing factor.

We tested it with a factor of 2 and checked the resulting image:

```bash
python3 first_seminar.py
ffprobe ex4/test.png
```

The resulting resolution is 384x256, as expected.

The [resulting image](ex4/test.png) and the [ffprobe screenshot](ex4/ffprobe_test.png) are saved in the ex4 folder.

### Comparing scaling algorithms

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
## Exercise 5 - Zigzag

We implemented two methods in [first_seminar.py](first_seminar.py):

- `zigzag()`: reads an 8x8 matrix in zigzag order and returns a list of 64 values.
- `inverse_zigzag()`: reconstructs the original matrix from the list.

We tested both methods using an 8x8 matrix with values from 0 to 63. The list contains 64 values and the comparison between the original and reconstructed matrix returns `True`.

[Results screenshot](ex5/zigzag_test.png)

**Why zigzag order?**

It orders DCT coefficients approximately from low to high frequencies, grouping zeros towards the end and making RLE compression more efficient.

**Sources:**
- [Queen's University - JPEG Encoding](https://watkins.cs.queensu.ca/~jstewart/457/notes/30/30-jpeg-encoding.html)

## Exercise 6 - DCT and Quantization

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

## Exercise 7 - Run-length encoding (RLE)

We added two methods to the `ColorTranslator` class in [first_seminar.py](first_seminar.py):

- `rle()`: groups consecutive equal values using `groupby()` and returns pairs with the value and the number of repetitions.
- `inverse_rle()`: reconstructs the original list by repeating each value.

### First test

We first tested the methods using the example from Stack Overflow:

```python
values = [2, 2, 2, 1, 1, 2, 2, 3, 3, 3, 3]
```

The RLE output is:

```python
[(2, 3), (1, 2), (2, 2), (3, 4)]
```

We went from 11 values to 4 pairs.

[Results screenshot](ex7/rle_test.png)

### Test with zigzag

We also tested RLE with the output of the zigzag from the previous exercises, using a quality factor of 50.

The RLE output is:

```python
[(16, 1), (-2, 1), (-12, 1), (0, 6), (-1, 1), (0, 54)]
```

The original list contains 64 values, but after applying RLE we only have 6 pairs. We can see that the last 54 zeros are grouped into a single pair (0, 54).

After applying inverse RLE, we get the same list as before.

[Zigzag RLE test](ex7/rle_zigzag_test.png)

### Explanation

RLE is useful in JPEG because after quantization and zigzag we have many consecutive zeros. Instead of storing all these zeros separately, we can group them.

In our case, we implemented a general version of RLE that groups any consecutive equal values, not only zeros. In real JPEG, RLE is used to count the zeros before each non-zero AC coefficient. Our version is simpler but is enough for our Mini-JPEG.

Unlike quantization, RLE does not lose information, so we can recover the original sequence with the inverse method.

**Sources:**
- [Stack Overflow - Run-length encoding in Python](https://stackoverflow.com/questions/43424729/how-to-find-run-length-encoding-in-python)
## Exercise 8 - Mini-JPEG vs FFmpeg

### Mini-JPEG implementation

We created a new class called `MiniJPEG` in [first_seminar.py](first_seminar.py) that combines the methods implemented in the previous exercises.

First, we converted `kodim23.png` to grayscale using Pillow.

[Grayscale image](ex8/grayscale.png)

The image has a resolution of 768x512 pixels. Since both dimensions are divisible by 8, we do not need to add padding.

To compress each 8x8 block, we follow these steps:

1. Subtract 128 from the pixel values.
2. Apply DCT.
3. Apply quantization.
4. Apply zigzag.
5. Apply RLE.

To reconstruct the block, we apply the inverse operations and add 128 again.

### First block test

We first tested our implementation with the first 8x8 block of the image, using a quality factor of 50.

The RLE output was:

```python
[(0, 1), (-1, 1), (-6, 1), (0, 61)]
```

We went from 64 coefficients to only 4 RLE pairs.

The reconstructed block is similar to the original one but not identical. This is because quantization is a lossy operation.

### Full image compression

Once we checked that the method worked with one block, we applied it to the whole image by iterating over all the 8x8 blocks.

We also implemented a method to calculate the PSNR (Peak Signal-to-Noise Ratio) between the original and reconstructed images.

The PSNR is calculated using the MSE (Mean Squared Error):

```python
PSNR = 10 * np.log10(255**2 / mse)
```

A higher PSNR means that the reconstructed image is more similar to the original.

We tested three different quality factors: 90, 50 and 10.

| Quality factor | Original values | RLE symbols | PSNR (dB) |
|---|---:|---:|---:|
| 90 | 393216 | 108076 | 43.34 |
| 50 | 393216 | 42857 | 37.77 |
| 10 | 393216 | 19480 | 31.74 |

[Results screenshot](ex8/quality_test.png)

**Reconstructed images:**

- [Quality 90](ex8/mini_jpeg_90.png)
- [Quality 50](ex8/mini_jpeg_50.png)
- [Quality 10](ex8/mini_jpeg_10.png)

As expected, when the quality factor decreases, the number of RLE symbols also decreases, but we lose more information and the PSNR becomes lower.

When comparing the original grayscale image with the reconstructed image at quality 50, we can notice a small loss of detail, especially in the feathers of the parrots. Some blocking artifacts also appear.

### Comparison with FFmpeg

We compressed the same grayscale image using the FFmpeg command provided in the seminar.

```bash
ffmpeg -i ex8/grayscale.png -q:v 2 ex8/ffmpeg_2.jpg
ffmpeg -i ex8/grayscale.png -q:v 15 ex8/ffmpeg_15.jpg
ffmpeg -i ex8/grayscale.png -q:v 31 ex8/ffmpeg_31.jpg
```

We chose the values 2, 15 and 31 to represent high, medium and low quality. Unlike our Mini-JPEG, in FFmpeg a higher `-q:v` value means lower quality. These values are not directly equivalent to our quality factors.

**Compressed images:**

- [FFmpeg - Quality 2](ex8/ffmpeg_2.jpg)
- [FFmpeg - Quality 15](ex8/ffmpeg_15.jpg)
- [FFmpeg - Quality 31](ex8/ffmpeg_31.jpg)

### File size comparison

The original grayscale image has a size of 210 KB.

| Mini-JPEG quality | Reconstructed PNG size | FFmpeg -q:v | JPEG size |
|---:|---:|---:|---:|
| 90 | 184 KB | 2 | 54 KB |
| 50 | 131 KB | 15 | 15 KB |
| 10 | 54 KB | 31 | 11 KB |

[File sizes screenshot](ex8/file_sizes.png)

We can see that the file size decreases when we reduce the quality in both cases.

However, our Mini-JPEG saves the reconstructed images as PNG files, while FFmpeg generates actual compressed JPEG files. Therefore, these file sizes are not directly comparable in terms of compression efficiency. For our Mini-JPEG, we measure the compressed size using the number of RLE symbols.

With `-q:v 31`, FFmpeg reduces the file size from 210 KB to 11 KB, which is approximately a 94.8% reduction compared to the original PNG.

### PSNR comparison

We used the PSNR filter from FFmpeg to compare the compressed images with the original grayscale image.

```bash
ffmpeg -i ex8/grayscale.png -i ex8/ffmpeg_2.jpg -lavfi psnr -f null -
ffmpeg -i ex8/grayscale.png -i ex8/ffmpeg_15.jpg -lavfi psnr -f null -
ffmpeg -i ex8/grayscale.png -i ex8/ffmpeg_31.jpg -lavfi psnr -f null -
```

| Quality level | Mini-JPEG quality | Mini-JPEG PSNR (dB) | FFmpeg -q:v | FFmpeg PSNR (dB) |
|---|---:|---:|---:|---:|
| High | 90 | 43.34 | 2 | 43.76 |
| Medium | 50 | 37.77 | 15 | 35.24 |
| Low | 10 | 31.74 | 31 | 32.33 |

We obtained quite similar PSNR values, especially for high and low quality.

### Maximum compression

We used `-q:v 31`, the highest value in the default quantizer range, to obtain a highly compressed grayscale JPEG.

The image size went from 210 KB to 11 KB, with a PSNR of 32.33 dB.

**Visual comparison:**

- [Original grayscale image](ex8/grayscale.png)
- [Mini-JPEG quality 10](ex8/mini_jpeg_10.png)
- [FFmpeg -q:v 31](ex8/ffmpeg_31.jpg)

When comparing the three images, we can clearly see a loss of detail in the feathers and blocking artifacts in both compressed images. The results of our Mini-JPEG and FFmpeg are visually quite similar.

### Conclusion

Our Mini-JPEG works correctly by combining all the methods implemented in the previous exercises. As expected, reducing the quality factor reduces the number of RLE symbols but also reduces the PSNR.

FFmpeg generates much smaller image files while maintaining similar visual quality. However, our reconstructed images are saved as PNG files, so we cannot directly compare the actual compression efficiency of both implementations.

### Sources
- [Pillow documentation - Image module](https://pillow.readthedocs.io/en/stable/reference/Image.html)
- [FFmpeg documentation - PSNR formula](https://ffmpeg.org/ffmpeg-filters.html#psnr)


## Exercice 9 - DWT - JPEG vs JPEG2000 battle

### DWT implementation

We created a new class called `DWT` in [first_seminar.py](first_seminar.py) with two methods:

- `encode()`: applies the 2D Discrete Wavelet Transform using `pywt.dwt2()`.
- `decode()`: reconstructs the original image using `pywt.idwt2()`.

We used the Haar wavelet because it is one of the simplest wavelets.

We tested both methods using the same grayscale image from exercise 8.

The comparison between the original and reconstructed image using `np.allclose()` returns `True`.

### Wavelet subbands

After applying the DWT, we obtain four subbands:

- LL: low-frequency information, which contains the general structure of the image.
- LH: horizontal details.
- HL: vertical details.
- HH: diagonal details.

We used Matplotlib to display the four subbands.

| Image | Shape |
|---|---|
| Original | 512x768 |
| LL | 256x384 |
| LH | 256x384 |
| HL | 256x384 |
| HH | 256x384 |

![DWT subbands](ex9/subbands.png)

We can clearly recognise the original image in the LL subband, while the other three subbands mainly contain edges and details.

### JPEG vs JPEG2000 compression

We compressed the same grayscale image using JPEG and JPEG2000 with FFmpeg.

The goal was to obtain two small files with approximately the same size to compare their quality.

**Commands:**

```bash
ffmpeg -i ex8/grayscale.png -q:v 31 ex9/jpeg.jpg
ffmpeg -i ex8/grayscale.png -c:v jpeg2000 -pred 0 -layer_rates 36 ex9/jpeg2000.jp2
```

For JPEG, we used `-q:v 31`, as in the previous exercise.

For JPEG2000, we used `-pred 0` for lossy compression. We first tested `-layer_rates 30`, but the resulting file was larger than the JPEG file. We increased the value to 36 to obtain a more similar file size.

| Format | File size (bytes) |
|---|---:|
| JPEG | 11,124 |
| JPEG2000 | 11,205 |

The difference between the two files is only 81 bytes (0.73%), so we can compare their quality under very similar compression conditions.

### PSNR and SSIM comparison

We used the PSNR and SSIM filters from FFmpeg to compare both compressed images with the original grayscale image.

PSNR measures the error between the original and compressed images, while SSIM (Structural Similarity Index Measure) compares their luminance, contrast and structure.

**PSNR commands:**

```bash
ffmpeg -i ex8/grayscale.png -i ex9/jpeg.jpg -lavfi psnr -f null -
ffmpeg -i ex8/grayscale.png -i ex9/jpeg2000.jp2 -lavfi psnr -f null -
```

**SSIM commands:**

```bash
ffmpeg -i ex8/grayscale.png -i ex9/jpeg.jpg -lavfi ssim -f null -
ffmpeg -i ex8/grayscale.png -i ex9/jpeg2000.jp2 -lavfi ssim -f null -
```

**Results:**

| Format | File size (bytes) | PSNR (dB) | SSIM |
|---|---:|---:|---:|
| JPEG | 11,124 | 32.33 | 0.860392 |
| JPEG2000 | 11,205 | 36.42 | 0.928687 |

JPEG2000 obtains a PSNR approximately 4.10 dB higher than JPEG. Its SSIM is also closer to 1, which means that it preserves the structure of the original image better.

### Visual comparison

We converted the JPEG2000 image to PNG to make it easier to visualise.

```bash
ffmpeg -i ex9/jpeg2000.jp2 ex9/jpeg2000.png
```

This PNG is only used for visual comparison, not for the file size comparison.

**Images:**

- [Original grayscale image](ex8/grayscale.png)
- [JPEG](ex9/jpeg.jpg)
- [JPEG2000](ex9/jpeg2000.png)

When comparing the three images, we can clearly see blocking artifacts in the JPEG image, especially in the feathers of the parrot on the right. We also lose a lot of small details.

In the JPEG2000 image, the feathers and the lines on the parrots' faces are better preserved. The background also looks smoother, and we do not see the same blocking artifacts as in JPEG.

However, compared to the original image, JPEG2000 still loses some details and looks slightly blurred.

This difference is related to the fact that JPEG uses DCT on 8x8 blocks, while JPEG2000 uses a wavelet transform.

### Why is JPEG still more widely used?

Even though JPEG2000 gives better results in our experiment, JPEG is still more widely used because it is supported by almost all browsers, cameras, devices and image editing programs.

JPEG also generally requires less computational complexity and has been widely used for many years.

### Conclusion

With almost the same file size, JPEG2000 gives better results than JPEG in our experiment, both visually and in terms of PSNR and SSIM.

JPEG2000 preserves more details and avoids the visible blocking artifacts that appear in JPEG at high compression levels.

However, JPEG is still more popular because of its compatibility and simplicity.

### Sources

- SCAV lecture slides: T1 - JPEG and JPEG 2000.
- [PyWavelets - 2D Discrete Wavelet Transform](https://pywavelets.readthedocs.io/en/latest/ref/2d-dwt-and-idwt.html)
- [Matplotlib - imshow](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.imshow.html)
- [FFmpeg - JPEG2000 encoder](https://ffmpeg.org/ffmpeg-codecs.html#jpeg2000)
- [FFmpeg - PSNR filter](https://ffmpeg.org/ffmpeg-filters.html#psnr)
- [FFmpeg - SSIM filter](https://ffmpeg.org/ffmpeg-filters.html#ssim)

