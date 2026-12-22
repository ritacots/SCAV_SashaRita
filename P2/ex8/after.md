# Exercise 8 - Refactoring results

Refactored working tree based on [`aed5767`](https://github.com/ritacots/SCAV_SashaRita/commit/aed57678b6af0ae8c6e91f17628b3a6a62c430e4). No commit was made. The same cloc, radon and pytest commands and source scope from [before.md](before.md) were used.

## Changes

- `P1/ffmpeg/video.py` now has one `save_upload()` helper for streaming uploads to disk. The metadata routes and the internal image and job handlers also use it. Temporary paths stay inside the existing temporary directories and the job thread still owns its uploaded file until it finishes.
- `probe_path()` supports choosing frame fields and a timeout, so `/video/gop` reuses it with the original MOV format and 60-second timeout. `run_ffmpeg()` accepts specific error messages so video packaging and image processing can reuse it without changing their commands or HTTP errors. The image battle keeps its existing deadline and metrics code.
- `services/ffmpeg.py` provides `request_ffmpeg()`. The video, image and encoder-list clients reuse its handling of timeouts, connection failures and unsuccessful responses. Their original status codes and messages are preserved.
- `P1/app/video.py` uses `download_response()` to set the existing media types and download filenames in one place.
- `P1/app/jobs.py` separates deadline checks and progress calculation from the final job response. It keeps the old 60-second stale timeout, total deadline and 99.9% cap.
- The thumbnail route delegates the presentation-time selection to `frame_index_at()`, and the ladder reads each rendition's output metadata through `rendition_info()`. The first-video-stream lookup is shared by the legacy metadata and ladder operations. Their validation and encoding settings are preserved.

## Metrics

| Metric | Before | After | Difference |
|---|---:|---:|---:|
| Production Python code lines | 1569 | 1531 | -38 |
| HTML code lines | 1065 | 1065 | 0 |
| Dockerfile and YAML code lines | 51 | 51 | 0 |
| Total production code lines | 2685 | 2647 | -38 |
| Test code lines | 1089 | 1089 | 0 |
| Tests passed | 151 | 151 | 0 |
| Coverage (app and services) | 94.75% | 96.30% | +1.55 percentage points |
| Radon blocks (includes classes) | 107 | 115 | +8 |
| Mean complexity | 3.03 (A) | 2.72 (A) | -0.31 |
| Sum of Radon block complexities | 324 | 313 | -11 |
| Maximum complexity | 16 (C) | 11 (C) | -5 |
| Grade-C blocks | 4 | 1 | -3 |

| Function | Before | After |
|---|---:|---:|
| `job_status()` | C (16) | B (8) |
| FFmpeg `video_thumbnail()` | C (12) | A (2) |
| FFmpeg `video_gop()` | C (11) | B (9) |
| `make_ladder()` | C (11) | B (6) |

The frame-selection helper `frame_index_at()` still has complexity C (11). It isolates the timestamp calculation from the route without removing the checks that exercise 7 required. The total complexity decreased as well as the average, even though there are eight more blocks. This avoids claiming a reduction based only on splitting functions.

The full Docker Compose test suite passed again:

```text
TOTAL                     486     18    96%
Required test coverage of 70% reached. Total coverage: 96.30%
151 passed, 1 warning in 4.13s
```

The same Starlette deprecation warning remains. No existing tests were changed.

## Live API checks

We made the same 24 requests or job sequences before and after the refactor, using the running Docker Compose API at `http://localhost:8000`. We used `S2/videos/bbb_20s.mp4` (640 × 360, 24 fps, 20 s, three audio tracks), `P2/videos/bbb_1080_20s.mp4` for the ladder, and `S1/kodim23.png` for image checks. The binary responses were inspected with local ffprobe and compared by SHA-256, size, duration, stream codec, pixel format and dimensions. For example, from the repository root:

```bash
curl -fsS -F 'file=@S2/videos/bbb_20s.mp4' -F width=320 -F height=180 http://localhost:8000/video/resize -o /tmp/ex8-resized.mp4
ffprobe -v error -show_entries stream=codec_name,codec_type,width,height,pix_fmt,channels:format=duration -of json /tmp/ex8-resized.mp4
curl -fsS -F 'file=@P2/videos/bbb_1080_20s.mp4' http://localhost:8000/video/ladder
```

All requests returned HTTP 200 (202 for starting background jobs). Both page responses (`/` and `/player`) had the same SHA-256 as before. `/health` and `/video/encoders` returned the same JSON.

| Feature | Refactored result | Time (s) | Comparison |
|---|---|---:|---|
| Video resize | H.264, 320 × 180, 3 AAC tracks, 1,335,165 B | 1.27 | Same hash |
| Video chroma 4:2:2 | H.264, 640 × 360, yuv422p, 2,260,113 B | 1.53 | Same hash |
| Motion | H.264, 640 × 360, 5,656,243 B | 1.46 | Same hash |
| Histogram | H.264, 256 × 636, 1,415,677 B | 1.52 | Same hash |
| Thumbnail at 5.01 s | JPEG, 640 × 360, 61,186 B | 0.52 | Same hash |
| Package | H.264 + AAC mono, MP3 stereo, AC3 stereo, 20.022 s, 2,305,001 B | 0.89 | Same hash |
| Info and tracks | H.264, 640 × 360, 24 fps, 20.022 s, 4 tracks | — | Same JSON |
| GOP | 480 frames: 3 I, 122 P, 355 B | 0.36 | Same JSON hash |
| VP8 at 1000 kbit/s | WebM, 640 × 360, 3 Opus tracks, 3,320,737 B | 4.05 | Same size and metadata, different hash |
| VP9 at 1000 kbit/s | WebM, 640 × 360, 3 Opus tracks, 3,289,941 B | 3.79 | Same size and metadata, different hash |
| H.265 at 1000 kbit/s | MP4, 640 × 360, 3 AAC tracks, 3,240,902 B | 39.14 | Same hash |
| AV1 at 1000 kbit/s | MP4, 640 × 360, 3 AAC tracks, 3,313,224 B | 19.29 | Same stream metadata, size before was 3,320,393 B |
| Ladder | 1080p/720p/480p/360p, 5000/2800/1400/800 kbit/s | 13.52 | Same resolutions and target bitrates, slightly different file sizes |
| HLS | 4 variants, 10 segments each, 24 fps, 20 s | 0.86 | Same structure, bandwidth values reflect actual segment sizes |
| Background AV1 conversion | Done, 100%, 640 × 360, 3,313,024 B | 19.51 | Same codec, streams, duration and state, slightly different size |
| Background ladder | Done, 100%, 360p + HLS, 10 segments | 1.53 | Same state and output structure, slightly different size and bandwidth |
| Image resize (factor 4) | PNG, 192 × 128, 65,460 B | 0.26 | Same hash |
| Image chroma | PNG, 768 × 512, 764,041 B | 0.24 | Same hash |
| JPEG/JPEG2000 battle | 11,137/11,174 B, PSNR 32.33/36.34 dB | — | Same JSON |

The 1080p ladder's after sizes were 12,014,095 B, 6,834,437 B, 3,607,689 B and 2,221,183 B. The before sizes were 12,015,634 B, 6,843,378 B, 3,605,766 B and 2,217,926 B. To verify that the variation was not caused by changing the default encoding settings, we compared the actual FFmpeg argument lists produced by `make_ladder()` before and after with the same simulated 1080p metadata and output paths. The lists, timeout and progress arguments were identical. The ASTs of `encode_args`, `convert_options`, `ladder_versions`, `version_args`, `package_version` and `hls_video` also matched exactly.

We reran all 18 timeline and invalid-input thumbnail checks from [Exercise 7](../ex7/review_test.py). All passed, including a delayed video track, a high-precision time base, audio that outlasts the video, a cover image, and off-grid and low-FPS frame selection.

The GUI source files were not edited. The refactored work remains uncommitted.
