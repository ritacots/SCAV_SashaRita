# Exercise 8 - Before refactoring

Measured on 22 December 2026 on `main`, after merging exercise 7.

Baseline commit: [`aed57678b6af0ae8c6e91f17628b3a6a62c430e4`](https://github.com/ritacots/SCAV_SashaRita/commit/aed57678b6af0ae8c6e91f17628b3a6a62c430e4).

The working tree was clean before measurement. No API code or project dependencies were changed.

## Lines of code (cloc 2.06)

We counted tracked production files in `P1/app`, `P1/services` and `P1/ffmpeg`, plus the root Dockerfile and `compose.yaml`. Tests in `P1/tests` were counted separately. Documentation, screenshots, dependencies, virtual environments, caches and generated files are excluded. The HTML count includes the CSS and JavaScript embedded in our two pages. cloc counts empty files as ignored.

| Language | Files | Blank | Comment | Code |
|---|---:|---:|---:|---:|
| Python (production) | 17 | 350 | 412 | 1569 |
| HTML | 2 | 77 | 12 | 1065 |
| Dockerfile | 2 | 11 | 12 | 26 |
| YAML (Compose) | 1 | 2 | 3 | 25 |
| **Production total** | **22** | **440** | **439** | **2685** |
| Python tests (separate) | 5 | 267 | 33 | 1089 |
| **Production + tests** | **27** | **707** | **472** | **3774** |

Python plus HTML accounts for 2634 production code lines. `P1/ffmpeg/video.py` alone has 595 Python code lines, making it the largest Python module.

Commands from the repository root (`cloc` installed temporarily as the official Perl script):

```bash
git ls-files P1/app P1/services P1/ffmpeg P1/Dockerfile P1/compose.yaml > /tmp/scav-ex8-tools/production-files.txt
git ls-files P1/tests > /tmp/scav-ex8-tools/test-files.txt
perl /tmp/scav-ex8-tools/cloc --list-file=/tmp/scav-ex8-tools/production-files.txt
perl /tmp/scav-ex8-tools/cloc --list-file=/tmp/scav-ex8-tools/test-files.txt
```

## Test coverage (pytest 9.2.0, pytest-cov 7.1.0)

From `P1/`:

```bash
docker compose run --build --rm api pytest
```

The run rebuilt the containers and executed all existing tests on Python 3.12.16. The project already configures `--cov=app --cov=services --cov-report=term-missing --cov-fail-under=70` in `pytest.ini`. Coverage is for the public API and its services. FFmpeg worker code runs in another container and is not included in this coverage percentage. The S1 tests are included because they are part of the existing P1 test suite; S1 source files outside P1 are excluded from cloc and radon.

| Test file | Passed |
|---|---:|
| `test_endpoints.py` | 14 |
| `test_jobs.py` | 37 |
| `test_s1.py` | 34 |
| `test_upload_limits.py` | 9 |
| `test_video.py` | 57 |
| **Total** | **151** |

```text
TOTAL                     495     26    95%
Required test coverage of 70% reached. Total coverage: 94.75%
151 passed, 1 warning in 4.37s
```

The warning was the existing Starlette TestClient deprecation warning about `httpx`. There were no test failures. Docker also reported two pre-existing orphan containers; they did not affect the test run.

| Module | Statements | Missed | Coverage |
|---|---:|---:|---:|
| `app/jobs.py` | 85 | 0 | 100% |
| `app/main.py` | 83 | 1 | 99% |
| `app/upload_limits.py` | 39 | 0 | 100% |
| `app/video.py` | 84 | 0 | 100% |
| `services/color.py` | 16 | 0 | 100% |
| `services/dct.py` | 22 | 0 | 100% |
| `services/dwt.py` | 8 | 0 | 100% |
| `services/entropy.py` | 30 | 0 | 100% |
| `services/ffmpeg.py` | 19 | 7 | 63% |
| `services/image_ops.py` | 46 | 17 | 63% |
| `services/metrics.py` | 6 | 0 | 100% |
| `services/minijpeg.py` | 27 | 0 | 100% |
| `services/video.py` | 30 | 1 | 97% |
| **Total** | **495** | **26** | **94.75%** |

## Cyclomatic complexity (radon 6.0.1)

From the repository root, using the temporary radon installation:

```bash
PYTHONPATH=/tmp/scav-ex8-tools P1/.venv/bin/python -m radon cc -s -a P1/app P1/services P1/ffmpeg -e '*/__pycache__/*,*/.venv/*'
```

```text
107 blocks (classes, functions, methods) analyzed.
Average complexity: A (3.02803738317757)
```

| Radon grade | Blocks |
|---|---:|
| A (1–5) | 89 |
| B (6–10) | 14 |
| C (11–20) | 4 |
| D–F (21+) | 0 |
| **Total** | **107** |

The 107 blocks comprise 86 functions, 14 methods and 7 class summaries. The total complexity of these blocks is 324. The average is 3.03, and the maximum is 16. The same production scope and Radon version should be used for the after measurement.

### Functions to review

| Function | Location | Complexity | Proposed improvement |
|---|---|---:|---|
| `job_status()` | `P1/app/jobs.py:68` | C (16) | Separate stale-job detection, progress calculation and result URLs. Preserve status values, deadlines and percentages. |
| `video_thumbnail()` | `P1/ffmpeg/video.py:354` | C (12) | Keep the upload and JPEG extraction in the endpoint and isolate frame selection by timestamp. Retain the timing and cover-art checks from exercise 7. |
| `video_gop()` | `P1/ffmpeg/video.py:456` | C (11) | Reuse `probe_path()` for the frame metadata and subprocess error handling, keeping its MOV input, 60-second timeout and response. |
| `make_ladder()` | `P1/ffmpeg/video.py:652` | C (11) | Simplify how the filter graph and each rendition's metadata are assembled. Preserve one FFmpeg run, cleanup on failure and the HLS keyframe alignment. |
| `video_encoders()` | `P1/ffmpeg/video.py:267` | B (9) | Lower priority. The code is already relatively small. |
| `package_version()` | `P1/ffmpeg/video.py:799` | B (9) | Lower priority. Keep segment and codec metadata calculations intact. |

### Repeated code and simpler alternatives

- Six video upload paths use the same `source.open("wb")` and `shutil.copyfileobj(file.file, target)` pattern: `encode_video`, `video_thumbnail`, `video_gop`, `package_video`, `ladder_video` and the FFmpeg `start_job`. `probe_video()` still reads the complete upload into memory. A shared upload-to-path helper could reduce duplication and make metadata uploads stream to disk. Background jobs must keep their temporary directory alive until the thread ends.
- `services/ffmpeg.py:process_image()` and `services/video.py:process_video()` and `get_encoders()` create HTTP clients and repeat timeout, connection and error-status handling. Reuse the common request logic while preserving each endpoint's status codes and error messages.
- `video_gop()` duplicates ffprobe subprocess execution and exception handling already present in `probe_path()`. `package_video()` duplicates FFmpeg execution present in `run_ffmpeg()`. Both could use the existing helpers with their current timeouts and operation-specific error messages. The image battle has a separate overall deadline and metric parsing, so it deserves special care.
- Public video routes repeat the construction of byte responses with a media type and a `Content-Disposition` download filename. A small response helper could remove repetitive lines while preserving every filename and content type.

The code is already mostly grade A. Start with the shared probe and upload logic, repeated HTTP error handling and `job_status()`. The thumbnail and ladder changes are worth doing only if we can preserve their verified behaviour. The first comparison should show measured code reduction and complexity alongside the full test results. Moving branches into helpers alone may reduce the maximum function score without reducing the total complexity; both should be reported.
