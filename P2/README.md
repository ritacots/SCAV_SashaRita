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

## Exercise 2 - Codec converter

`POST /video/convert` converts any video to VP8, VP9, H.265 or AV1 at the bitrate the user chooses.

| Field | Values |
|---|---|
| `file` | any video FFmpeg can read (MP4, MOV, MKV, WebM...) |
| `codec` | `vp8`, `vp9`, `h265` or `av1` |
| `bitrate` | video bitrate in kbit/s, from 100 to 20000 |

How it works:

- The API checks the fields (a wrong codec or bitrate returns 422) and forwards the upload to the FFmpeg container, like the S2 routes.
- The FFmpeg container reuses `encode_video()`. We added optional parameters to it, and their defaults give the same command as before, so `/resize`, `/chroma`, `/motion` and `/histogram` did not change. The upload is now streamed to disk, because the 1080p clip is 20 MB.
- FFmpeg detects the input format from the content of the file, not from its name, so the input does not have to be an MP4.
- VP8 and VP9 are saved in WebM (`video/webm`) with Opus audio, because WebM does not accept AAC. H.265 and AV1 are saved in MP4 (`video/mp4`) with AAC audio. H.265 is tagged `hvc1` so browsers can play it.
- All the audio tracks are kept, and a video without audio also works.

| Codec | Encoder | Options |
|---|---|---|
| VP8 | `libvpx` | `-deadline good -cpu-used 4` |
| VP9 | `libvpx-vp9` | `-deadline realtime -cpu-used 4 -row-mt 1`, CBR (`-minrate` = `-maxrate` = bitrate, `-bufsize` 2 × bitrate), `-g 240 -keyint_min 240` |
| H.265 | `libx265` | `-preset fast -tag:v hvc1` |
| AV1 | `libsvtav1` | `-preset 8` |

All codecs use one pass and `-b:v` with the chosen bitrate. The timeout is 300 s in the FFmpeg container and 320 s in the API. The slowest run was VP9 before the fix (74.5 s), and AV1 took at most 27.2 s.

Example (Git Bash, from the repository root):

```bash
curl -o P2/videos/converted_av1.mp4 -F "file=@P2/videos/bbb_1080_20s.mp4" -F "codec=av1" -F "bitrate=2000" http://localhost:8000/video/convert
```

We also tried it from `http://localhost:8000/docs` with the S2 clip, AV1 at 1000 kbit/s:

![POST /video/convert in the docs page](ex2/convert.png)

### Results

We gave the task to Claude Code with the `/endpoint` command. It tested the 4 codecs with the 1080p clip at 2000 kbit/s, with a copy of the clip without audio saved as MKV, and with the S2 clip, which has 3 audio tracks. This is its final table. It is from **before the VP9 fix**:

![Final summary of the agent, before the VP9 fix](ex2/final_summary.png)

| `bbb_1080_20s.mp4`, 2000k | Time | Size | Video bitrate |
|---|---|---|---|
| VP8 (WebM) | 41.3 s | 5.43 MB | 2062k |
| VP9 (WebM), before the fix | 74.5 s | 6.72 MB | 2578k |
| VP9 (WebM), after the fix | 17.1 s | 5.44 MB | 2065k |
| H.265 (MP4) | 25.2 s | 4.97 MB | 1853k |
| AV1 (MP4) | 27.2 s | 5.24 MB | 1962k |

All outputs are 1920 × 1080, 24 fps and 20 s long. The MKV without audio worked with the 4 codecs and gave video-only files. With the S2 clip, all the outputs kept the 3 audio tracks (Opus in WebM, AAC in MP4).

The agent also checked the errors and the old routes:

![Tests, old routes and invalid inputs](ex2/checks.png)

- Tests: 87 passed (11 new), 89.64% coverage.
- `/resize`, `/chroma`, `/motion` and `/histogram` still return H.264 with 3 AAC tracks: 320 × 180, 640 × 360 in 4:2:2, 640 × 360 and 256 × 636.
- `codec=h264` returns 422 and a text file uploaded as the video returns 400.

### What we had to fix

We did not edit the code by hand. When we reviewed the results, VP9 was over the bitrate: 2578 kbit/s for a 2000 kbit/s target (+29%). We asked the agent to bring it within 5% and to keep one pass, like the other codecs.

The agent tried 21 one-pass option combinations in the FFmpeg container. Many of them changed nothing: in one-pass VBR, libvpx ignores `-lag-in-frames`, `-overshoot-pct` and `-maxrate`, and the video data was identical. Most of the extra bits were in the keyframes that libvpx adds at each scene cut. The fix uses realtime mode, CBR and one keyframe every 240 frames:

![VP9 before and after the fix](ex2/vp9_fix.png)

The fix lowers the VP9 quality: the PSNR against the source went from **41.26 dB to 39.95 dB**, with 20% fewer bits. The other codecs did not change (the H.265 file has exactly the same size as before).

[Agent log](PROMPTS.md#2-codec-converter)
