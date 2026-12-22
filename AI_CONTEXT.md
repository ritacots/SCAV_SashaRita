# SCAV - AI coding agent context

Read this file before any task. It is shared by Claude Code (`CLAUDE.md`) and Codex (`AGENTS.md`).

## Project

This repository contains S1 (JPEG exercises), P1 (JPEG as a Service), S2 (MPEG-4 Lab) and P2 (Codec Wars & the Monster API). All the code lives in `P1/`. Every practice extends the same FastAPI service. Keep the existing endpoints and their tests working.

## Architecture

- `P1/app/main.py`: public FastAPI app on port 8000 (image endpoints, upload limits).
- `P1/app/video.py`: public `/video/` routes. Each route forwards the upload with `process_video(operation, file, options, timeout=...)` from `P1/services/video.py` and returns the result.
- `P1/ffmpeg/server.py` and `P1/ffmpeg/video.py`: internal FFmpeg service on port 8001. FFmpeg and ffprobe run only in this container. `encode_video()` and `probe_path()` in `ffmpeg/video.py` are the shared helpers: reuse them instead of writing new subprocess code.
- `P1/compose.yaml`: starts both containers. The API is bound to `127.0.0.1:8000`. Both containers run as non-root with all capabilities dropped.
- `P1/app/upload_limits.py`: request size and concurrency limits. A new video route is only limited if its path is added to `VIDEO_ROUTES` in `P1/app/video.py`.
- The FFmpeg container (Debian FFmpeg 5.1) has `libx264`, `libvpx` (VP8), `libvpx-vp9`, `libx265`, `libsvtav1`, `libaom-av1` and `librav1e`. It does **not** have `libvmaf` (only `vmafmotion`).

## Rules

1. Python only for the backend. Comment the code so a student can follow it, follow PEP8 and keep new lines at most 79 characters.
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
12. Stream uploads to disk with `shutil.copyfileobj` (as `/gop` and `/package` do). 1080p clips are too big to read into memory with `file.file.read()`.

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

- P2 baseline: 70 tests passed, 88.96% coverage (minimum 70%).
- Every new route gets a TestClient test in `P1/tests/` that replaces `app.video.process_video` with a fake, plus a test for invalid input (422).
- Then test the real route with Docker Compose and a real clip (curl or `http://localhost:8000/docs`), and check the output with ffprobe (codec, resolution, duration, size).
- Report the exact commands, the HTTP status, the ffprobe values and the test count and coverage. If a command failed, say so and say how you fixed it. Do not report a result you did not observe.
