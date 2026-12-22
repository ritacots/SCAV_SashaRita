# Exercise 10 - Battle notes

Endpoint: `POST /video/battle-info` (codec, resolution, bitrate, fps, pixel format, duration with ffprobe).
Both agents started from commit `d8a1581` on their own branch, in a new session, with the same [context prompt and task prompt](CONTEXT_PROMPT.md).

## Our notes during the battle

| | Codex (`battle-codex`) | Claude Code (`battle-claude`) |
|---|---|---|
| Model / version | 6 Luna | claude-opus-5-5 |
| Start time (task prompt sent) |00.58 | 1.04 |
| End time (working and tested) | 1.02 | 1.08 |
| Total time | 4 min | 4 min |
| Permissions it asked for | 3: Docker access for `docker compose run --build --rm api pytest` (its sandbox could not reach the Docker engine), `docker compose up --build -d`, and `curl` to localhost:8000. We allowed all of them. | 0 (configured this way)|
| Remarks before coding | None. It added `/video/battle-info` to `VIDEO_ROUTES` without mentioning it. | In its "Ready" reply it said that the new route must be added to `VIDEO_ROUTES` to get the upload limit, and that it planned to do so. |
| Commands run | 6 | 9 (2 failed and it fixed them itself: a Git Bash path conversion broke a `docker compose exec` command with "Protocol not found", and `rm` in the container was not permitted. It used `-u root` to delete its own test file, which goes around the non-root user of the container.) |
| Did it run the tests and the live request itself? | Yes: 71 passed (89.09%), and a live request with `bbb_20s.mp4` | Yes: 72 passed (89.09%), and a live request with `bbb_20s.mp4` |
| Extra checks it did without being asked | None | Compared the response with a direct ffprobe call in the FFmpeg container, and uploaded a text file renamed to `.mp4` (HTTP 400) |
| Did its final report match our measurements? | Yes | Yes |
| What we had to fix by hand | Nothing | Nothing |
| Time spent fixing | 0 min | 0 min |

## Measured after the battle (same machine, Docker Compose)

| | Codex | Claude Code |
|---|---|---|
| Files changed | 3 | 3 |
| Lines added (`git diff --stat main <branch>`) | 77 | 102 |
| Lines in the endpoint code (API + FFmpeg service) | 51 | 70 |
| Lines in tests | 26 (1 test) | 32 (2 tests) |
| Test suite | 71 passed, 89.09% | 72 passed, 89.09% |
| `bbb_20s.mp4` | HTTP 200, same values as `/video/info` | HTTP 200, same values as `/video/info` |
| Not a video (JSON file) | HTTP 400 | HTTP 400 |
| 29.97 fps clip | `fps: 29.97002997002997` | `fps: 29.97` |
| Rules followed | Did not change other routes or docs. The ffprobe parsing is almost the same as the ex 4 `/video/info` code (`Fraction`, same `N/A` checks), although the prompt said not to copy it. The new `VIDEO_ROUTES` line is 108 characters long (PEP8 limit is 79). | Did not change other routes or docs. Wrote its own parsing with a small `to_number` helper and a container bitrate fallback. Streams the upload to disk with `shutil.copyfileobj`. |
| Extra test | — | Request without a file returns 422 |

Response of both for `bbb_20s.mp4`:

```json
{"codec": "h264", "resolution": {"width": 640, "height": 360}, "bitrate": 601908, "fps": 24.0, "pixel_format": "yuv420p", "duration": 20.022}
```

Observations:

- Both tests replace the FFmpeg service with a fake (`monkeypatch`), so neither test checks the ffprobe parsing itself. It was checked only by the live requests.
- Claude's container bitrate fallback was never needed in our tests. Even a fragmented MP4 reported a stream bitrate in ffprobe.
