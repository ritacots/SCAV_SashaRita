# P2 – Prompts and agent log
**Alexandra Anashkina & Rita Cots**

**AI tools:** Claude Code (Rita) and Codex (Sasha).

## 0. Setup and context

### Prompt 0.1 (Rita)
> We have to do P2 now. Read the slides and our repository to understand what we have until now. We want to continue with the same structure and not change the things that already work. Help us do the exercises one by one, keep the code simple and tell us how to test each exercise and what screenshots we need for the readme. Use the P2 folder for the documentation, like we did with S2

(Attached: the P2 Codec Wars slides.)

**AI output:** It read the slides, the repository and the S2 notes. It ran the test suite (70 passed, 88.96% coverage) and listed the encoders of the FFmpeg container: `libvpx`, `libvpx-vp9`, `libx265`, `libsvtav1`, `libaom-av1` and `librav1e` are available, but `libvmaf` is not (only `vmafmotion`). It found that the local FFmpeg 9.0.2 is a full build and that `gh` is not installed.

## 1. Level up your agent

### Prompt 1.1 (Rita)
> Look at our AI_CONTEXT.md from S2 and improve it for P2. Add what is missing, the rules of our project and the errors we had before. Make sure Claude Code reads it automatically. Keep it simple and not too long

**AI output:** It rewrote [AI_CONTEXT.md](../AI_CONTEXT.md) for P2 (64 lines): the FFmpeg encoders available in the container, 12 project rules and a table of seven errors from P1 and S2 with the rule that now prevents each one. It found the errors in `P1/PROMPTS.md`, `S2/PROMPTS.md` and `S2/ex10/NOTES.md`. It created [CLAUDE.md](../CLAUDE.md), which imports `AI_CONTEXT.md` with `@AI_CONTEXT.md` so Claude Code loads it in every session, and [AGENTS.md](../AGENTS.md) for Codex. It added three reusable prompts in [.claude/commands/](../.claude/commands/): `/endpoint`, `/verify` and `/log`.

**What was wrong:** It also tried to create `.claude/settings.json` with allowed and denied commands. Claude Code's safety check blocked it, because an agent should not write its own permissions.

**Fixed by hand:** None.

**Verification:** After the files were created, Claude Code listed `endpoint`, `log` and `verify` as available commands in the same session. We will check in a new session that it follows the rules without being reminded.

### Prompt 1.2 (Rita)
> Create two reusable commands for Claude Code, one to add a new endpoint with its tests and another one to check everything before a commit

**AI output:** `/endpoint` already existed from Prompt 1.1, so it made the test step explicit (a TestClient test with a fake `process_video`, and a 422 test for each invalid parameter) and added a step to check FFmpeg options inside the container before using them. It created [/check](../.claude/commands/check.md), which runs before a commit: changed files, no videos or big files, no secrets, the test suite compared with the baseline, a live check if a route changed, line length and the subprocess rules on the added lines, and the docs. It reports a checklist and proposes the commit message and the `git add` command, but does not commit. It listed the new command in `CLAUDE.md`, `AGENTS.md` and the README.

**Fixed by hand:** None.

**Verification:** We ran `/check` on the Exercise 1 setup before the commit:

| Check | Result |
|---|---|
| Changes | ✅ 9 files, all part of the setup: `AI_CONTEXT.md` (+45 -18), `CLAUDE.md`, `AGENTS.md`, the four files in `.claude/commands/`, `P2/README.md`, `P2/PROMPTS.md`. |
| Videos and big files | ✅ No video files and no new file over 1 MB. `git check-ignore` confirmed that `P2/videos/` is ignored. |
| Secrets | ✅ No `.env` file. The only matches for "secret", "token" and "password" were the text of `/check` itself. |
| Tests | ✅ 70 passed, 88.96% coverage, the same as the baseline. No Python code changed. |
| Live check | Not needed: no route changed. |
| Code rules | ✅ No Python lines added. |
| Docs | ✅ No broken relative links. The only `TODO` left is the first task, which we do next. |

### Prompt 1.3 (Rita)
> /endpoint GET /video/encoders that returns which of VP8, VP9, H.265 and AV1 our ffmpeg container can encode. It doesn't receive a video, so don't use process_video or the upload limits. Test also what happens if the ffmpeg container is not available. Leave the containers running when you finish

This was the first task with the new setup, in a new Claude Code session.

**AI output:** It read the files named in `/endpoint` and said that `encode_video()` and `probe_path()` do not fit, because both need an input file. It reused `FFMPEG_URL` and the httpx error handling of `process_video` instead. Before writing code, it ran `ffmpeg -hide_banner -encoders` inside the container to see the real output. It added:

- [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): `CODEC_ENCODERS` and an internal `GET /video/encoders` that runs `ffmpeg -hide_banner -encoders` (list, `check=True`, 10 s timeout) and looks for `libvpx` (VP8), `libvpx-vp9` (VP9), `libx265` (H.265) and `libsvtav1`, `libaom-av1`, `librav1e` (AV1). It left out `hevc_vaapi` because it needs a GPU the container does not have.
- [P1/services/video.py](../P1/services/video.py): `get_encoders()`, a GET without upload (15 s timeout). It returns 502 if FFmpeg cannot be reached or returns an error, and 504 on a timeout.
- [P1/app/video.py](../P1/app/video.py): the public `GET /video/encoders`. It is not in `VIDEO_ROUTES`, and the upload limits only check POST anyway.
- [P1/tests/test_video.py](../P1/tests/test_video.py): 6 tests. The response with a fake `get_encoders`, POST returns 405 (instead of a 422 test, because the route has no parameters), and the real `get_encoders()` with an httpx `MockTransport`: a normal response, FFmpeg unreachable (502), FFmpeg timeout (504) and FFmpeg error 500 (502).

Then it ran `/verify` by itself on the new route.

**What was wrong:** The first live request, 3 s after `docker compose up --build -d`, failed: `HTTP 000` after 0.22 s and no file written. The output folder existed, so the API was probably not ready yet. **Fix:** It sent the same request again and got HTTP 200. It reported the failure instead of hiding it.

**Fixed by hand:** None.

**Verification:**

| Check | Result |
|---|---|
| Tests | 76 passed (baseline 70 + 6 new), 89.40% coverage (baseline 88.96%) |
| `GET /video/encoders` | HTTP 200 in 0.41 s. VP8, VP9, H.265 and AV1 all `available: true`; AV1 with `libsvtav1`, `libaom-av1` and `librav1e` |
| Cross-check in the container | `ffmpeg -encoders` lists the same 6 encoders |
| `POST /video/encoders` | HTTP 405 `{"detail":"Method Not Allowed"}` |
| `?codec=xyz` | HTTP 200, the extra parameter is ignored |
| `docker compose stop ffmpeg`, then GET | HTTP 502 `{"detail":"Cannot reach FFmpeg service"}` in 4.24 s |
| `docker compose start ffmpeg`, then GET | HTTP 200 in 0.56 s, both containers Up |

The route returns JSON, not a video, so there was no ffprobe check. The response was saved in `P2/videos/encoders.json` (not in Git). It noted one pytest warning that it did not check.

## 2. Codec converter

### Prompt 2.1 (Rita)
> /endpoint POST /video/convert that converts any video to VP8, VP9, H.265 or AV1. The user chooses the codec and the bitrate. Accept other input formats too, not only mp4. Reuse encode_video without changing how the other endpoints work. Test it for real with the 4 codecs using P2/videos/bbb_1080_20s.mp4, and also with a video without audio and with S2/videos/bbb_20s.mp4, which has 3 audio tracks. Measure the times and make sure AV1 doesn't reach the timeout. Show me a table with the results, leave the containers running and don't commit yet

**AI output:** It checked the encoder options inside the FFmpeg 5.1 container (`ffmpeg -h encoder=libvpx-vp9`, `libsvtav1`, `libx265`, `libopus`) before using them. It added optional keyword parameters to `encode_video()` (`input_format`, `video_args`, `audio_codec`, `container`, `timeout`). Their defaults give the same command as before, so the S2 routes did not change. It also made `encode_video()` stream the upload to disk with `shutil.copyfileobj` (rule 12). With `input_format=None` FFmpeg detects the input format from the content, so MKV and other containers work.

- [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): `CONVERT_CODECS` and the internal `/video/convert`. VP8 and VP9 go to WebM with Opus audio, H.265 (`-tag:v hvc1`) and AV1 (`libsvtav1`) go to MP4 with AAC. All the audio tracks are kept, and a `pad` filter makes the size even.
- [P1/app/video.py](../P1/app/video.py): the public `POST /video/convert` with `codec` as a `Literal` and `bitrate` from 100 to 20000 kbit/s. It returns `video/webm` or `video/mp4`, and the path is in `VIDEO_ROUTES`.
- [P1/tests/test_video.py](../P1/tests/test_video.py): 11 new tests. The 4 codecs with a fake `process_video` (operation, options, timeout, media type and filename), 6 invalid options (422) and a missing file (422).

It measured the 4 codecs on the 1080p clip and set the timeouts from the slowest run (VP9, 74.5 s): 300 s in the FFmpeg service and 320 s in `process_video`.

**What was wrong:** Nothing failed. The line-length check found one test line over 79 characters, and it shortened it before running the tests. It reported that VP9 gave 2578 kbit/s for a 2000 kbit/s target (+29%) and offered a two-pass encode. It also reported that the VP9 time changed between runs (74.5 s and 47.4 s) and that it did not find out why.

**Fixed by hand:** We did not edit the code by hand. We reviewed the results, saw that VP9 was over the bitrate and asked for the fix in Prompt 2.2.

**Verification:**

| Clip | Codec | HTTP | Time | Output (ffprobe) | Video bitrate (target 2000k) |
|---|---|---|---|---|---|
| `bbb_1080_20s.mp4` | VP8 | 200 | 41.3 s | 1920×1080, 24 fps, 20.02 s, Opus, 5.43 MB | 2062k |
| | VP9 | 200 | 74.5 s | 1920×1080, 24 fps, 20.02 s, Opus, 6.72 MB | 2578k |
| | H.265 | 200 | 25.2 s | 1920×1080, `hvc1`, 20.01 s, AAC, 4.97 MB | 1853k |
| | AV1 | 200 | 27.2 s | 1920×1080, `av01`, 20.01 s, AAC, 5.24 MB | 1962k |
| No audio (MKV made from the 1080p clip) | VP8 / VP9 / H.265 / AV1 | 200 | 20.1 / 42.0 / 20.9 / 22.4 s | 1920×1080, video track only, 20.0 s | – |
| S2 `bbb_20s.mp4` (3 audio tracks), 1000k | VP8 / VP9 / H.265 / AV1 | 200 | 4.6 / 10.3 / 5.9 / 7.9 s | 640×360 and 3 audio tracks (mono + 2 stereo): Opus in WebM, AAC in MP4 | – |

- Tests: 87 passed (76 + 11 new), 89.64% coverage.
- The S2 routes still work on the S2 clip: `/resize`, `/chroma` (4:2:2), `/motion` and `/histogram` returned 200 with H.264 and 3 AAC tracks.
- `codec=h264` returned 422. A text file uploaded as the video returned 400 "FFmpeg could not process the video".
- On the final build, AV1 took 21.9 s, far from the 300 s timeout.

### Prompt 2.2 (Rita)
> We reviewed the results and VP9 is not correct: we asked for 2000k and got 2578k. Fix it so VP9 is within 5% of the target, but keep one pass so it is the same as the other codecs. Try it with P2/videos/bbb_1080_20s.mp4 at 2000k and don't change the other codecs or endpoints. Run the tests again and show me a small table with VP9 before and after: bitrate, size and time. If you can't get it within 5%, tell me the best result and why. Leave the containers running and don't commit yet

**AI output:** It tested 21 one-pass option combinations directly in the FFmpeg container, as the normal user, and measured the video bitrate from the packet sizes. It found that libvpx 1.12 ignores `-lag-in-frames`, `-auto-alt-ref`, `-undershoot-pct`, `-overshoot-pct` and `-maxrate` in one-pass VBR. Those runs gave exactly the same VP9 data (same MD5 of the video packets), although the debug log showed that libvpx received the options. A per-second count showed that most of the extra bits were in the keyframes that libvpx adds at each scene cut (seconds 0, 5, 10 and 16).

The fix changes only the VP9 options in [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): `-deadline realtime` (the most accurate one-pass rate control of libvpx), CBR with `-minrate` = `-maxrate` = the target and a 2-second buffer, and `-g 240 -keyint_min 240` (one keyframe every 240 frames instead of one per scene cut). It measured the quality before applying it: PSNR against the source went from 41.26 dB to 39.95 dB.

**What was wrong:** Its first idea, that the initial rate-control buffer was too big, was wrong: the debug log showed a 1500 ms initial buffer, smaller than the 2000 ms buffer. One comment edit joined two lines into a line longer than 79 characters. It saw this and split the line again. In its final message it said "17 other combinations", but the real number was 20 (21 tried, without the winner). We corrected it in this log.

**Fixed by hand:** We did not edit the code by hand.

**Verification:**

| VP9 at 2000k, 1080p clip | Video bitrate | vs. target | File size | Time | PSNR (average) |
|---|---|---|---|---|---|
| Before | 2578 kbit/s | +28.9% | 6,719,956 bytes | 74.5 s (47.4 s in a second run) | 41.26 dB |
| After | 2065 kbit/s | +3.3% | 5,437,004 bytes | 17.1 s | 39.95 dB |

- The best result without realtime mode and the fixed keyframe interval was 2181k (+9%).
- After: 1920×1080, 24 fps, 20.02 s, 480 frames, 2 keyframes, Opus audio, HTTP 200.
- H.265 did not change: same file size (4,971,012 bytes) and 1853k.
- VP9 at 1000k on the S2 clip gave 1016k (+1.6%) and kept the 3 audio tracks.
- Tests: 87 passed, 89.64% coverage, the same as before. The fake `process_video` does not see the encoder options, so no test changed.
- The PSNR was measured on the trial files in the container. The API output after the fix has the same video bitrate and file size as the trial.
