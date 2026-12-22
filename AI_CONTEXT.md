# SCAV - AI coding agent context

Read this file before any task. It is shared by Claude Code (`CLAUDE.md`) and Codex (`AGENTS.md`).

## Project

This repository contains S1 (JPEG exercises), P1 (JPEG as a Service), S2 (MPEG-4 Lab) and P2 (Codec Wars & the Monster API). All the code lives in `P1/`. Every practice extends the same FastAPI service. Keep the existing endpoints and their tests working.

## Architecture

- `P1/app/main.py`: public FastAPI app on port 8000 (image endpoints, upload limits).
- `P1/app/video.py`: public `/video/` routes. Each route forwards the upload with `process_video(operation, file, options, timeout=...)` from `P1/services/video.py` and returns the result.
- `P1/ffmpeg/server.py` and `P1/ffmpeg/video.py`: internal FFmpeg service on port 8001. FFmpeg and ffprobe run only in this container. `encode_video()` and `probe_path()` in `ffmpeg/video.py` are the shared helpers: reuse them instead of writing new subprocess code.
- `P1/compose.yaml`: starts both containers. The API is bound to `127.0.0.1:8000`. Both containers run as non-root with all capabilities dropped. The `media` volume is mounted at `/data` (writable in `ffmpeg`, read-only in `api`); both Dockerfiles create `/data` owned by user 10001 so a new volume is writable without root.
- `P1/app/upload_limits.py`: request size and concurrency limits. A new video route is only limited if its path is added to `VIDEO_ROUTES` in `P1/app/video.py`.
- The FFmpeg container (Debian FFmpeg 5.1) has `libx264`, `libvpx` (VP8), `libvpx-vp9`, `libx265`, `libsvtav1`, `libaom-av1` and `librav1e`. It does **not** have `libvmaf` (only `vmafmotion`).

## Rules

1. Python only for the backend. Comment the code so a student can follow it, follow PEP8 and keep new lines at most 79 characters. Exception: a long URL in a comment stays on one line, so the link works, with `# noqa: E501` at the end.
2. Reuse before writing: extend the existing helpers with optional parameters instead of copying them. Existing routes must behave exactly as before.
3. Run FFmpeg and ffprobe with `subprocess.run`, argument lists, `check=True`, a timeout and a `TemporaryDirectory`. Never build shell strings and never use the uploaded filename in a path.
4. Set the timeouts for each operation. AV1, VP9 and the 1080p ladder take much longer than the S2 operations: measure one run and set the timeout with a margin, both in the FFmpeg service and in `process_video`.
5. Return the right media type: `video/webm` for VP8/VP9 (WebM), `video/mp4` for H.264, H.265 and AV1 (MP4). Tag H.265 in MP4 with `-tag:v hvc1` so browsers can play it.
6. If you copy code or a command from the internet, cite the URL in a comment.
7. New modules must be copied by the Dockerfiles (`P1/Dockerfile`, `P1/ffmpeg/Dockerfile`) and not excluded by `P1/.dockerignore`.
8. Never run containers as root (`docker compose exec -u root` is not allowed). On Git Bash, set `MSYS_NO_PATHCONV=1` before commands that pass container paths such as `/tmp/...`.
9. Do not write the analysis of P2 exercise 3 (Codec Wars: "when is AV1 worth it?") or the reflection of P2 exercise 10. The students write those without AI. You may produce the measurements, tables and charts.
10. Do not commit, push or open pull requests unless asked. When asked to commit, make one small commit per step with a clear message.
11. Never add video files to Git. They are ignored by `.gitignore`.
12. Stream uploads to disk with `shutil.copyfileobj` (as `/gop`, `/package` and `encode_video()` do). 1080p clips are too big to read into memory with `file.file.read()`.

## Errors we had before (do not repeat them)

| Practice | What went wrong | Rule now |
|---|---|---|
| S2 ex 7 | The agent suggested `-debug vis_mb_type`, which was removed from FFmpeg. The command failed. | Check options with `ffmpeg -h filter=<name>` or `ffmpeg -h encoder=<name>` **inside the container** (FFmpeg 5.1) before using them. |
| S2 ex 10 | Claude Code deleted a file with `docker compose exec -u root`. | Never run as root in the containers. |
| S2 ex 10 | Git Bash turned `/tmp/check.mp4` into a Windows path ("Protocol not found"). | Use `MSYS_NO_PATHCONV=1`. |
| S2 ex 10 | Codex copied the `/info` parsing code although the prompt said not to, and wrote a 108-character line. | Reuse by calling helpers, not by copying. Keep lines at most 79 characters. |
| P1 | Port 8000 was taken by an old standalone `practice1-api` container. | Run `docker compose ps` and `docker ps` first, and stop only containers you started. |
| P1 | After `requirements.txt` changed, the old image had no `httpx`. | Always use `--build` after changing dependencies or Dockerfiles. |
| P1 | A long command pasted in PowerShell was split over two lines and failed. | Give us commands on one line, or say which shell they are for. |

## P2 progress

Exercises 1 to 7 are done (agent setup, codec converter, Codec Wars, encoding ladder, HLS streaming, Monster API website, AI pipeline).

- `GET /video/encoders`: says which of VP8, VP9, H.265 and AV1 the FFmpeg container can encode. No upload, so it does not use `process_video` and is not in `VIDEO_ROUTES`. Client: `get_encoders()` in `P1/services/video.py` (502 if FFmpeg is down, 504 on timeout).
- `POST /video/convert`: `file`, `codec` (`vp8`, `vp9`, `h265`, `av1`) and `bitrate` (100-20000 kbit/s). VP8/VP9 give WebM with Opus, H.265/AV1 give MP4 with AAC; all audio tracks are kept and any input container works. One pass. VP9 uses `-deadline realtime`, CBR and `-g 240 -keyint_min 240` to stay within 5% of the bitrate. Timeouts: 300 s (FFmpeg) and 320 s (API).
- `encode_video()` has new keyword-only options: `input_format` (`None` lets FFmpeg detect the format), `video_args`, `audio_codec`, `container` (`mp4` or `webm`) and `timeout`. The defaults give the S2 command (H.264 CRF 23, AAC, MP4), so the S2 routes did not change.
- Codec Wars (`P2/ex3/codec_wars.py`) runs with the **local FFmpeg 9.0.2**, which has `libvmaf`. VMAF pairs the frames by number (`settb=1/24,setpts=N` on both inputs), because WebM timestamps are rounded to milliseconds and pairing by timestamp compared the wrong frames. Encoding times are the median of 3 runs.
- `POST /video/ladder`: `file` only. H.264 + AAC 128k stereo MP4 versions 1080p/720p/480p/360p at 5000/2800/1400/800k (capped VBR, `-maxrate` 1.1x), from one FFmpeg run (`split`). Skips versions taller than the source; caps the bitrate at the source (video bitrate, else file bitrate, else ladder value). IDR keyframe every 2 s in all versions (`-force_key_frames`, `-forced-idr 1`, `-sc_threshold 0`). Saved in `/data/ladder/<job_id>/<name>.mp4`; returns JSON with one `/media/...` URL per version (the API serves `/data` at `/media`). FFmpeg calls go through `run_ffmpeg()`; `probe_path()` takes an optional `input_format` (`None` = detect). Timeouts 300 s / 320 s; about 15 s for the 1080p clip. Results in `P2/ex4/`.
- `POST /video/hls`: form field `job_id` (pattern `^[0-9a-f]{32}$`, else 422; 404 if no ladder). No upload: `process_video("hls", None, ...)` sends only the form. The FFmpeg service copies each ladder MP4 (`-c copy`) to 2 s MPEG-TS segments and writes `master.m3u8` itself, in the same folder: BANDWIDTH = RFC 8216 peak of the segment sizes, AVERAGE-BANDWIDTH, RESOLUTION, FRAME-RATE and CODECS read from the SPS (`h264_codec()`; `run_ffmpeg()` returns the process). About 1 s. Timeouts 30 s per FFmpeg run / 400 s in the API. `/media` serves `.m3u8` as `application/vnd.apple.mpegurl` and `.ts` as `video/mp2t`.
- `GET /player` (`P1/app/player.html`, copied via `.dockerignore`): hls.js 1.7.5 from jsDelivr with SRI. Small buffer (`maxBufferLength` 4), own loop on `ended` that flushes the buffer (the `loop` attribute replayed stale segments), Auto uses `hls.nextLevel = -1`. Results and test scripts in `P2/ex5/`. `embed=1` hides the title and the form (used in an iframe by the website).
- `GET /` (`P1/app/index.html`): the Monster API website, plain HTML/CSS/JS, no external files. Upload (click or drag, 32 MB checked in the page), Convert or Streaming ladder, Upload and FFmpeg progress bars, result player, facts and download, clear error messages (413, 400, 503, 502, failed job), and a message if the browser cannot play the codec.
- Background jobs: `POST /video/jobs` (`file`, `operation` `convert`|`ladder`, `codec` and `bitrate` for convert; 202 + `job_id`; in `VIDEO_ROUTES`) and `GET /video/jobs/{job_id}` (`state`, `stage`, `percent`, `speed`, `result` with `/media` URLs). The FFmpeg service (`P1/ffmpeg/jobs.py`) checks the input with ffprobe, runs the job in a thread and writes `status.json` + `progress.txt` (FFmpeg `-progress`) in `/data/jobs/<job_id>/`; ladder jobs use the same id in `/data/ladder/` and then run `hls_video()`. The API (`P1/app/jobs.py`) reads these files and reports a job failed after 60 s without progress or 660 s in total. Running jobs keep one of the 2 video slots (`UploadLimits(also_active=running_jobs)`). Reused helpers: `encode_args()`, `convert_options()`, `make_ladder()`, `run_ffmpeg(progress=...)`, `ladder_urls()`, `hls_urls()`. Browser test and results in `P2/ex6/` (`gui_test.mjs`, `results.md`, `demo.gif`).

- `POST /video/thumbnail`: multipart `file` and finite `timestamp` in seconds (>= 0), returns an original-resolution JPEG. Reuses `process_video()`, `moving_video_stream()`, `probe_path()` (optional `frame_stream` to inspect real frame timestamps and durations) and `run_ffmpeg()`. Rejects still images, attached cover art and timestamps outside the moving-video track. Three worker calls have 20 s timeouts and the API has 65 s. Exercise 7: [PR #2](https://github.com/ritacots/SCAV_SashaRita/pull/2), reviewed by CodeRabbit, 18 live checks in `P2/ex7/review_test.py`, 151 pytest tests and 94.75% coverage.

## Documentation

- P2 documentation: `P2/README.md`. Prompts and agent logs: `P2/PROMPTS.md`. Screenshots and small result files: `P2/exN/`.
- Input and output videos: `P2/videos/` (local only). The test clip is `P2/videos/bbb_1080_20s.mp4` (1920 x 1080, H.264, 24 fps, 20 s, about 8.3 Mbit/s, with AAC audio). The 640 x 360 S2 clip is `S2/videos/bbb_20s.mp4`.
- Earlier practices are documented in `P1/README.md`, `S2/README.md` and their `PROMPTS.md`. Do not change them.

## Testing

Run from `P1/`:

```bash
docker compose up --build -d
docker compose ps
docker compose run --build --rm api pytest
```

- Current baseline (after P2 exercise 7): 151 tests passed, 94.75% coverage (minimum 70%). At the start of P2 it was 70 tests and 88.96%.
- Every new route gets a TestClient test in `P1/tests/` that replaces `app.video.process_video` with a fake, plus a test for invalid input (422).
- Then test the real route with Docker Compose and a real clip (curl or `http://localhost:8000/docs`), and check the output with ffprobe (codec, resolution, duration, size).
- Report the exact commands, the HTTP status, the ffprobe values and the test count and coverage. If a command failed, say so and say how you fixed it. Do not report a result you did not observe.
