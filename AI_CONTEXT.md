# SCAV - AI coding agent context

## Project

This repository contains the S1 JPEG exercises, P1 JPEG-as-a-Service and S2 MPEG-4 Lab. S2 extends the existing P1 FastAPI service. Keep the existing image endpoints and their tests working.

## Architecture

- `P1/app/main.py` defines the public FastAPI routes on port 8000.
- `P1/services/` contains the Python processing code and HTTP client. `P1/services/ffmpeg.py` sends image requests to `http://ffmpeg:8001`.
- `P1/ffmpeg/server.py` defines the internal FFmpeg routes. `P1/ffmpeg/battle.py` handles JPEG vs JPEG2000. FFmpeg and ffprobe run inside this container.
- `P1/compose.yaml` starts both containers. The public API is bound to localhost:8000. Both containers run as non-root with restricted privileges.
- `P1/app/upload_limits.py` applies an 8 MiB multipart request limit and a four-request concurrency limit to the image routes. Image decoding also has a pixel limit in `services/image_ops.py`.

## Conventions for S2

- Use Python, readable functions and small modules. Add public video endpoints under `/video/` and put FFmpeg operations in the FFmpeg service.
- Use a separate video forwarding function for MP4 uploads. The existing `process_image` sends a PNG and must remain suitable for P1 image operations.
- Set explicit video upload, processing and timeout limits appropriate for the lab clips. Use separate video limits while preserving the original image limits.
- Use FFmpeg and ffprobe through `subprocess.run` with argument lists, checked return codes, timeouts and temporary directories. Read ffprobe results as JSON. Keep uploaded filenames separate from working paths.
- When adding Python modules, check the Dockerfiles and `P1/.dockerignore` so they are available inside the containers.
- Keep S2 documentation in `S2/README.md`, prompts and agent verification in `S2/PROMPTS.md`, and screenshots in `S2/exN/`. Keep input and output videos locally in `S2/videos/` and exclude video files from Git.
- Exercise 9 requires the students to write the GOP explanation themselves.

## Testing

Run commands from `P1/`:

```bash
docker compose up --build -d
docker compose ps
docker compose run --build --rm api pytest
```

Open `http://localhost:8000/docs` for manual tests. Existing TestClient tests are in `P1/tests/`. The P1 baseline was 57 passing tests and 90.77% coverage for app and services. The pytest minimum is 70%.

For each new video endpoint, test a small clip, check that the response is correct using ffprobe inside the FFmpeg container or locally, and rerun the previous tests. Record the exact input, command and observed result in the S2 README and prompt log. Record any agent mistakes and how they were corrected.
