# CodeRabbit verification

22 December 2026. Codex tested the existing implementation on the running API at `http://localhost:8000/video/thumbnail` after the [CodeRabbit review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6467266616). The Docker Compose API and FFmpeg services were already running. Synthetic input files were generated with local FFmpeg in temporary directories, using 64 × 64 solid-colour frames. Each upload used a multipart POST with `file` and `timestamp`. Successful JPEGs were checked with Pillow at pixel (32, 32).

| Input | Timestamp (s) | HTTP | Actual result |
|---|---:|---:|---|
| Audio-only MP3 with yellow attached cover | 0 | 400 | FFmpeg could not process the video |
| Audio-only M4A with yellow attached cover | 0 | 200 | JPEG, RGB (254, 255, 0) |
| 25 fps video, first frame red and later frames blue | 0 | 200 | JPEG, RGB (254, 0, 0) |
| Same 25 fps video | 0.01 | 200 | JPEG, RGB (1, 0, 254) |
| Same 25 fps video | 0.04 | 200 | JPEG, RGB (1, 0, 254) |
| Four-second red video at 0.5 fps | 3.5 | 400 | FFmpeg could not process the video |

The M4A confirms that embedded cover art can be accepted as a video. At 25 fps the first frame is displayed for 0.04 seconds, so the blue result at 0.01 seconds confirms the off-grid timestamp issue. In the 0.5 fps video, the last frame begins at 2 seconds and is still shown at 3.5 seconds, but the request fails.

The previous test suite passed 151 tests with 94.75% coverage. These additional live requests were performed after that test run. The code was not changed during the documentation step.

Original reviewer comments: [cover art](https://github.com/ritacots/SCAV_SashaRita/pull/2#discussion_r5022934540), [off-grid timestamps](https://github.com/ritacots/SCAV_SashaRita/pull/2#discussion_r5022934617), [low FPS](https://github.com/ritacots/SCAV_SashaRita/pull/2#discussion_r5022934631).

## After the fixes

The worker now reuses the same moving-video-stream validation as background jobs. It maps the selected stream by index and uses the source time base to stop after the requested frame, keeping the last JPEG written. This avoids the one-second fallback. The first implementation formatted very small durations in scientific notation, which FFmpeg 5.1 rejected (`Invalid duration specification for t: 7.8125e-05`). Formatting the duration as a decimal fixed the error.

From the repository root, `P1/.venv/bin/python P2/ex7/review_test.py` passed all nine requests:

| Input | Timestamp (s) | HTTP | Result |
|---|---:|---:|---|
| Audio-only M4A with cover | 0 | 400 | Rejected |
| JPEG image | 0 | 400 | Rejected |
| 25 fps clip | 0 | 200 | Red |
| 25 fps clip | 0.01 | 200 | Red |
| 25 fps clip | 0.03999 | 200 | Red |
| 25 fps clip | 0.04 | 200 | Blue |
| 0.5 fps clip | 3.5 | 200 | Red |
| 0.5 fps clip | 4 | 400 | Rejected |
| 0.5 fps clip | -1 | 422 | Rejected |

The 640 × 360 BBB clip returned the following JPEGs. PSNR was measured in RGB against the independently extracted source frame.

| Timestamp (s) | HTTP | Frame | PSNR (dB) | Request time (s) |
|---|---:|---:|---:|---:|
| 0 | 200 | 0 | 37.86 | 0.32 |
| 5 | 200 | 120 | 40.52 | 0.33 |
| 5.01 | 200 | 120 | 40.52 | 0.32 |
| 19.99 | 200 | 479 | 40.55 | 0.65 |

20 and 21 seconds returned 400, and -1 second returned 422. `docker compose run --build --rm api pytest` passed 151 tests with 94.75% coverage (one existing Starlette deprecation warning).

The worker's extraction timeout is now 40 seconds. Decoding up to the requested point costs more than seeking directly, especially with long videos.

The [second review request](https://github.com/ritacots/SCAV_SashaRita/pull/2#issuecomment-7965430720) was posted at 19:52 UTC. CodeRabbit reported `Review limit reached` and `Next included review available in 41 minutes.` The PR remains open.
