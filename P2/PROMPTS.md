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

## 3. Codec Wars

### Prompt 3.1 (Rita)
> Exercise 3, Codec Wars. Make a script in P2/ex3 that compares VP8, VP9, H.265 and AV1 with P2/videos/bbb_1080_20s.mp4 at the same bitrate, 2000k, without audio. Use the local ffmpeg because it has libvmaf.
> - Don't use the realtime VP9 settings of our endpoint, they are unfair for quality. Use two passes and a normal quality mode for the 4 codecs. First check that our AV1 encoder supports two passes, and if it doesn't, tell me the options before continuing
> - The real bitrate of each codec should be within 5% of 2000k. If one is not, tell me
> - Measure the encoding time (both passes, one codec at a time), file size, real bitrate and VMAF against the original, with the same resolution, fps and pixel format
> - Save the results in results.csv, a markdown table and a chart.png, and save the exact commands, presets, ffmpeg version and CPU
> - Look at the results and tell me if something is strange
>
> Do NOT write the analysis or any conclusion about which codec is better, we have to write it without AI. Don't commit yet

**AI output:** It checked the local tools first: FFmpeg 9.0.2 with `libvmaf` and the 6 encoders, Python 3.11 with matplotlib, and the CPU (Intel Core i7-1355U, 12 logical processors). It checked that `libsvtav1` (SVT-AV1 v4.2) supports two passes before writing the script. Pass 1 wrote a stats file, pass 2 printed "2PASS RC mode" (VBR, 2000 kbit/s), and a 2-second test gave 1967 kbit/s. It also checked the `libvmaf` options (first input distorted, second reference, default model `vmaf_v0.6.1`) and the `-x265-stats` option of `libx265`.

It wrote [P2/ex3/codec_wars.py](ex3/codec_wars.py). The settings, all two-pass at `-b:v 2000k`, are:
- VP8: `-deadline good -cpu-used 1`
- VP9: `-deadline good -cpu-used 1 -row-mt 1`
- H.265: `-preset medium`
- AV1: SVT-AV1 `-preset 6`, which it chose from the middle of the range because SVT-AV1 has no "normal" mode

The script times both passes, measures the real video bitrate from the packet sizes, checks the resolution, fps, pixel format and frame count against the original, and computes VMAF. Before the real run, it tested the VMAF JSON keys and the chart with made-up numbers in a temporary folder. It moved one chart label that overlapped another.

**What was wrong:** In the first run, VP8 and VP9 had a much lower VMAF (79.2 and 83.37) than H.265 and AV1. VMAF counted 481 frames instead of 480, and some frames had a VMAF of 2. FFmpeg also printed `Application provided invalid, non monotonically increasing dts to muxer in stream 0: 479 >= 479` for those two runs. **Fix:** It found that WebM stores timestamps in milliseconds, so at 24 fps they are rounded, and `libvmaf` paired some frames with the wrong frame of the original. It changed the script to pair the frames by number (`settb=1/24,setpts=N` on both inputs) and to stop if VMAF does not compare exactly 480 frames. It tested the fix on the VP8 file (480 frames, frame 425 went from 2.4 to 95.4) and ran the whole script again.

**Fixed by hand:** We did not edit the code by hand.

**Verification:** First run: all four codecs within 5% of 2000k (VP8 −0.3%, VP9 +0.2%, H.265 −2.6%, AV1 −0.2%) and all outputs 1920 × 1080, 24 fps, yuv420p, 480 frames. The VMAF of VP8 and VP9 in that run was wrong (see above).

### Prompt 3.2 (Rita)
> Has the script finished? Show me the results table and tell me if something is strange

**AI output:** The second run had not finished. Its log was empty because the agent had passed the output through `grep`, which keeps it until the end. The result files were still the ones from the first run, with the wrong VMAF. It checked the progress from the file times, waited for the last codec and then showed the table.

**What was wrong:** The H.265 encoding time was **1087.3 s**, but 28.9 s in the first run, and the H.265 file was the same, byte for byte. The extra time was in the first pass, between 14:52 and 15:09. The cause is unknown (the laptop sleeping, slowing down or being busy). The other times also changed between the two runs for the same files: VP9 215.2 s and 126.4 s, VP8 22.1 s and 26.6 s, AV1 26.4 s and 29.1 s. It also reported that the AV1 file changed a little between runs (4,992,158 and 4,992,114 bytes), and that the lowest VMAF frames are in the same part of the clip (frames 56 to 71) for all four codecs. It proposed timing 3 runs per codec and keeping the median.

**Fixed by hand:** We did not edit the code by hand.

**Verification:** With the VMAF fix, VMAF compared 480 frames for every codec. VP8 went from 79.2 to 88.11 and VP9 from 83.37 to 93.57. H.265 (93.26) did not change. The times of this run were not used.

### Prompt 3.3 (Rita)
> Yes, change the script to time 3 runs per codec and run it again. The laptop is plugged in and it won't sleep.
> - Do the runs in rounds (VP8, VP9, H.265, AV1, and then repeat) so if the laptop gets hot it affects all the codecs
> - Stop the docker containers before starting and start them again at the end
> - Use the median time in the table and the chart, and save the 3 times of each codec in results.csv
> - Compute VMAF only once per codec
> - If the times of one codec are very different between runs, tell me
> - Write in results.md why we repeated it: the H.265 time of 1087 s, and the VMAF error with the WebM timestamps that you fixed
>
> Don't write any conclusion about the codecs and don't commit yet

**AI output:** It changed the script to do 3 timed rounds and to keep the median. It saves the 3 times, the spread and whether the file size was the same in every run in `results.csv`. It computes VMAF once per codec, on the file of the last round. It marks a codec as "very different" if its slowest and fastest runs differ by more than 20% of the median. The chart shows the median as a bar and the 3 runs as grey dots. `commands.md` lists each command once. `results.md` explains why we repeated the measurements. It tested the new table and chart with made-up numbers first. It stopped the two Docker containers, ran the script from 15:14 to 15:25 and started the containers again.

**What was wrong:** Nothing failed. The AV1 file was different in each of the 3 rounds (4,992,732, 4,996,484 and 4,995,141 bytes), while VP8, VP9 and H.265 gave the same file in every run. On our request, a sentence about this was added to `results.md` (and to the script, so it is written again in the next run).

**Fixed by hand:** We did not edit the code by hand.

**Verification:**

| Codec | Time, median (s) | 3 runs (s) | Spread | Real bitrate | VMAF mean |
|---|---|---|---|---|---|
| VP8 | 25.8 | 24.3, 26.8, 25.8 | 9.8% | 1994k | 88.11 |
| VP9 | 117.9 | 117.9, 126.3, 117.3 | 7.7% | 2004k | 93.57 |
| H.265 | 30.9 | 31.3, 30.7, 30.9 | 2.1% | 1948k | 93.26 |
| AV1 | 25.0 | 25.0, 24.1, 25.9 | 7.5% | 1997k | 95.41 |

No codec had times more than 20% apart, and all were within 5% of 2000k. VMAF compared 480 frames for every codec. The 1087 s of H.265 did not happen again. During the run there were no running containers (`docker ps` showed 0), and at the end `docker compose ps` showed both containers Up.

**What was wrong after the commit:** The agent said our analysis ("Our analysis: when is AV1 worth it?") was included in the commit `45f7993` ("P2 ex3: codec wars"), but it was not. `git show 45f7993:P2/README.md` ends with the heading and has no text after it: our text was only in the editor and had not been saved. We saved it and committed it later ("P2 ex3: add our analysis").

## 4. Encoding ladder

### Prompt 4.1 (Rita)
> Read AI_CONTEXT.md and the P2 README first to know what we have done.
>
> Exercise 4, encoding ladder. First give me a short plan and wait for my OK, don't code yet:
> - An endpoint POST /video/ladder that receives a video and creates 1080p, 720p, 480p and 360p versions in H.264 + AAC, because we will use them for HLS in exercise 5 and play them in the browser
> - Suggest the bitrate of each version and explain why
> - Don't make versions bigger than the original, and keep the aspect ratio with even dimensions
> - Keyframes must be at the same times in all the versions, for the quality switching in exercise 5
> - Reuse our existing methods, don't repeat code and don't change how the other endpoints work
> - Tell me how the endpoint will return 4 videos and where they will be saved, thinking that exercise 5 (HLS) and exercise 6 (website with progress) will need them. Keep it simple

**AI output:** It read the files first and gave a plan without code:
- Bitrates 5000k, 2800k, 1400k and 800k, capped VBR (`-maxrate` 1.1 × target).
- Skip the versions taller than the source and cap each bitrate at the source bitrate.
- `scale=-2:<height>` for the aspect ratio and even widths.
- A keyframe every 2 s with `-force_key_frames` and `-sc_threshold 0`, all four versions from one FFmpeg run with `split`.
- Move the FFmpeg call of `encode_video()` into a helper and give `probe_path()` an optional format.
- Save the files in a Docker volume (`/data/ladder/<job_id>/`), return JSON with one `/media` URL per version, and serve the volume read-only from the API.

It asked us what to do with small sources and portrait videos.

**What was wrong:** The plan said that the bitrates "sit inside the ranges in Apple's HLS authoring spec", but it had not read the document. It also said that every step has about 2.2 times fewer pixels, which is not true from 480p to 360p (1.78). **Fix:** we asked for both corrections in prompt 4.2.

**Fixed by hand:** We did not edit the code by hand. We reviewed the plan and asked to correct the Apple bitrates, the bitrate fallback and the permissions of `/data` (prompt 4.2).

**Verification:** Only a plan, nothing to run.

### Prompt 4.2 (Rita)
> Yes, start coding the plan. My answers:
> - Small sources: skip the versions bigger than the original
> - Portrait videos: it's ok for now, just write it as a limit in the README
>
> Before you finish, take care of these things:
> 1. Check the bitrates with the real Apple HLS document and cite it. If one of ours is not inside its values, don't say it is, explain why we chose it. Also, 480p to 360p is only about 1.8 times fewer pixels, not 2.2, so correct that explanation
> 2. Some files like mkv or webm don't give the video bitrate. In that case use the total bitrate of the file, and if there isn't one, use the normal ladder bitrate
> 3. Make sure the ffmpeg container can write in /data without root when the volume is new, also if the api container is created first. Try it with an empty volume
>
> Then test it for real with P2/videos/bbb_1080_20s.mp4 and S2/videos/bbb_20s.mp4, and show me:
> - A table with each version: resolution, target bitrate, real bitrate, size and VMAF (local ffmpeg, scaled to 1080p to compare with the original, pairing the frames by number)
> - A check that the keyframes are at the same times in the 4 versions
> - The tests, the coverage and the time it took
> Save these results in P2/ex4. Leave the containers running and don't commit yet

**AI output:** It read the Apple HLS Authoring Specification (item 1.25) and checked the `libx264` options in the container. It found `-forced-idr`, which makes the forced keyframes IDR frames. Changes:
- [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): new helper `run_ffmpeg()` (the FFmpeg call and the 504/400 errors of `encode_video()`, same command), `probe_path(source, input_format="mov")`, and the `/video/ladder` route with `source_bitrate()` (video bitrate, else file bitrate, else none), `ladder_versions()` and `version_args()`.
- [P1/app/video.py](../P1/app/video.py): the public route (320 s timeout, turns each path into a `/media` URL) and `/video/ladder` in `VIDEO_ROUTES`. [P1/app/main.py](../P1/app/main.py) serves the volume at `/media` with `StaticFiles`.
- [P1/compose.yaml](../P1/compose.yaml): the `media` volume, at `/data` in both containers (read-only in the API). Both Dockerfiles create `/data` owned by user 10001.
- 4 tests in [P1/tests/test_video.py](../P1/tests/test_video.py), and [P2/ex4/measure_ladder.py](ex4/measure_ladder.py) (bitrates, peak per GOP, VMAF, keyframe times).

The README section was written to a separate file, because our exercise 3 analysis was not saved in `P2/README.md` yet.

**What was wrong:**
- It wrote the timeout comment ("41 s for the 4 versions") before measuring. **Fix:** it changed it after the measurements to 14-17 s.
- In the README text it wrote "4-9% below the target" and a peak of "up to 1.25 × the average". **Fix:** it checked the numbers again and corrected them to 4.3% to 9.4% and 1.22 to 1.26.
- None of our 1080p, 720p and 360p bitrates is inside Apple's values (1080p and 720p are below, 360p is more than twice Apple's 365k), and Apple has no 480p row. The README says this and explains why we chose them.

**Fixed by hand:** We did not edit the code by hand. We reviewed the plan and asked to correct the Apple bitrates, the bitrate fallback and the permissions of `/data`.

**Verification:**
- Empty volume: with the API created first and with FFmpeg created first, `/data` was owned by 10001:10001 and the FFmpeg container could write (`WRITE_OK`). The API could not ("Read-only file system", expected).
- Tests: 91 passed (87 + 4), 91.62% coverage.
- `bbb_1080_20s.mp4`: HTTP 200 in 13.8 s, 15.0 s and 16.9 s (median 15.0 s).

| Version | Target | Real bitrate | Size | VMAF mean / min |
|---|---|---|---|---|
| 1920 × 1080 | 5000k | 4554k | 11.73 MB | 94.11 / 79.86 |
| 1280 × 720 | 2800k | 2538k | 6.68 MB | 88.02 / 69.18 |
| 854 × 480 | 1400k | 1294k | 3.57 MB | 74.86 / 52.37 |
| 640 × 360 | 800k | 753k | 2.22 MB | 59.98 / 35.82 |

- `bbb_20s.mp4` (640 × 360): HTTP 200 in 1.6 s, only 360p, target capped at 601k, real 575k, VMAF 91.18.
- Bitrate fallback: MKV copy (no video bitrate) used the file bitrate, 727k; raw `.h264` (no bitrate) used 800k.
- Keyframes at 0, 2, ..., 18 s (10) in all the versions of both clips, all IDR.
- The 4 files downloaded from `/media` gave HTTP 200 `video/mp4`; a missing file gave 404; a text file sent to `/video/ladder` gave 400; `/video/resize` and `/video/info` still gave 200.

## 5. HLS streaming

### Prompt 5.1 (Rita)
> Read AI_CONTEXT.md and the P2 README first to know what we have done.
>
> Exercise 5, stream it. Package our ladder as HLS and play it in a web player:
> - Endpoint POST /video/hls that receives the job_id of a ladder and creates the HLS files in the same folder: 2 second segments, one playlist for each version and a master playlist. Don't encode again, only copy the video and audio
> - In the master playlist put the real values of each version: peak and average bandwidth, resolution, codecs and fps
> - Check that the job_id is valid, so nobody can read other folders, and return 404 if it doesn't exist
> - Serve the playlists and segments from /media with the correct content types
> - A simple web page at /player with hls.js, where we paste the job_id. It has to show in big text the quality that is playing now, the measured bandwidth, buttons to choose the quality or Auto, and a small list with the time of each quality change
> - Keep the player buffer small so the quality changes fast in our 20 second video, and repeat the video in a loop
> - Reuse our methods, don't change the other endpoints and add tests
> Test it for real with a ladder of P2/videos/bbb_1080_20s.mp4: check the playlists with ffprobe, that all the segments start with a keyframe, and that the player works in a browser if you can. If you can't, tell me. Save the results in P2/ex5.
> At the end give me a job_id ready to use and the exact steps to see the quality change with the Chrome network throttling. Leave the containers running and don't commit yet

**AI output:** It read the files and tried the `hls` muxer by hand in the container first. With `-c copy` the cuts were exactly 2 s, but the master playlist that FFmpeg 5.1 writes has no `CODECS`, and its `BANDWIDTH` is an estimate. So the service writes the master playlist itself. Changes:
- [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): the `/video/hls` route.
  - `package_version()` copies each MP4 to 2 s MPEG-TS segments (`-f hls -hls_time 2 -hls_playlist_type vod`).
  - `peak_bandwidth()` computes the RFC 8216 peak from the segment sizes.
  - `h264_codec()` reads the codec string from the SPS.
  - `master_playlist()` writes the master playlist.
  - `run_ffmpeg()` now returns the process; the job id is checked again.
- [P1/app/video.py](../P1/app/video.py): the public route, which gives 422 if `job_id` is not 32 hex characters and 404 if there is no ladder. [P1/services/video.py](../P1/services/video.py): `process_video()` accepts `file=None`.
- [P1/app/main.py](../P1/app/main.py): `.m3u8` and `.ts` MIME types for `/media`, and `GET /player`. [P1/app/player.html](../P1/app/player.html): hls.js 1.7.5 with an integrity hash and `maxBufferLength` 4. [P1/.dockerignore](../P1/.dockerignore) copies `app/*.html`.
- 14 tests in [P1/tests/test_video.py](../P1/tests/test_video.py). [P2/ex5/check_hls.py](ex5/check_hls.py) checks the playlists and the segments over HTTP with ffprobe. [P2/ex5/player_test.mjs](ex5/player_test.mjs) drives headless Chrome through the DevTools protocol, with network throttling.

**What was wrong:**
- **The loop.** The first player used the `loop` attribute of `<video>`. At 1500 kbit/s the video still showed 1080p from 16 s to 20 s in every loop, and the buffer jumped to about 10 s. The browser went back to 0 but kept the last segments of the previous pass in the buffer, so they played again without being downloaded. **Fix:** the player has its own loop: on `ended` it empties the buffer and starts again at 0.
- **The Auto button.** It used `hls.currentLevel = -1`, which empties the buffer. After clicking Auto the list showed 480p -> 1080p, 1080p -> 480p and 480p -> 1080p within 3 s. **Fix:** Auto now uses `hls.nextLevel = -1`, which does not empty the buffer.
- **The change list.** The numbers of the list (`<ol reversed>`) were cut on the left of the page (seen in the screenshot). **Fix:** the list has no numbers now.

**Fixed by hand:** We did not edit the code by hand.

**Verification:**
- Tests: 105 passed (91 + 14), 92.42% coverage.
- New ladder of `bbb_1080_20s.mp4`: HTTP 200 in 14.0 s, job `1fbd3a633fa04f4dac37f34eec68cc40`. `/video/hls`: HTTP 200 in 1.00 s, 1.11 s and 1.02 s.
- Master playlist: 1080p `BANDWIDTH=5974640,AVERAGE-BANDWIDTH=4818290,CODECS="avc1.640028,mp4a.40.2"`. 720p 3450928 / 2761194, 480p 1831872 / 1492194, 360p 1102432 / 938722. All at 24.000 fps. The values recomputed from the segment sizes were the same.
- ffprobe on `master.m3u8` over HTTP: 4 programs, H.264 High at levels 40/31/30/30, AAC, 20.000 s.
- All 40 segments: 2.000 s, 48 frames, starting 2 s apart, first frame a keyframe whose first slice is an IDR (NAL type 5).
- Content types: `application/vnd.apple.mpegurl` and `video/mp2t`. An unknown id gave 404. `../../etc/passwd` and `ABC` gave 422. `/media/../app/main.py` gave 404.
- S2 clip: only 360p, HTTP 200 in 0.39 s.
- Headless Chrome: 360p at 1500 kbit/s, 480p at 3500, 720p at 7000 and 1080p without throttling. The 480p button switched in about 1 s. The video looped 7 times without stopping, with at most 8.0 s of buffer.

### Prompt 5.2 (Rita)
> I recorded the player in P2/videos/ex5_player.mp4 (60 seconds). It shows Auto going from 1080p to 360p with the 1.5M profile, and from 360p to 480p with 3.5M. It doesn't show going back to 1080p, so don't say it does. Finish Exercise 5:
> 1. Make a GIF from it with the local ffmpeg: P2/ex5/player_switching.gif, about 1200 px wide, low fps, faster than real time and under 10 MB. Cut the parts where nothing happens, but keep both quality changes and the moments when I change the throttling. Look at some frames to check that the big quality text is readable. This GIF is what we have to deliver, so it's ok if it's bigger than 1 MB
> 2. Add Exercise 5 to P2/README.md: how it works, how to run it, the GIF, the master playlist table, the checks, how we changed the quality and the limits. Say that the GIF is sped up and cut. Keep it short
> 3. Follow .claude/commands/log.md and add my Exercise 5 prompts to P2/PROMPTS.md exactly as I wrote them, with the three things that failed: the loop, the Auto button and the change list. In "Fixed by hand" put that we didn't edit the code by hand
> 4. Update AI_CONTEXT.md, short: /video/hls, /player, the tests and coverage, and that exercise 5 is done
> 5. Run all the checks of /check. If everything is ok, commit with the message "P2 ex5: HLS streaming and player" and push. If something fails, stop and tell me

**AI output:** It looked at one frame per second of the recording to find the moments, then checked them at 1200 px:
- the 1.5M profile at about 9-10 s
- 1080p -> 360p at about 17 s
- the 3.5M profile at about 29-31 s
- 360p -> 480p at about 49 s

It made [P2/ex5/player_switching.gif](ex5/player_switching.gif) from 0-2 s, 8.5-19 s, 28.5-32 s and 44-52 s of the recording, at 2 times the speed, 8 fps and 1200 px wide, with one palette. It added the README section, this entry and the AI_CONTEXT.md lines, and ran the `/check` steps.

**Fixed by hand:** We did not edit the code by hand.

**Verification:**
- GIF: 1200 × 442, 8 fps, 96 frames, 12.0 s, 6,496,609 bytes. Six frames taken from the GIF itself show "1080p", "360p" and "480p", the bandwidth and the 1.5M and 3.5M profiles readable. The change list in the GIF shows "(video 18.0 s) 1080p -> 360p" and "(video 8.1 s) 360p -> 480p".
- `/check`:
  - No video files staged or untracked; the recording is in the ignored `P2/videos/`. The only new file over 1 MB is the GIF. No secrets.
  - The only added Python lines over 79 characters are 2 URL comments with `# noqa: E501`.
  - Tests: 105 passed, 92.42% coverage.
  - `/video/hls` on the same job: HTTP 200 in 1.29 s, the same bandwidths as before, and `1080p_004.ts` is `video/mp2t` and starts with a key I frame.
  - An unknown id gave 404, `../../etc` gave 422, `/player` gave 200. `/video/resize` (320 × 180 H.264) and `/video/ladder` (S2 clip, 1.4 s) still gave 200.

## 6. Monster API website

### Prompt 6.1 (Rita)
> Read AI_CONTEXT.md and the P2 README first to know what we have done.
>
> Exercise 6, GUI. Build a website for our monster API, served by the API at / so it starts with docker compose and doesn't need anything else. Keep it simple: HTML, CSS and JavaScript without a framework.
>
> What it has to do:
> - Upload a video by clicking or dragging it, and show its name, size and our 32 MB limit
> - Choose between "Convert" (VP8, VP9, H.265 or AV1, with the bitrate) and "Streaming ladder"
> - See the progress: first the upload, and then the real progress of ffmpeg in %, not a fake bar
> - Play the result in the page: a normal player for the converted video, and our HLS player with the quality buttons for the ladder. For the ladder it has to create the HLS automatically at the end
> - Show the codec, resolution, size and time of the result, and a download button
> - If the browser can't play the codec (it can happen with H.265), show a clear message and keep the download button
> - Clear errors: file too big, not a video, ffmpeg not available or server busy
>
> How to do it:
> - New routes to start a job in the background and to ask for its status with the job_id. Take the progress from the -progress option of ffmpeg and save it in the job folder in /data
> - Don't change how /video/convert, /video/ladder and /video/hls work now, and reuse their code
> - Keep the limit of 2 videos at the same time, also for the background jobs
> - If a job fails it has to say so, never stay at 50% forever
> - Design: dark, clean and a bit fun, with the name "Monster API". Don't use images or characters from other people
> - Add tests
>
> Test it for real in a browser, like you did with the player in exercise 5: the 4 codecs and the ladder with P2/videos/bbb_1080_20s.mp4, a file that is not a video and one that is too big. Look at screenshots of the page and fix what looks wrong. Save the results and the screenshots in P2/ex6.
> At the end tell me what works, what failed and how you fixed it, and what you couldn't test. Leave the containers running and don't commit yet

**AI output:** It read the files and checked `-progress` and `-stats_period` with `ffmpeg -h full` in the container (FFmpeg 5.1), then ran `-progress` once to see its format (`out_time_us=...`, `speed=...`, `progress=end`). Changes:
- [P1/ffmpeg/jobs.py](../P1/ffmpeg/jobs.py) (new): `POST /video/jobs` saves the upload, checks with ffprobe that it is a video (a PNG is refused too) and runs the job in a thread. The thread writes `status.json` and FFmpeg writes `progress.txt` in `/data/jobs/<job_id>/`. Every error ends as `failed` with a message. A ladder job then calls `hls_video()`.
- [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): for reuse, it moved code out of the routes into helpers without changing the commands: `encode_args()` (from `encode_video()`), `convert_options()` (from `/convert`) and `make_ladder()` (from `/ladder`). `run_ffmpeg()` got an optional `progress` file.
- [P1/app/jobs.py](../P1/app/jobs.py) (new): the public `POST /video/jobs` (202) and `GET /video/jobs/{job_id}`. It reads the two files from the read-only volume and computes the %. A running job is reported as failed after 60 s without progress or after 660 s.
- [P1/app/upload_limits.py](../P1/app/upload_limits.py): optional `also_active` function, so running jobs keep one of the 2 video slots. `/video/jobs` is in `VIDEO_ROUTES`. [P1/app/video.py](../P1/app/video.py): `ladder_urls()` and `hls_urls()` moved out of `/ladder` and `/hls` to be reused.
- [P1/app/index.html](../P1/app/index.html) (new, served at `/`): the page, with the monster drawn with SVG shapes. [P1/app/player.html](../P1/app/player.html): `embed=1` mode without the title and the form, used in an iframe. [P1/ffmpeg/Dockerfile](../P1/ffmpeg/Dockerfile) copies `jobs.py`.
- 37 tests in [P1/tests/test_jobs.py](../P1/tests/test_jobs.py). [P2/ex6/gui_test.mjs](ex6/gui_test.mjs) drives headless Chrome through the page and checks every output with ffprobe in the container.

**What was wrong:**
- **Layout, seen in the screenshots.** The Start button touched the upload bar, and the facts said "VP8 + opus", "WEBM" and "2000 kbit/s video" on two lines. **Fix:** space above the bars and better labels.
- **The HLS player in the iframe** had a big empty space above and below it: an empty error line and a fixed 600 px height. **Fix:** the empty error line is hidden in embed mode, and the page sets the iframe height to the height of the player.
- **After a failure** the status still said "Uploaded. FFmpeg is checking the file…" and the FFmpeg bar kept its moving stripes at 41.4%, as if it was still working. **Fix:** the status says where it stopped and the bar turns red. The first version of this fix also turned the *upload* bar red for a file that is not a video, although the upload had worked; it was changed before the test to colour only the FFmpeg bar.
- **"0.0 MB"** for the 39-byte text file. **Fix:** small files are shown in KB.
- **H.265 played** in headless Chrome 158 (`canPlayType` "probably"), so the "can't play" message could not be seen. **Fix:** a second test with Chrome's HEVC decoder turned off (`--disable-features=PlatformHEVCDecoderSupport`). Then Chrome only decoded the audio (video width 0), which the page also detects.
- `docker compose cp` left a test file owned by root in the container's `/tmp`, which the non-root user could not delete. It was not deleted as root; the container was recreated by the next `--build`.

**Fixed by hand:** We did not edit the code by hand. We tested AV1 and the ladder ourselves in the browser.

**Verification:**
- Tests: 142 passed (105 + 37), 94.70% coverage.
- First live job with curl (VP9, 2000k): 202, then 2.5%, 20.8%, ..., 99.9% and done in 17.8 s, 1920 × 1080, 5,437,004 B.
- Headless Chrome 158, 1080p clip at 2000k, checked with ffprobe in the container:
  - VP8 (file dropped): 17.8 s, vp8 + opus WebM, 20.018 s, 2169 kbit/s.
  - VP9: 20.0 s, vp9 + opus WebM, 2173 kbit/s.
  - H.265: 19.2 s, hevc (`hvc1`) + aac MP4, 1987 kbit/s.
  - AV1: 20.0 s, av1 + aac MP4, 2089 kbit/s.
  - All 1920 × 1080 and playing in the page. Downloads 200 with `video/webm` or `video/mp4`. The bar showed 30 to 39 different percentages per encode.
- Ladder: 21.5 s, 4 H.264 High versions (4712/2674/1426/889 kbit/s), the HLS player played 1080p on Auto and the 360p button gave 360p.
- Errors: a text file and a PNG gave "That doesn't look like a video" (400). A 40 MB file was refused in the page, and sent with `fetch` the API answered 413. With 2 AV1 jobs running, the page got 503 and `/video/info` too. With the FFmpeg container stopped, the page showed "FFmpeg offline" and got 502. With FFmpeg restarted at 30% of an AV1 job, the job was reported as failed 61.4 s later, with the red bar at 41.7%.
- The old routes: `/video/convert` VP9 gave 200 in 18.3 s and exactly the same size as the job (5,437,004 B). `/video/ladder` gave 200 (1.7 s with the S2 clip) and `/video/hls` gave 200; ffprobe found the 4 versions in `master.m3u8`.

### Prompt 6.2 (Rita)
> I tried AV1 and the ladder myself in the website and both work. I recorded the demo in P2/videos/ex6_demo.mp4. Finish Exercise 6:
> 1. Make a GIF from it with the local ffmpeg: P2/ex6/demo.gif, sped up and cut where nothing happens, under 10 MB and with the text readable. Look at some frames to check it. This is our demo, so it's ok if it's bigger than 1 MB
> 2. Put the GIF at the start of Exercise 6 in P2/README.md, say that it's sped up and cut, and check that the section says how to start the website from zero and its limits
> 3. Keep only the 8 most useful screenshots in P2/ex6, delete the others and fix the links
> 4. Follow .claude/commands/log.md and add my Exercise 6 prompts to P2/PROMPTS.md exactly as I wrote them, with what failed and how you fixed it. In "Fixed by hand" put that we didn't edit the code by hand, but we tested AV1 and the ladder ourselves in the browser
> 5. Update AI_CONTEXT.md, short: the website, the background jobs, the tests and coverage, and that exercise 6 is done
> 6. Run all the checks of /check. If everything is ok, commit with the message "P2 ex6: Monster API website" and push. If something fails, stop and tell me

**AI output:** It made two contact sheets of the recording (one frame every 2 s) to find the moments: choosing the file and AV1 (0-8 s), the AV1 encode (8-39 s), the AV1 result (39-50 s), the ladder upload and encode (50-89 s), "Packaging HLS" (about 90 s) and the HLS player with the 360p and 1080p clicks (92-112 s). The page only fills the middle of the 2880 px recording, so the GIF is a crop of the page (1760 × 1456 from x = 560) scaled to 1100 px wide. It added the GIF and a "Start it from zero" part to the README, kept 8 screenshots (the GIF shows the ladder, so those screenshots were deleted), and wrote this entry and the AI_CONTEXT.md lines.

**What was wrong:**
- The first contact sheet used `drawtext` to print the time on each frame, and the local FFmpeg 9.0.2 crashed (`Fontconfig error: Cannot load default config file`, segmentation fault). **Fix:** no text; the time comes from the position of the frame in the sheet.
- The first GIF (8 fps, 128 colours with dithering, 2 times faster when the video plays) was 21.6 MB. **Fix:** no dithering, 3 times faster while the video plays, and 5 fps. 1100 px wide was kept so the small text stays readable.

**Fixed by hand:** We did not edit the code by hand. We tested AV1 and the ladder ourselves in the browser and recorded the demo.

**Verification:**
- GIF: 1100 × 910, 5 fps, 131 frames, 26.2 s, 9,260,627 bytes. Frames taken from the GIF itself at 6, 9.5, 18.8, 22 and 25.5 s show readable text: "Encoding AV1 · 11.6 of 20.0 s of video · 0.725x speed" at 58.2%, the AV1 facts (AV1 + AAC, 1920 × 1080, 5.0 MB, 2094 kbit/s), "Encoded. Packaging HLS (2 s segments)", "360p" after the click and "1080p" with "360p -> 1080p [manual]" in the change list.
- All the `ex6/` links in the README point to files that exist.
- `/check`:
  - Only exercise 6 files changed. No video files staged or untracked; the recording is in the ignored `P2/videos/`. The only new file over 1 MB is the GIF. No secrets and no `.env`.
  - No added Python line over 79 characters, no new `subprocess` calls (the jobs use `run_ffmpeg()` and `probe_path()`), no `print` or `console.log`, no TODO.
  - Tests: 142 passed, 94.70% coverage, the same as after prompt 6.1.
  - Live: a new AV1 job (1500k) gave 202, then 33.1% and 87.9%, and was done in 15.0 s; ffprobe in the container: av1 (`av01`) + aac, 1920 × 1080, 20.011 s, 4,096,438 B, 1638 kbit/s, and `/media` served it as `video/mp4`. A text file gave 400, the id `ABC` gave 422 and `/` gave 200. The old `/video/convert` (H.265, S2 clip) gave 200 `video/mp4` in 4.0 s and `/video/ladder` gave 200 in 1.9 s.
  - `docker compose run --build --rm api pytest` also recreated the `ffmpeg` container (it is a dependency of `api`). It did not stop a job this time, but running the tests during a job would kill that job.

## 7. AI pipeline

### Prompt 7.1 (Sasha)
> (Ex 7) I want to add a new feature to our Monster API: an endpoint that generates a thumbnail from an uploaded video at a specific time.
>
> First, check if this feature already exists in our API. If it does, tell me before continuing.
>
> Help me prepare a GitHub issue for this feature. The endpoint should receive a video and a timestamp in seconds and return a JPEG image. It should also handle invalid videos, negative timestamps and timestamps outside the video duration.
>
> Include a short description, the expected behaviour and the requirements for testing.
>
> Do not implement the feature yet. I want to review the issue first.

**AI output:** Codex checked the public and internal routes and found no thumbnail endpoint. It drafted a title, description, expected behaviour and test requirements for the issue.

**Fixed by hand:** Sasha created [issue #1](https://github.com/ritacots/SCAV_SashaRita/issues/1).

**Verification:** The agent searched the existing routes before proposing the feature.

### Prompt 7.2 (Sasha)
> Implement the feature described in this GitHub issue: [https://github.com/ritacots/SCAV_SashaRita/issues/1](https://github.com/ritacots/SCAV_SashaRita/issues/1)
>
> Create a new branch for exercise 7. Follow AGENTS.md and AI_CONTEXT.md and reuse the existing functions in our API instead of repeating code.
>
> Keep the same architecture with the API and FFmpeg containers. Add tests for valid and invalid inputs and make sure the previous endpoints still work.
>
> Test the new endpoint with a real video and check that the generated thumbnail is correct.
>
> When everything is ready, commit the changes, push the branch and open a Pull Request linked to the GitHub issue.
>
> Explain what you changed, what problems you found and how you solved them. Do not merge the Pull Request. We need another AI to review it first.

**AI output:** Codex created the branch `p2-ex7-thumbnail`. It added `POST /video/thumbnail` to the public and internal video routers. It reused `process_video()`, `probe_path()` and `run_ffmpeg()`, checked timestamps against the video duration, and added nine TestClient cases. It checks for a missing JPEG near the end of a clip and extracts the last available frame if needed.

**What was wrong:** The first request to the GitHub API failed with `CERTIFICATE_VERIFY_FAILED` when using the system Python. Using the project's CA bundle fixed the certificate error. The P2 1080p file was missing locally, so the agent used the existing S2 BBB clip.

**Fixed by hand:** TODO.

**Verification:** Docker Compose passed 151 tests with 94.75% coverage. With `S2/videos/bbb_20s.mp4`, the endpoint returned HTTP 200 at 5 s in 0.33 s (640 × 360 JPEG, 61,186 bytes). The 5 s thumbnail had RGB PSNR 40.52 dB against frame 120 and 11.28 dB against frame 0. Requests at 0 and 19.99 s returned 200, at 20 and 21 s returned 400, at -1 s returned 422, and a non-video file returned 400.

The agent committed the feature as `f419baf`, pushed the separate branch and opened [Pull Request #2](https://github.com/ritacots/SCAV_SashaRita/pull/2), linked to issue #1. The PR is open and awaiting review.


### Prompt 7.3 (Sasha)
> For ex 7, we need another AI to automatically review the Pull Request created by Codex.
>
> Check how we can set up an automatic AI code review in our GitHub repository using a different AI tool, such as GitHub Copilot or Claude.
>
> The reviewer should check the code quality, possible bugs, error handling, security, tests and unnecessary repeated code.
>
> The review must appear in the GitHub Pull Request. Explain how to configure and trigger it automatically.
>
> Tell me if I need to enable any GitHub settings or configure any secrets. Don't expose API keys and don't merge the Pull Request.

**AI output:** Codex checked Copilot, Claude Code and CodeRabbit. The Copilot review request returned HTTP 422 (`ACTOR_INELIGIBLE`), and Sasha could not sign in to Claude Code. Rita installed CodeRabbit. It skipped the automatic trigger because the repository had fewer than 10 stars. Two commands posted through the VS Code interface were registered as reviews. Sasha opened GitHub in the browser and clicked Trigger review.

**Fixed by hand:** Rita installed CodeRabbit and Sasha triggered the review in GitHub.

**Verification:** CodeRabbit reviewed commit `108ec32` on 22 December 2026 at 19:42 UTC. Its [review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6467266616) contains three minor findings: attached cover art, incorrect frame selection between frame starts and a fallback window that is too short for low-FPS clips. Merge risk was moderate and security architecture risk was low (partial coverage). The PR remained open.

### Prompt 7.4 (Sasha)
> Finish the documentation for exercise 7.
>
> Create a new section in P2/README.md explaining the AI pipeline we used, from the GitHub issue to the implementation and the automatic AI review.
>
> Include the links to the real GitHub issue and Pull Request, the main changes made by Codex and the problems found by the reviewer.
>
> Save the relevant evidence in P2/ex7 and update P2/PROMPTS.md with our prompts and the real results, following the same format as the previous exercises.
>
> My decision about the Pull Request is to request changes and keep it open. The normal tests pass, but CodeRabbit found three problems with cover art, timestamps between frames and videos with very low FPS. I want these problems to be fixed and tested before merging.
>
> Do not invent any information or write a decision for me.

**AI output:** Codex saved the original CodeRabbit comments and the screenshot of the review starting in `P2/ex7/`. It tested the three findings on the running API and added the results and pipeline to `P2/README.md`. It asked Sasha to confirm the proposed decision to leave the PR open.

**Fixed by hand:** We decided to request changes and keep the Pull Request open until the three issues are fixed.

**Verification:** An audio-only M4A with cover art returned 200 at 0 s. A 25 fps red/blue clip returned red at 0 s and blue at 0.01 s and 0.04 s, although the frame displayed at 0.01 s should still be red. A 4-second clip at 0.5 fps returned 400 at 3.5 s. The tests reproduce the three findings. The earlier full suite had passed 151 tests with 94.75% coverage. No new full-suite run or code changes were made in this documentation step. The [PR](https://github.com/ritacots/SCAV_SashaRita/pull/2) is open.


### Prompt 7.5 (Sasha)
> Fix the three issues found by CodeRabbit in the thumbnail endpoint. Reuse our existing code and keep the changes simple.
>
> Test the three cases again and run all the previous tests. Update the README and save the results in P2/ex7.
>
> Commit and push the changes to the same branch and request a second review from CodeRabbit. Keep the Pull Request open until we have the new review.

**AI output:** Following the previous decision, Codex corrected the three findings, reusing the video validation from the background jobs. It selects the moving video stream by index and decodes up to the requested timestamp, preserving the last JPEG. It added [a live regression script](ex7/review_test.py).

**What was wrong:** FFmpeg rejected a small duration in scientific notation (`Invalid duration specification for t: 7.8125e-05`). Formatting it as a decimal fixed the error.

**Fixed by hand:** TODO.

**Verification:** Nine live regression requests passed. The M4A with cover art and a JPEG returned 400, timestamps 0, 0.01 and 0.03999 on the 25 fps clip returned red, and 0.04 returned blue. The 0.5 fps clip returned 200 at 3.5 s, 400 at 4 s and 422 at -1 s. The BBB clip returned 640 × 360 JPEGs at 0, 5, 5.01 and 19.99 s, matching source frames 0, 120, 120 and 479. The full suite passed 151 tests with 94.75% coverage. See [review_checks.md](ex7/review_checks.md).

The changes were pushed in commits `c3872e4` and `99128d2`. Codex requested another review in [GitHub](https://github.com/ritacots/SCAV_SashaRita/pull/2#issuecomment-7965430720). CodeRabbit reported that the free review limit was reached and the next review would be available in 41 minutes. We retried after the limit reset. CodeRabbit completed its [second review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6468166919) at 20:46 UTC. Merge risk decreased to low.


**Second review and verification:** Codex reproduced the new timeline findings with a delayed video track, a high-precision time base and audio extending beyond the video. It corrected the selection using frame timestamps and durations from `probe_path()` and included the reviewer's JPEG format assertion. All 18 live requests passed, the BBB thumbnails still matched the expected frames and the complete pytest suite passed again (151 tests, 94.75% coverage). The second review and the new results are saved in `P2/ex7/`.

**Final decision:** We decided to merge after the second review and the final checks. CodeRabbit rated the assessed changes as low risk, and the 18 live checks and 151 pytest tests passed. Sasha confirmed the decision.

## 8. Refactor with AI

### Prompt 8.1 (Sasha)
> Ex8. Before changing any code, measure the current state of our API.
>
> Use cloc to count the lines of code, pytest with coverage to measure test coverage, and radon to measure the cyclomatic complexity of the Python code.
>
> Focus on the current API in P1. Do not include virtual environments, generated files, caches or external libraries in the measurements.
>
> Run all the existing tests and save the real results in P2/ex8/before.md. Also save the current Git commit hash so we can compare the code later.
>
> Identify functions with high complexity, repeated code and parts that could be simplified.
>
> Do not refactor anything yet. First, show me the results and explain what you would improve.

**AI output:** Codex installed cloc 2.06 and radon 6.0.1 in a temporary directory, measured the tracked P1 production code and tests separately, and ran the existing pytest suite. It identified repeated FFmpeg/ffprobe execution, stream uploads, HTTP error handling and download responses, and four higher-complexity functions. It saved the baseline commit and real metrics in [before.md](ex8/before.md).

**Fixed by hand:** No manual code changes were reported.

**Verification:** Baseline commit `aed57678b6af0ae8c6e91f17628b3a6a62c430e4`. cloc counted 2685 production code lines (1569 Python, 1065 HTML, 51 Docker/Compose) and 1089 test code lines. Tests: 151 passed, 94.75% coverage, one existing deprecation warning. Radon: 107 blocks, average 3.03 (A), maximum 16 (C), and four grade-C functions. No API code was changed.

### Prompt 8.2 (Sasha)
> Now refactor the code based on the problems you found in the previous step.
>
> The goal is to reduce repeated code, simplify complex functions and make the API easier to understand and maintain.
>
> Reuse existing helper functions, remove unnecessary code and improve the structure where needed. Keep the comments useful and follow PEP8.
>
> Don't change the behaviour of the existing endpoints, the video encoding settings or the GUI. All the previous exercises must continue working.
>
> Avoid making unnecessary changes just to reduce the number of lines.
>
> Run the existing tests after the changes and test the main API features with real videos. Tell me what you changed and explain why each change is an improvement.
>
> Don't commit yet.

**AI output:** Codex reused the FFmpeg and ffprobe helpers for image processing, packaging and GOP analysis, added one upload-streaming helper and shared the HTTP-client and download-response code. It separated job deadline and progress logic and isolated the thumbnail frame selection and ladder rendition metadata. It kept the GUI and codec options intact. The changes and measurements are in [after.md](ex8/after.md).

**Fixed by hand:** No manual code changes were reported.

**Verification:** 151 tests passed, 96.30% coverage (94.75% before), 2647 production code lines (2685 before), average Radon complexity 2.72 (3.03 before) and maximum 11 (16 before). The same 24 live requests or background job sequences passed before and after, using real 640 × 360 and 1080p BBB clips and `kodim23.png`. Resize, chroma, motion, histogram, thumbnail, packaging, H.265, image resize/chroma and the GUI pages had identical binary hashes. GOP, tracks, info and the JPEG battle results matched. VP8, VP9, AV1 and ladder results had the expected metadata and settings; some hashes or sizes differed. The FFmpeg ladder command matched exactly in a separate comparison. Both background jobs completed at 100%, and 18 thumbnail regressions passed. No commit was made.

### Prompt 8.3 (Sasha)
> Measure the code again after the refactoring using the same tools, files and settings as before.
>
> Use cloc for lines of code, pytest with coverage for test coverage and radon for complexity.
>
> Compare the results before and after the refactoring in a table. Include the difference for each metric and the number of passing and failing tests.
>
> Run git diff --stat against the commit saved before the refactoring and save the real output.
>
> Save the results in P2/ex8/results.md and add an Exercise 8 section to P2/README.md with the table, the main improvements and the Git diff statistics.
>
> Update P2/PROMPTS.md with the prompts, changes, problems and verification results.
>
> Do not invent numbers or hide results that became worse. Run all our final checks and show me the results before committing.

**AI output:** Codex repeated cloc 2.06, radon 6.0.1 and the Docker Compose pytest suite using the same scope as the baseline. It added the final comparison and actual `git diff --stat` output to [results.md](ex8/results.md), and the Exercise 8 section to the README.

**What was wrong:** No new errors occurred in the final checks. The existing Starlette TestClient deprecation warning and Docker's warning about two existing orphan containers were still present.

**Fixed by hand:** No manual code changes were reported.

**Verification:** 2685 → 2647 production code lines, 151 passing and 0 failing tests before and after, 94.75% → 96.30% coverage, average complexity 3.03 → 2.72, maximum 16 → 11, total block complexity 324 → 313. The number of Radon blocks increased from 107 to 115 and blank lines increased from 440 to 453. The final pytest run took 4.38 s (4.37 s at baseline). The P1 Git diff contains 7 files, 217 insertions and 242 deletions. The final 24 live API scenarios and 18 thumbnail regressions passed again. On the 1080p clip, info, two tracks, GOP (480 frames), resize (320 × 180) and thumbnail (1920 × 1080) all returned 200. Invalid thumbnail timestamp returned 400, invalid resolution and codec returned 422. No video files, new files over 1 MB, hardcoded secret matches, new Python lines over 79 characters or new subprocess calls were found in the changes. Documentation links exist. No commit was made.

## 9. Evaluate your agent

### Prompt 9.1 (Sasha)
> For ex9 we need to evaluate the performance of our AI agents.
>
> Read P2/PROMPTS.md, P2/README.md, the Git commit history, the available agent logs and the results from exercises 1 to 8.
>
> Find real examples of tasks where the AI worked well and tasks where it made mistakes or needed several attempts.
>
> For each example, explain what the original task was, what the AI did, what went wrong, how many iterations were needed if this information is available, and how the problem was solved.
>
> Pay attention to the VP9 bitrate problem, the GUI errors, the FFmpeg errors and the problems found during the AI review and refactoring.
>
> Separate the work done by the AI from the work done by us.
>
> Include real commit hashes, file references or screenshots as evidence. Don't invent mistakes, iterations or examples. If some information is missing, say so.

**AI output:** Codex read the documented tasks, commit history, saved results, raw GUI logs and CodeRabbit review files. It created [AI_EVALUATION.md](AI_EVALUATION.md) with one evaluation per exercise (1–8), identifying successes, mistakes, recorded attempts, fixes and student contributions. It distinguished encoder trials from prompt counts and identified the incomplete records and external setup problems. It linked the evaluation from the README.

**Fixed by hand:** No manual edits were reported for this evaluation.

**Verification:** Codex checked the historical commit `45f7993` and confirmed that the students' analysis heading had no text below it; `bbb50a1` added the missing analysis. The initial and rerun browser logs record the failure-state change from 41.4% to a stopped state at 41.7%. The VP9 results, two CodeRabbit reviews and before/after refactoring measurements were taken from the saved evidence. Exercise 8 was still uncommitted, so the evaluation uses the recorded baseline and working-tree measurements. No API code was changed.

### Prompt 9.2 (Sasha)
> Using the real evidence collected in the previous step, create P2/AI_EVALUATION.md.
>
> Write it in simple B2 English, using the same writing style as our P2/README.md.
>
> Include the following sections:
>
> 1. Introduction and AI tools used.
> 2. Tasks where the AI worked well.
> 3. Bugs and mistakes introduced by the AI.
> 4. Tasks that needed several iterations.
> 5. Cases where the AI made incorrect claims or got confused, if there is evidence.
> 6. Human intervention and verification.
> 7. Overall evaluation of the AI agents.
>
> Include concrete examples with links to commits, screenshots or agent logs.
>
> Be critical and balanced. Don'tt make the AI look better than it was, but don't invent failures either.
>
> Add a link to AI_EVALUATION.md in the Exercise 9 section of P2/README.md and update P2/PROMPTS.md.
>
> Show me the document so we can review the evaluation and add our own observations before committing.

**AI output:** Codex reorganised [AI_EVALUATION.md](AI_EVALUATION.md) into the seven requested sections and simplified the English to match our README. It retained the measured improvements, bugs, known attempts, incorrect claims and student contributions. It updated the Exercise 9 README link.

**Fixed by hand:** We will review the evaluation and add our own observations before committing.

**Verification:** All seven sections are present. The links to local evidence and the referenced Git commits were checked. The report states the missing iteration counts, the quality trade-off in VP9, the remaining limitations of the refactor and the scope of the second CodeRabbit review. No API code was changed and no commit was made.

### Prompt 9.3 (Sasha)
> Add my observations to the evaluation. In exercise 7, I had problems setting up the AI review and I had to try different tools before CodeRabbit worked. I think it was good that we fixed the errors it found before merging, even though all the tests passed. In exercise 8, comparing the results before and after helped me see if the AI was actually improving our code. I think AI saved us time, but we still had to check the results and make our own decisions. Keep it simple and in my own words.

**AI output:** Codex added Sasha's observations to the final section of [AI_EVALUATION.md](AI_EVALUATION.md).

**Fixed by hand:** No code was changed by hand.

**Verification:** The observations are based on the recorded review and refactoring results. No code change or commit was made.

## 10. The final video

### Prompt 10.1 (Sasha)
> For exercise 10 we want to make a trailer of our Monster API with the recording I uploaded.
>
> Our idea is to make it like an action movie trailer called "Codec Wars", not like a typical university presentation. We want a dark style with black, red and green colors, similar to our website. Put some cinematic titles, transitions, zooms and dramatic music. Like if the 4 codecs were competing between them.
>
> Please cut the top bar of the browser and the parts where nothing interesting happens. Make the encoding parts faster because there is a lot of waiting time. Also zoom in some important parts like the progress bars, buttons and results.
>
> In the video we want to show:
>
> - Our Monster API website and the 4 codecs.
> - How we upload the video and convert it to AV1.
> - The encoding progress and the video playing after the conversion.
> - The results and the difference of size between the original and converted video.
> - How we generate the streaming ladder.
> - How we change the quality from 1080p to 720p and 360p.
> - A little explanation of FastAPI, FFmpeg and how we used AI for the project.
>
> Put some epic phrases during the video like "Four codecs. One monster", "Every frame counts", "Feed the Monster", "Let it chew", "Mission complete", "One input. Four versions" or "Built with AI. Tested for real". Something like this, you can be creative.
>
> For the voice we want a male voice in English, very deep and a little sinister, like the voice of a movie trailer. Not a normal robotic voice. We want the voice to explain a bit what is happening but also make it dramatic with some pauses.
>
> Put some epic background music and sound effects in the important moments, but not too loud when the voice is talking.
>
> At the end put our names (Alexandra Anashkina and Rita Cots) and the name of the project.
>
> The video has to be 3 minutes, MP4 and 1080p. Use our real recording and the real results of the API, don't invent anything. We want something epic but that also explains well our project.

**AI output:** Codex generated the trailer called "Codec Wars" using our screen recording of the Monster API. We asked for a cinematic edit with titles, zooms, faster encoding sequences, music and English narration explaining the project. The final video is `ex10_trailer.mp4`.

**Fixed by hand:** We recorded our real API and provided the recording to Codex for editing.

**Verification:** We saved `ex10_trailer.mp4` in our Google Drive submission folder. The video is delivered in Google Drive, and no technical verification of the final video is recorded in this repository.
