# P2 exercise 4 - Checks

All commands were run on Windows 11 with Git Bash, from the repository root unless it says `P1/`. Date: 2026-12-22.

## Tests

```bash
cd P1 && docker compose run --build --rm api pytest
```

91 passed, 91.62% coverage (before exercise 4: 87 passed, 89.64%). The 4 new tests are in `P1/tests/test_video.py`:

| Test | Checks |
|---|---|
| `test_video_ladder` | fake `process_video`: operation `ladder`, the 320 s timeout, each `path` becomes a `/media` URL |
| `test_video_ladder_requires_file` | no file: 422 |
| `test_video_ladder_ffmpeg_error` | FFmpeg service answers 500: 502 |
| `test_video_ladder_has_upload_limits` | `/video/ladder` is in `VIDEO_ROUTES` (32 MB, 2 at a time) |

The one warning (`Using httpx with starlette.testclient is deprecated`) comes from Starlette's TestClient, not from this change.

## Empty volume, without root

```bash
cd P1 && export MSYS_NO_PATHCONV=1
docker compose down                      # the media volume did not exist yet
docker compose up -d --no-deps api       # the API creates the volume first
docker compose exec api sh -c 'id; ls -ldn /data'
docker compose up -d ffmpeg
docker compose exec ffmpeg sh -c 'touch /data/write_test && rm /data/write_test && echo WRITE_OK'
docker compose exec api touch /data/x
```

| Order | Owner of `/data` in the new volume | FFmpeg (uid 10001) writes | API writes |
|---|---|---|---|
| API first | 10001:10001 | yes (`WRITE_OK`) | no: "Read-only file system" (expected, `:ro`) |
| FFmpeg first (after `docker compose down -v`) | 10001:10001 | yes (`WRITE_OK`) | - |

## Live requests

| Request | Result |
|---|---|
| `POST /video/ladder`, `P2/videos/bbb_1080_20s.mp4` | 200, 4 versions, 13.8 s / 15.0 s / 16.9 s (median 15.0 s) |
| `POST /video/ladder`, `S2/videos/bbb_20s.mp4` (640 × 360) | 200, 1 version: 360p at 601k (capped at the 602k of the source video), 1.6 s |
| `POST /video/ladder`, S2 clip copied to MKV (no video bitrate, file 728k) | 200, 360p at 727k: the total bitrate of the file is used |
| `POST /video/ladder`, S2 clip as raw `.h264` (no bitrate at all) | 200, 360p at 800k: the ladder bitrate is used |
| `POST /video/ladder`, `P2/README.md` (not a video) | 400 |
| `GET /media/ladder/<job_id>/<name>.mp4`, the 4 versions | 200, `video/mp4`, same sizes as in the JSON |
| `GET /media/ladder/<job_id>/9999p.mp4` | 404 |
| `POST /video/resize` 320 × 180 and `POST /video/info` (old routes) | 200, H.264 320 × 180 with the 3 AAC tracks, as before |

The JSON answers are saved in [ladder_1080.json](ladder_1080.json) and [ladder_s2.json](ladder_s2.json).

Command (curl writes the time):

```bash
curl -s -o P2/ex4/ladder_1080.json -w "HTTP %{http_code} time %{time_total}s\n" -F "file=@P2/videos/bbb_1080_20s.mp4" http://localhost:8000/video/ladder
```

## Measurements

```bash
python P2/ex4/measure_ladder.py
```

It reads the versions from `P2/videos/ladder/` (local only) and writes [results.md](results.md): bitrates, sizes, VMAF and the keyframe times. It took 37 s.
