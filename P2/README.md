# P2 – Codec Wars & the Monster API
**Alexandra Anashkina & Rita Cots**

P2 is the last chapter of the API we built in P1 and S2. The code is still in `P1/`. We keep the P2 documentation, screenshots and results in this folder. Prompts and agent logs are in [PROMPTS.md](PROMPTS.md).

## Video used

We downloaded the 1080p version of [Big Buck Bunny](https://download.blender.org/peach/bigbuckbunny_movies/) from the official Blender site and cut a 20-second clip: `P2/videos/bbb_1080_20s.mp4` (1920 × 1080, H.264, 24 fps, about 8.3 Mbit/s, AAC audio).

Video files are not uploaded to GitHub (`P2/videos/` is in `.gitignore`).

## Exercise 1 - Level up your agent

In S2 our only agent setup was [AI_CONTEXT.md](../AI_CONTEXT.md). For P2 we improved it and added files that the agents read automatically:

| File | Read by | What it does |
|---|---|---|
| [AI_CONTEXT.md](../AI_CONTEXT.md) | both | Architecture, 12 project rules, a table of the errors we had in P1 and S2, documentation paths and test commands. |
| [CLAUDE.md](../CLAUDE.md) | Claude Code | Imports `AI_CONTEXT.md` and adds the workflow for every task. |
| [AGENTS.md](../AGENTS.md) | Codex | Points Codex to `AI_CONTEXT.md` and the reusable prompts. |
| [.claude/commands/](../.claude/commands/) | both | Reusable prompts: `/endpoint` (new endpoint with tests), `/verify` (pytest, live request, ffprobe), `/check` (everything before a commit) and `/log` (entry for PROMPTS.md). |

What we changed compared to S2, and why:

- **Errors we had before.** A new table lists seven real mistakes from P1 and S2 and the rule that prevents each one: the removed FFmpeg option `vis_mb_type` (S2 ex 7), `docker compose exec -u root`, the Git Bash path conversion, copied code and a 108-character line (S2 ex 10), port 8000 already in use, an image missing `httpx` after a dependency change, and a command split by PowerShell (P1).
- **Large uploads.** The 1080p clip is 20 MB, so uploads must be streamed to disk instead of read into memory (rule 12).
- **Reuse.** The rules ask the agent to extend `encode_video()` and `probe_path()` instead of copying them, which P2 exercise 4 requires.
- **P2-specific facts.** Encoders available in the FFmpeg container (and that libvmaf is not), longer timeouts for AV1 and VP9, the media types of WebM and MP4.
- **AI policy.** The agent must not write the exercise 3 analysis or the exercise 10 reflection.
- **Honest reports.** The agent must report the observed numbers and its failures, which we need for exercise 9.

### First task

To test the setup, we opened a new Claude Code session and gave it one task with the `/endpoint` command: a `GET /video/encoders` route that says which of VP8, VP9, H.265 and AV1 our FFmpeg container can encode. The route receives no video, so we asked it not to use `process_video` or the upload limits, and to test what happens when the FFmpeg container is down.

![The /endpoint command](ex1/endpoint_command.png)

The agent followed the rules without being reminded:

- It read the files first and said which helpers it would reuse. `encode_video()` and `probe_path()` need an input file, so it reused `FFMPEG_URL` and the httpx error handling of `process_video` instead.
- It checked the real output of `ffmpeg -encoders` **inside the container** before writing the parser.
- It kept the new lines under 79 characters, used `subprocess.run` with a list, `check=True` and a timeout, and commented the code.
- It added 6 tests, including FFmpeg unreachable (502), FFmpeg timeout (504) and FFmpeg error (502).
- It ran `/verify` by itself, stopped and restarted only the `ffmpeg` service for the live "container down" test, and left both containers running.
- It reported its own failure: the first live request, sent right after the rebuild, returned `HTTP 000`. The retry returned 200.

The new route is in [P1/app/video.py](../P1/app/video.py) (public), [P1/services/video.py](../P1/services/video.py) (`get_encoders()`) and [P1/ffmpeg/video.py](../P1/ffmpeg/video.py) (runs `ffmpeg -hide_banner -encoders`).

![Final summary of the agent](ex1/final_summary.png)

| Check | Result |
|---|---|
| Tests | 76 passed (70 before + 6 new), 89.40% coverage (88.96% before) |
| `GET /video/encoders` | 200: VP8 (`libvpx`), VP9 (`libvpx-vp9`), H.265 (`libx265`) and AV1 (`libsvtav1`, `libaom-av1`, `librav1e`) are all available |
| `POST /video/encoders` | 405 Method Not Allowed |
| FFmpeg container stopped | 502 "Cannot reach FFmpeg service" |
| FFmpeg container restarted | 200 |

We also called the route from `http://localhost:8000/docs`:

![GET /video/encoders in the docs page](ex1/encoders.png)

[Agent log](PROMPTS.md#1-level-up-your-agent)
