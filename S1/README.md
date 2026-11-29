# S1 – Build your own JPEG
**Alexandra Anashkina & Rita Cots**

## Exercice 1 - Install FFmpeg
**`ffmpeg -version`:**![ffmpeg version](ex1/ffmpeg version.png) **`ffmpeg -codecs`:** ![ffmpeg codecs](ex1/ffmpeg codecs.png)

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

