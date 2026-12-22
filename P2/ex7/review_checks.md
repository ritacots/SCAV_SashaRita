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

## Second CodeRabbit review

CodeRabbit finished its [second review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6468166919) of commit `6082522` on 22 December at 20:46 UTC. GitHub marked the check successful. Merge risk decreased from moderate to low. The security architecture risk was low, with partial coverage. The complete response is saved in [coderabbit_second_review.json](coderabbit_second_review.json).

We accepted the suggestion to explicitly check JPEG format in the live test. The additional timeline findings were reproduced against the running API before addressing them:

| Input | Timestamp (s) | Before | After |
|---|---:|---|---|
| Video starts at 2 s and ends at 6 s | 0 | 400 | 400 |
| Same delayed video | 2 | 200 | 200 |
| Same delayed video | 5 | 400 | 200 |
| Same delayed video | 6 | 400 | 400 |
| 25 fps video with time base 1/1000000000 | 0 | 400 | 200, red |
| Same high-precision video | 0.01 | 200, red | 200, red |
| Same high-precision video | 0.04 | 200, red | 200, blue |
| MKV with one second of video and four seconds of audio | 0.5 | 200 | 200 |
| Same MKV | 2 | 200 | 400 |

Codex reused `probe_path()` with an optional selected stream to obtain the real frame timestamps and durations. It compares times in the source time base, accounts for the container start and uses the selected frame number to extract one JPEG. It checks the last frame duration before returning an image. If the last frame duration and stream duration are unavailable, it returns 400 because the end cannot be established. Probing frames adds processing time, but the normal API timeouts still allow up to 20 seconds for each probe and the final extraction.

All 18 live regression requests passed, including explicit JPEG format and pixel checks. The regular BBB video was checked again:

| Timestamp (s) | HTTP | Frame | PSNR (dB) | Request time (s) |
|---|---:|---:|---:|---:|
| 0 | 200 | 0 | 37.86 | 0.62 |
| 5 | 200 | 120 | 40.52 | 0.55 |
| 5.01 | 200 | 120 | 40.52 | 0.54 |
| 19.99 | 200 | 479 | 40.55 | 0.66 |

The 20 s and 21 s requests returned 400, and -1 s returned 422. The full Docker Compose pytest suite passed 151 tests with 94.75% coverage again.
