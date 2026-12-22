# Exercise 6 - Browser test results

Made with [gui_test.mjs](gui_test.mjs) (headless Chrome 158.0.8127.108, window 1280 × 900, upload limited to 50 Mbit/s with the DevTools protocol). Input: `P2/videos/bbb_1080_20s.mp4` (20.0 MB, 1920 × 1080, H.264, 20 s). All raw values are in [gui_test.json](gui_test.json); the script saves about 30 screenshots, and we kept the 8 below in this folder; the console output is in `gui_test.log` and `gui_test_rerun.log`.

Run with the API up (`docker compose up --build -d` in `P1/`), from the repository root:

```bash
node P2/ex6/gui_test.mjs
CHROME_FLAGS=--disable-features=PlatformHEVCDecoderSupport node P2/ex6/gui_test.mjs h265_no_hevc
```

## Convert (bitrate 2000 kbit/s)

| Codec | File chosen by | FFmpeg % values seen | Processing time | Plays in Chrome | ffprobe of the output (in the FFmpeg container) | Download |
|---|---|---|---|---|---|---|
| VP8 | drag and drop | 36 | 17.8 s | yes, 1920 × 1080 | vp8 + opus, WebM, 1920 × 1080, 20.018 s, 5,427,911 B, 2169 kbit/s | 200 `video/webm` |
| VP9 | file dialog | 39 | 20.0 s | yes, 1920 × 1080 | vp9 + opus, WebM, 1920 × 1080, 20.018 s, 5,437,004 B, 2173 kbit/s | 200 `video/webm` |
| H.265 | file dialog | 38 | 19.2 s | yes, 1920 × 1080 (`canPlayType` "probably") | hevc (tag `hvc1`) + aac, MP4, 1920 × 1080, 20.011 s, 4,971,012 B, 1987 kbit/s | 200 `video/mp4` |
| AV1 | file dialog | 30 | 20.0 s | yes, 1920 × 1080 | av1 (tag `av01`) + aac, MP4, 1920 × 1080, 20.011 s, 5,225,563 B, 2089 kbit/s | 200 `video/mp4` |

- "FFmpeg % values seen": how many different percentages the bar showed during the encode (read every 250 ms). They went up from 2.5% to 99.9% and then 100% when the job ended: the bar follows `out_time_us` of FFmpeg's `-progress`, it is not a timer.
- Upload of the 20 MB file at 50 Mbit/s: about 3.5 s, from 5% to 100% in steps of 5-9%.
- Processing time = from the start of the job in the FFmpeg service to its end (the upload is not included).
- The VP9 file is byte for byte the same size as the one from the synchronous `POST /video/convert` (5,437,004 B, 18.3 s): both run the same command.

### H.265 in a browser without an HEVC decoder

Chrome 158 on this PC plays H.265, so we turned its decoder off with `--disable-features=PlatformHEVCDecoderSupport`. Then `canPlayType('video/mp4; codecs="hvc1.1.6.L120.90, mp4a.40.2"')` is `""`, and the `<video>` only decodes the audio (video width 0). The page hides the player, shows "This browser can't play H.265 (HEVC) video" and keeps the download button ([h265_no_hevc_result.png](h265_no_hevc_result.png)).

## Streaming ladder

- Upload 3.9 s, then "Encoding 4 versions" from 4.6% to 100%, then "Packaging HLS (2 s segments)" (seen in the [demo GIF](demo.gif)), done in 21.5 s (21.7 s in the first run).
- The result shows our HLS player of exercise 5 in an iframe (`/player?job=<id>&embed=1`). After 5 s it played 1080p (Auto); clicking 360p showed 360p (video height 360) about 4 s later.
- ffprobe of the 4 MP4s: H.264 High, 1920 × 1080 (4712 kbit/s), 1280 × 720 (2674 kbit/s), 854 × 480 (1426 kbit/s), 640 × 360 (889 kbit/s), all 20.011 s. `master.m3u8` lists the 4 versions with `CODECS="avc1.640028,mp4a.40.2"`, ... as in exercise 5.

## Errors

| Case | What we did | What the page showed |
|---|---|---|
| Not a video | text file named `not_a_video.mp4` | after 0.26 s: "That doesn't look like a video" (API 400) |
| Image | 1 × 1 PNG | the same (ffprobe sees a `png_pipe` image, which the FFmpeg service refuses) |
| Too big | 40 MB file, dropped on the page | "40.0 MB of 32 MB · too big" in red, Start disabled ("File too big"), nothing uploaded |
| Too big, page check skipped | the same 40 MB sent with `fetch()` from the page | API answered **413** `{"detail":"Upload is too large"}` |
| Server busy | 2 AV1 jobs started outside the page, then Start | "The monster is busy" (API 503). `POST /video/info` also got 503 meanwhile. The 2 jobs ended (done, 46-47 s) and then the page could start a job again. |
| FFmpeg not available | `docker compose stop ffmpeg`, open the page | red "FFmpeg offline" label and banner; Start → "FFmpeg is not available" (API 502). Then `docker compose start ffmpeg`. |
| FFmpeg dies in the middle | AV1 job; at 30% `docker compose restart ffmpeg` | the bar stayed at 41.7% while nothing was written, and 61.4 s after the restart: "FFmpeg failed: The FFmpeg service stopped during the job". The bar turned red ("Stopped at 41.7% of the encode"). |

## What looked wrong in the screenshots, and the fix

1. The Start button touched the upload bar → space above the bars.
2. Facts said "VP8 + opus", "WEBM" and "2000 kbit/s video" on two lines → "VP8 + Opus", "WebM", "Target (video): 2000 kbit/s".
3. The ladder iframe had a big empty space above and below the player (an empty error line and a fixed 600 px height) → the empty error line is hidden in embed mode and the page sets the iframe height to the player's height.
4. After an error, the status still said "FFmpeg is checking the file…" and the FFmpeg bar kept its moving stripes at 41.4% → the status says where it stopped and the bar turns red and stops.
5. A 39-byte file was shown as "0.0 MB" → small files are shown in KB.

## Not tested

- Other browsers (Firefox, Safari), and a real mouse drag from the Windows Explorer (the drop was simulated with `Input.dispatchDragEvent`, the dialog with `DOM.setFileInputFiles`).
- A slow upload over a real network (the upload was throttled by Chrome).
- Long videos close to the 300 s FFmpeg timeout and the 660 s job deadline (only the "no progress for 60 s" case was tested live; the deadline is covered by a unit test).

## Screenshots kept

| File | What it shows |
|---|---|
| [vp8_progress.png](vp8_progress.png) | the two bars during a VP8 encode (35.6%, 7.1 of 20.0 s, 1.36x) |
| [h265_result.png](h265_result.png) | a converted result: player, codec, resolution, size, duration, bitrate, time, download |
| [h265_no_hevc_result.png](h265_no_hevc_result.png) | H.265 in a Chrome without HEVC decoder: message and download button |
| [not_video_error.png](not_video_error.png) | a text file named `.mp4` |
| [too_big_error.png](too_big_error.png) | a 40 MB file, refused before the upload |
| [busy_error.png](busy_error.png) | 2 jobs already running (503) |
| [ffmpeg_down_error.png](ffmpeg_down_error.png) | FFmpeg container stopped: banner and error (502) |
| [restart_error.png](restart_error.png) | FFmpeg restarted during an AV1 job: failed, red bar at 41.7% |

The demo of AV1 and the ladder in a normal Chrome is [demo.gif](demo.gif).
