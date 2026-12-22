# Exercise 8 - Final results

Baseline: [`aed57678b6af0ae8c6e91f17628b3a6a62c430e4`](https://github.com/ritacots/SCAV_SashaRita/commit/aed57678b6af0ae8c6e91f17628b3a6a62c430e4). The refactoring is still in the working tree. Measured again on 22 December 2026 using exactly the scope and tools recorded in [before.md](before.md). The API, its services, the internal FFmpeg worker, the two HTML pages and the Docker and Compose files are the production scope. Tests are counted separately. Documentation, external libraries, videos, screenshots, generated files, caches and virtual environments are excluded from the measurements.

## Final comparison

| Metric | Before | After | Difference (after - before) |
|---|---:|---:|---:|
| Production files counted | 22 | 22 | 0 |
| Python code lines | 1569 | 1531 | -38 |
| HTML code lines | 1065 | 1065 | 0 |
| Dockerfile code lines | 26 | 26 | 0 |
| Compose YAML code lines | 25 | 25 | 0 |
| Production code lines | 2685 | 2647 | -38 |
| Production blank lines | 440 | 453 | +13 |
| Production comment lines | 439 | 439 | 0 |
| All production lines (code, comments and blanks) | 3564 | 3539 | -25 |
| Test code lines | 1089 | 1089 | 0 |
| Production + test code lines | 3774 | 3736 | -38 |
| Tests passed | 151 | 151 | 0 |
| Tests failed | 0 | 0 | 0 |
| Warnings | 1 | 1 | 0 |
| Covered scope statements | 495 | 486 | -9 |
| Missed statements | 26 | 18 | -8 |
| Test coverage (app + services) | 94.75% | 96.30% | +1.55 pp |
| Pytest duration (one run, s) | 4.37 | 4.38 | +0.01 |
| Radon blocks (classes, functions and methods) | 107 | 115 | +8 |
| Average complexity | 3.03 | 2.72 | -0.31 |
| Sum of block complexities | 324 | 313 | -11 |
| Maximum complexity | 16 | 11 | -5 |
| Grade-A blocks | 89 | 100 | +11 |
| Grade-B blocks | 14 | 14 | 0 |
| Grade-C blocks | 4 | 1 | -3 |
| Grade-D to F blocks | 0 | 0 | 0 |

There are eight more blocks and thirteen more blank lines because the refactoring introduced helpers. The total production code count and the sum of block complexities decreased. Pytest took 0.01 seconds longer in the last run; a single run does not establish a performance change. The 96.30% coverage applies to the public API and services, not the separate FFmpeg process. Both runs reported the existing Starlette TestClient deprecation warning.

## Tool outputs

Same cloc 2.06 file lists and commands as [before.md](before.md).

```text
Language                     files          blank        comment           code
-------------------------------------------------------------------------------
Python                          17            363            412           1531
HTML                             2             77             12           1065
Dockerfile                       2             11             12             26
YAML                             1              2              3             25
-------------------------------------------------------------------------------
SUM:                            22            453            439           2647
```

Tests only:

```text
Language                     files          blank        comment           code
-------------------------------------------------------------------------------
Python                           5            267             33           1089
-------------------------------------------------------------------------------
SUM:                             5            267             33           1089
```

Radon 6.0.1 with the same `cc -s -a` options and production directories:

```text
115 blocks (classes, functions, methods) analyzed.
Average complexity: A (2.7217391304347824)
```

| Highest-complexity function from the baseline | Before | After |
|---|---:|---:|
| `job_status()` | C (16) | B (8) |
| FFmpeg `video_thumbnail()` | C (12) | A (2) |
| FFmpeg `video_gop()` | C (11) | B (9) |
| `make_ladder()` | C (11) | B (6) |

The remaining grade-C function is `frame_index_at()` (11). It contains the thumbnail timestamp validation extracted from the route. No higher-grade blocks were introduced.

Final pytest output (Python 3.12.16, pytest 9.2.0, pytest-cov 7.1.0; `docker compose run --build --rm api pytest` from `P1/`):

```text
collected 151 items

tests/test_endpoints.py ..............                                   [  9%]
tests/test_jobs.py .....................................                 [ 33%]
tests/test_s1.py ..................................                      [ 56%]
tests/test_upload_limits.py .........                                    [ 62%]
tests/test_video.py .................................................... [ 96%]
.....                                                                    [100%]

TOTAL                     486     18    96%
Required test coverage of 70% reached. Total coverage: 96.30%
======================== 151 passed, 1 warning in 4.38s ========================
```

## Git diff statistics

The API-only output of `git diff --stat aed57678b6af0ae8c6e91f17628b3a6a62c430e4 -- P1`:

```text
 P1/app/jobs.py        |  49 ++++++-----
 P1/app/video.py       |  54 ++++--------
 P1/ffmpeg/jobs.py     |   7 +-
 P1/ffmpeg/server.py   |  22 +++--
 P1/ffmpeg/video.py    | 232 +++++++++++++++++++++++++-------------------------
 P1/services/ffmpeg.py |  47 ++++++----
 P1/services/video.py  |  48 +++--------
 7 files changed, 217 insertions(+), 242 deletions(-)
```

Git counts physical lines, including comments and blanks. The API diff has 217 insertions and 242 deletions, a net reduction of 25 physical lines. The cloc reduction is 38 code lines. Detailed changes and the first round of before/after real-video results are in [after.md](after.md).

## Final live checks

After rebuilding with `docker compose up --build -d`, we repeated the same 24 live scenarios and 18 thumbnail regression requests described in [after.md](after.md). All passed again. The `/` and `/player` HTML hashes, image resize/chroma, thumbnail, S2 resize/chroma/motion/histogram/package, H.265 and GOP hashes matched the baseline. The metadata, track count, encoder list and JPEG battle JSON also matched. VP8 and VP9 kept the same sizes and stream metadata, with different binary hashes. AV1 remained 640 × 360 with three AAC tracks; its size was 3,315,002 B (3,320,393 B before). The ladder completed in 14.34 s with all four resolutions and the same configured target bitrates. Its four output sizes were 12,027,229 B, 6,833,035 B, 3,594,051 B and 2,221,599 B. HLS had four variants of ten segments, each 20 seconds long, and bandwidth values varied with encoded segment sizes. Both the background AV1 conversion and ladder job finished at 100%, in 19.64 and 1.53 seconds respectively. The earlier command comparison confirmed that the ladder's actual FFmpeg arguments were unchanged. We did not claim byte-for-byte identical results for the variable encodes.

Additional checks with `P2/videos/bbb_1080_20s.mp4`:

| Request | HTTP | Result | Time (s) |
|---|---:|---|---:|
| `POST /video/info` | 200 | H.264, 1920 × 1080, 24 fps, 8261772 bit/s, 20 s | 0.35 |
| `POST /video/tracks` | 200 | 2 tracks (H.264 + AAC) | 0.24 |
| `POST /video/gop` | 200 | 480 frames (3 I, 128 P, 349 B) | 3.42 |
| `POST /video/resize` (320 × 180) | 200 | H.264 + AAC, yuv420p, 24 fps, 20.01 s, 851860 B | 1.63 |
| `POST /video/thumbnail` (5.01 s) | 200 | JPEG, 1920 × 1080, 423684 B | 4.12 |
| Thumbnail (20 s) | 400 | Outside the video duration | — |
| Resize with negative width | 422 | Invalid parameters | — |
| Convert with codec h264 | 422 | Invalid codec | — |
| `GET /docs` | 200 | API available | — |

## Final checklist

| Check | Result |
|---|---|
| ✅ Changed files | Seven related Python API files, P2 README/PROMPTS and three Exercise 8 Markdown files. GUI, Docker configuration and test files unchanged. |
| ✅ Videos and large files | No new/staged video files, no new file over 1 MB. No staged files. |
| ✅ Secrets | No `.env` files or hardcoded secret pattern matches in the changes. |
| ✅ Tests | 151 passed, 0 failed, 96.30% coverage. |
| ✅ Live verification | All 24 scenarios and 18 thumbnail checks completed again; 1080p smoke tests and invalid inputs behaved as expected. |
| ✅ Code rules | No added Python lines over 79 characters, new subprocess calls or debug prints. Reused the existing safe subprocess helpers. |
| ✅ Documentation | README and PROMPTS updated, all local README links exist and no TODO remains in the Exercise 8 prompt log. |
| ✅ Git diff | `git diff --check` passes. The refactoring remains uncommitted. |

The existing two orphan Docker containers were reported during the builds. They did not affect the results.

Suggested commit message: `P2 ex8: refactor API`.

Files for the future commit:

```bash
git add P1/app/jobs.py P1/app/video.py P1/ffmpeg/jobs.py P1/ffmpeg/server.py P1/ffmpeg/video.py P1/services/ffmpeg.py P1/services/video.py P2/README.md P2/PROMPTS.md P2/ex8/before.md P2/ex8/after.md P2/ex8/results.md
```

## Complete tracked Git diff

Final output of `git diff --stat aed57678b6af0ae8c6e91f17628b3a6a62c430e4`. The three new, untracked Exercise 8 Markdown files do not appear in Git's tracked diff until added.

```text
 P1/app/jobs.py        |  49 ++++++-----
 P1/app/video.py       |  54 ++++--------
 P1/ffmpeg/jobs.py     |   7 +-
 P1/ffmpeg/server.py   |  22 +++--
 P1/ffmpeg/video.py    | 232 +++++++++++++++++++++++++-------------------------
 P1/services/ffmpeg.py |  47 ++++++----
 P1/services/video.py  |  48 +++--------
 P2/PROMPTS.md         |  65 ++++++++++++++
 P2/README.md          |  53 ++++++++++++
 9 files changed, 335 insertions(+), 242 deletions(-)
```
