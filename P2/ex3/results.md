# Exercise 3 - results

Time = median of 3 runs (both passes), done in rounds:
VP8, VP9, H.265, AV1, then again. VMAF was computed once per
codec, on the file of the last round.

| Codec | Encoder settings | Time, median (s) | Times of the 3 runs (s) | Size (bytes) | Real bitrate (kbit/s) | vs. 2000k | VMAF mean | VMAF min |
|---|---|---|---|---|---|---|---|---|
| VP8 | deadline good, cpu-used 1 | 25.8 | 24.3, 26.8, 25.8 | 4,989,839 | 1994 | -0.3% | 88.11 | 56.58 |
| VP9 | deadline good, cpu-used 1, row-mt 1 | 117.9 | 117.9, 126.3, 117.3 | 5,014,947 | 2004 | +0.2% | 93.57 | 76.35 |
| H.265 | preset medium | 30.9 | 31.3, 30.7, 30.9 | 4,879,129 | 1948 | -2.6% | 93.26 | 86.11 |
| AV1 | preset 6 | 25.0 | 25.0, 24.1, 25.9 | 4,995,141 | 1997 | -0.2% | 95.41 | 86.98 |

All outputs: 1920 x 1080, 24 fps, yuv420p, 480 frames, no audio (checked by the script). VMAF compared the 480 frames of each output with the original.

## Why we repeated the measurements

The first version of the script encoded each codec once.

- **The H.265 time was 1087 s in one run and 28.9 s in another**, although the output file was the same, byte for byte. The extra time was in the first pass. We do not know the cause (the laptop sleeping, slowing down or being busy). The other times also changed between the two runs for the same files: VP9 215 s and 126 s, VP8 22 s and 27 s, AV1 26 s and 29 s. So now each codec is timed 3 times in rounds, with the laptop plugged in and the Docker containers stopped, and the table shows the median.
- **VMAF of VP8 and VP9 was wrong in the first run.** WebM stores timestamps in milliseconds, so at 24 fps they are rounded. The libvmaf filter paired the frames by timestamp and compared some VP8/VP9 frames with the wrong frame of the original: it counted 481 frames, and some had a VMAF of 2. The script now pairs the frames by number (`settb=1/24,setpts=N` on both inputs) and stops if VMAF does not compare exactly 480 frames. With the fix, VP8 went from 79.2 to 88.11 and VP9 from 83.37 to 93.57. H.265 and AV1 (MP4) did not change.

Codecs whose 3 times differ by more than 20% of the median: none.

The file of AV1 changes a little between runs (a few kB), although the command is the same. The size, bitrate and VMAF in the table are from the file of the last round. VP8, VP9 and H.265 gave the same file, byte for byte, in every run.
