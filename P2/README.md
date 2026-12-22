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

## Exercise 3 - Codec Wars

We compared VP8, VP9, H.265 and AV1 on the same clip at the same bitrate. Claude Code wrote the script and produced the measurements, the table and the chart. The analysis at the end is ours.

### How we did the comparison

- **Input:** `P2/videos/bbb_1080_20s.mp4` (1920 × 1080, 24 fps, yuv420p, 480 frames), without audio.
- **Same bitrate:** 2000 kbit/s for the four codecs, with **two passes**. The first pass analyses the video and the second one encodes it using that analysis to hit the bitrate.
- **Normal quality modes,** not the realtime VP9 settings of `/video/convert`:

| Codec | Encoder | Settings | Container |
|---|---|---|---|
| VP8 | `libvpx` | `-deadline good -cpu-used 1` | WebM |
| VP9 | `libvpx-vp9` | `-deadline good -cpu-used 1 -row-mt 1` | WebM |
| H.265 | `libx265` | `-preset medium` | MP4 |
| AV1 | `libsvtav1` (SVT-AV1 4.2) | `-preset 6` | MP4 |

- **Local FFmpeg 9.0.2,** because it has `libvmaf` and the container does not. Before writing the script, the agent checked that `libsvtav1` supports two passes in this FFmpeg.
- **Time:** both passes together. Each codec was encoded 3 times in rounds (VP8, VP9, H.265, AV1, then again), so that if the laptop got hot it affected all the codecs. The table shows the median. The laptop was plugged in and the Docker containers were stopped.
- **Real bitrate:** the sum of the video packet sizes divided by the duration (20 s). It does not include the container overhead. The size column is the whole file.
- **Quality:** VMAF (model `vmaf_v0.6.1`) of each output against the original, computed once per codec. The script checks that every output has the same resolution, fps, pixel format and number of frames as the original. It also checks that VMAF compared exactly 480 frames.

The exact commands, the presets, the FFmpeg version and the CPU are in [commands.md](ex3/commands.md).

### Results

| Codec | Time, median (s) | Times of the 3 runs (s) | Size (bytes) | Real bitrate (kbit/s) | vs. 2000k | VMAF mean | VMAF min |
|---|---|---|---|---|---|---|---|
| VP8 | 25.8 | 24.3, 26.8, 25.8 | 4,989,839 | 1994 | −0.3% | 88.11 | 56.58 |
| VP9 | 117.9 | 117.9, 126.3, 117.3 | 5,014,947 | 2004 | +0.2% | 93.57 | 76.35 |
| H.265 | 30.9 | 31.3, 30.7, 30.9 | 4,879,129 | 1948 | −2.6% | 93.26 | 86.11 |
| AV1 | 25.0 | 25.0, 24.1, 25.9 | 4,995,141 | 1997 | −0.2% | 95.41 | 86.98 |

![VMAF, encoding time, real bitrate and file size of the four codecs](ex3/chart.png)

In the time chart, the bar is the median and the grey dots are the 3 runs. The full results, with the harmonic mean of VMAF and the checks, are in [results.csv](ex3/results.csv) and [results.md](ex3/results.md).

**Why we repeated the measurements.** The first version of the script had two problems:
- **VMAF was wrong for VP8 and VP9.** WebM stores timestamps in milliseconds, so at 24 fps they are rounded, and `libvmaf` compared some frames with the wrong frame of the original (481 frames, some with a VMAF of 2). The script now pairs the frames by number.
- **The H.265 time was 1087 s in one run and 28.9 s in another,** for the same output file, byte for byte.

Both are explained in [results.md](ex3/results.md) and in the [agent log](PROMPTS.md#3-codec-wars).

### How to run it

From the repository root, with the local FFmpeg (it needs `libvmaf`) and matplotlib:

```bash
python P2/ex3/codec_wars.py
```

It takes about 11 minutes on our laptop. The encoded videos, the pass logs and the per-frame VMAF files are saved in `P2/videos/ex3/`, which is not in Git. To time it the same way, stop the containers first (`docker compose stop` from `P1/`) and start them again afterwards (`docker compose start`).

### Limits of the test

- **One clip:** 20 seconds of an animated film (Big Buck Bunny). Other content, such as live action, film grain or screen recordings, can give different results.
- **One bitrate:** 2000 kbit/s at 1080p. The differences between codecs can change at other bitrates and resolutions.
- **One preset per encoder:** the presets of different encoders are not equivalent, and each encoder can be made faster or slower. The SVT-AV1 preset (6) was our choice, because SVT-AV1 has no "normal" mode. The encoding times compare these settings, not the codecs in general.
- **One computer:** a laptop with an Intel Core i7-1355U, running Windows. The times depend on the CPU, the number of threads each encoder uses and the temperature, and 3 runs is a small sample.
- **One quality metric:** VMAF with the default model `vmaf_v0.6.1`, which was trained for 1080p video watched on a TV. It is one score, not a viewing test with people.
- **The reference is already compressed:** the original clip is H.264 at about 8.3 Mbit/s, not the uncompressed master. VMAF measures how close each output is to that file.
- **The bitrates are not exactly equal:** H.265 used 2.6% less than the target, and the others were within 0.3%.
- **AV1 is not exactly repeatable:** its output changed by a few kB between runs. The VMAF in the table is from the last run.
- **Different FFmpeg than the API:** the test uses the local FFmpeg 9.0.2. The `/video/convert` endpoint runs in the container (FFmpeg 5.1, with the encoder versions of Debian 12) with other settings, so its results are not the same.

[Agent log](PROMPTS.md#3-codec-wars)

### Our analysis: when is AV1 worth it?

As we can observe from what we have done in the exercises, AV1 has the highest VMAF mean (95.41), followed by VP9 (93.57). The difference of these two is 1.84 points, even though they use almost the same bitrate. In contrast, VP8 has the lowest VMAF minimum (56.58), so it has the worst moments. AV1 has the highest minimum (86.98). 

For the encoding time, AV1 took 25 seconds, almost the same as VP8 that took 26s, that is faster than H.265 (31s) and much faster than VP9 (118s). We expected AV1 to be slower as we have seen in theory that it requires more processing. 
However, this result can be explained by the encoder settings we used. For AV1, we used SVT-AV1 with preset 6, which is around the middle of its preset range (from -2, the slowest, to 13, the fastest). For H.265, we used the medium preset of x265. These presets are not directly equivalent, so they do not necessarily offer the same balance between encoding speed and quality. Therefore, AV1 being faster in our test does not mean that it is always faster than H.265.

We have to consider also that the times would have not been the same with another preset or computer, so this results only applu to our presets and computer. 

As we also know from theory, there are other factors that affect, not only quality. We also need to consider compatibility with devices. For example, older devices may not support AV1 decoding, while newer devices are more likely to support it. Licences are also important: VP8, VP9 and AV1 are designed to be royalty-free, while H.265 has more complex patent licensing.

In real life, we would use each codec this way: AV1 for streaming platforms, where reducing file size and bandwith is important and devices suport it and H.265 to store or play 4K videos on modern TVs and devices, because it offers good quality and has wide hardware support.

## Exercise 4 - Encoding ladder

`POST /video/ladder` receives a video and creates 1080p, 720p, 480p and 360p versions in H.264 + AAC (MP4), for HLS in exercise 5.

| Field | Values |
|---|---|
| `file` | any video FFmpeg can read (MP4, MOV, MKV, WebM...), up to 32 MB |

How it works:

- The FFmpeg container probes the source once with `probe_path()` (now with an optional `input_format`, `None` = detect the format) to get its height and bitrate.
- **No upscaling:** versions taller than the source are skipped. A 720p source gives 720p, 480p and 360p; a source smaller than 360p gets one version at its own height (made even).
- **Aspect ratio and even sizes:** `scale=-2:<height>` computes the width from the aspect ratio and rounds it to an even number (854 × 480 for 16:9).
- **Not more bitrate than the source:** each target is capped at the bitrate of the source. MKV and WebM often have no video bitrate, so then we use the bitrate of the whole file, and if there is none (for example a raw `.h264` stream), the normal ladder bitrate.
- **One FFmpeg run** decodes the video once and `split` sends the frames to one scale filter per version, so all the versions have the same frames and timestamps. The part of `encode_video()` that runs FFmpeg and turns errors into 504/400 is now the helper `run_ffmpeg()`, used by both. The command of the other routes did not change.
- **Same keyframes:** `-force_key_frames "expr:gte(t,n_forced*2)" -forced-idr 1 -sc_threshold 0` gives an IDR frame every 2 seconds of video time (Apple item 1.13) and no extra keyframes at scene cuts.
- **Rate control:** capped VBR, `-b:v <target> -maxrate 1.1 × target -bufsize 2 × target`, `-preset fast -profile:v high`, `yuv420p` and `+faststart` so browsers can play the files. Audio: first track only, AAC 128k stereo, the same in every version.

### Where the videos are saved and how they are returned

The four videos are too big to return in one response, and exercises 5 and 6 need them as files. Both containers mount a Docker volume called `media` at `/data` (read-only in the API). Each request gets a folder with a random id, never the uploaded filename:

```
/data/ladder/<job_id>/1080p.mp4, 720p.mp4, 480p.mp4, 360p.mp4
```

The endpoint returns JSON, and the API serves `/data` at `/media`, so every URL plays in the browser:

```json
{"job_id": "9e63c211...", "renditions": [
  {"name": "1080p", "width": 1920, "height": 1080, "bitrate": 5000,
   "size": 11726670, "url": "/media/ladder/9e63c211.../1080p.mp4"}, ...]}
```

Both Dockerfiles create `/data` owned by user 10001. Docker copies the owner of the mount point into a new, empty volume, so the FFmpeg container can write there without root whichever container starts first. We tried it with an empty volume in both orders ([checks.md](ex4/checks.md)).

Example (Git Bash, from the repository root):

```bash
curl -F "file=@P2/videos/bbb_1080_20s.mp4" http://localhost:8000/video/ladder
```

We also called it from `http://localhost:8000/docs` with the 1080p clip:

![POST /video/ladder in the docs page](ex4/ladder.png)

### Bitrates

We compared our ladder with the H.264 16:9 table of the [Apple HLS Authoring Specification](https://developer.apple.com/documentation/http-live-streaming/hls-authoring-specification-for-apple-devices) (item 1.25). Apple says it is "one possible set of bit rate variants", not a rule.

| Version | Pixels | Ours | Apple, same or nearest size | Inside Apple's values? |
|---|---|---|---|---|
| 1080p (1920 × 1080) | 2 073 600 | 5000k | 1920 × 1080: 6000k and 7800k | No, below |
| 720p (1280 × 720) | 921 600 | 2800k | 1280 × 720: 3000k and 4500k | No, slightly below |
| 480p (854 × 480) | 409 920 | 1400k | no 480p row; 768 × 432: 730k and 1100k, 960 × 540: 2000k | Between the two nearest rows |
| 360p (640 × 360) | 230 400 | 800k | 640 × 360: 365k | No, more than twice Apple's |

Why we chose them:

- **1080p and 720p below Apple.** Our source is already H.264 at about 8.3 Mbit/s, and re-encoding cannot add quality back. Big Buck Bunny is animation with large flat areas, which compresses well. At 5000k the 1080p version has VMAF 94.11.
- **480p.** Apple has no 480p row. 854 × 480 is between 768 × 432 and 960 × 540 in pixels, and 1400k is between their bitrates (1100k and 2000k).
- **360p above Apple.** It is the lowest version of our ladder (Apple goes down to 416 × 234 at 145k), and we kept a step of about 1.75 times from 480p. For viewers with a very slow connection, Apple's 365k would be better.
- **Steps between versions.** From 1080p to 720p and from 720p to 480p there are 2.25 times fewer pixels, and the bitrate goes down 1.79 and 2.0 times: the smaller versions get a little more bits per pixel, because each block covers more of the picture. From 480p to 360p there are only 1.78 times fewer pixels, and the bitrate goes down 1.75 times, almost the same.
- **Peak:** for VOD Apple asks that the peak is at most 200% of the average (item 1.30) and that the playlist declares the measured peak and average within 10% (items 1.26 and 1.27). `-maxrate` 1.1 × target keeps the peak close to the average.

### Results

Measured with [measure_ladder.py](ex4/measure_ladder.py) (local FFmpeg 9.0.2 with libvmaf). The versions were made by the API (FFmpeg 5.1 in the container) and downloaded from their `/media` URLs. For VMAF, each version is scaled back to the size of the original (bicubic) and the frames are paired by number, as in exercise 3. Full results: [results.md](ex4/results.md).

Summary of the agent:

![Results of the ladder for the 1080p clip](ex4/ladder_results.png)

`bbb_1080_20s.mp4` (1920 × 1080, 24 fps, 20 s):

| Version | Resolution | Target | Real video bitrate | Peak 2 s GOP | Size | VMAF mean | VMAF min |
|---|---|---|---|---|---|---|---|
| 1080p | 1920 × 1080 | 5000k | 4554k | 5700k | 11.73 MB | 94.11 | 79.86 |
| 720p | 1280 × 720 | 2800k | 2538k | 3202k | 6.68 MB | 88.02 | 69.18 |
| 480p | 854 × 480 | 1400k | 1294k | 1625k | 3.57 MB | 74.86 | 52.37 |
| 360p | 640 × 360 | 800k | 753k | 918k | 2.22 MB | 59.98 | 35.82 |

`bbb_20s.mp4` (S2 clip, 640 × 360, video at 602k): only the 360p version is made, and its target is capped at the source bitrate (601k). Real bitrate 575k, 1.78 MB, VMAF 91.18 (min 78.60, against the 640 × 360 original, so without scaling).

All versions are H.264 High, 20.01 s long, 480 frames, with AAC stereo. Keyframes are at 0, 2, 4, ..., 18 s (10 keyframes) in **all** the versions of both clips.

- The real bitrate is between 4.3% (S2 clip) and 9.4% (720p) below the target. We think this is because the VBV cap (`-maxrate` 1.1 × target) stops x264 from spending more in the hard scenes in one pass. We did not test it without the cap.
- The peak of one 2-second GOP is 1.22 to 1.26 times the average (5700k for 4554k at 1080p): the 2-second buffer allows short bursts above `-maxrate`. It is far below Apple's 200%.
- Time of `POST /video/ladder` with the 1080p clip (upload + 4 versions): 13.8 s, 15.0 s and 16.9 s (median 15.0 s). The S2 clip took 1.6 s. The timeout is 300 s in the FFmpeg container and 320 s in the API.
- Tests: 91 passed (87 before + 4 new), 91.62% coverage (89.64% before).

### Limits

- **Portrait videos:** the ladder uses the height, so a vertical 1080 × 1920 video gives a "1080p" version of 608 × 1080, which is smaller than a 1080p screen needs.
- **Anamorphic videos** (non-square pixels) are scaled with the stored size and `setsar=1`, so their aspect ratio can change.
- Only the first audio track is kept (the S2 clip has three).
- The endpoint waits until the 4 versions are ready (synchronous). Exercise 6 will need a job in the background with progress.
- Old jobs are never deleted from the `media` volume. `docker compose down -v` deletes the volume.

[Agent log](PROMPTS.md#4-encoding-ladder)

## Exercise 5 - HLS streaming

`POST /video/hls` packages the versions of a ladder (exercise 4) as HLS, and `http://localhost:8000/player` plays them with [hls.js](https://github.com/video-dev/hls.js).

| Field | Values |
|---|---|
| `job_id` | the `job_id` returned by `/video/ladder` (32 lowercase hex characters) |

How it works:

- **No encoding:** FFmpeg copies the H.264 and AAC packets (`-c copy`) into MPEG-TS segments of 2 s (`-f hls -hls_time 2 -hls_playlist_type vod`). The ladder has an IDR keyframe every 2 s, so every segment starts with one. It takes about 1 s for the 4 versions.
- **Files:** next to the MP4s, in `/data/ladder/<job_id>/`: `master.m3u8`, one playlist per version (`1080p.m3u8`, ...) and its segments (`1080p_000.ts`, ...). The API serves them at `/media` with the right types: `application/vnd.apple.mpegurl` for playlists and `video/mp2t` for segments.
- **Real values in the master playlist:** we write it ourselves, because the one FFmpeg 5.1 writes has no `CODECS` and its `BANDWIDTH` is an estimate.
  - `BANDWIDTH`: the peak, computed from the real segment sizes as [RFC 8216](https://datatracker.ietf.org/doc/html/rfc8216#section-4.3.4.2) defines it.
  - `AVERAGE-BANDWIDTH`: the total size divided by the duration.
  - `RESOLUTION` and `FRAME-RATE`: from ffprobe.
  - `CODECS`: read from the first bytes of the H.264 SPS (`avc1.640028`), plus `mp4a.40.2` for AAC-LC.
- **Safe job_id:** anything that is not 32 lowercase hex characters gets a 422 (for example `../../etc`), so no other folder can be read. A valid id without a ladder gets a 404. The FFmpeg service checks it again.
- **Reuse:** `run_ffmpeg()` and `probe_path()` from exercise 4. `process_video()` can now be called without a file. The other endpoints did not change.
- **Player:** we paste the `job_id` (or open `/player?job=<job_id>`). The page shows the quality playing now in big text, the bandwidth measured by hls.js, buttons for each quality and Auto, and a list with the time of each change. The buffer is small (`maxBufferLength` 4 s, at most 8 s measured) so the changes reach the screen fast, and the video plays in a loop.

Example (Git Bash, from the repository root), after `/video/ladder`:

```bash
curl -d "job_id=1fbd3a633fa04f4dac37f34eec68cc40" http://localhost:8000/video/hls
```

Then open `http://localhost:8000/player?job=1fbd3a633fa04f4dac37f34eec68cc40`.

### The player switching quality

The GIF is **sped up 2 times and cut**: we removed the parts where nothing changes (60 s of recording, 24 s kept, 12 s of GIF).

![The player switching from 1080p to 360p and then to 480p](ex5/player_switching.gif)

How we changed the quality: in Chrome DevTools (F12), in the Network tab, we ticked **Disable cache**, so the segments are downloaded again in each loop. We added two custom throttling profiles: `1.5M` (1500 kbit/s) and `3.5M` (3500 kbit/s). The player was on **Auto**:

- No throttling: 1080p.
- `1.5M`: about 7 s later, 1080p → 360p. The segments already in the buffer were still 1080p.
- `3.5M`: the hls.js estimate went up from 1.43 to 2.63 Mbit/s, and about 18 s later 360p → 480p.

hls.js compares its estimate with the **peak** `BANDWIDTH`, and goes up only if the version needs less than 70% of it (480p: 1.83 Mbit/s, so at about 2.6 Mbit/s).

### Master playlist

`bbb_1080_20s.mp4` (job `1fbd3a633fa04f4dac37f34eec68cc40`):

| Version | BANDWIDTH (peak) | AVERAGE-BANDWIDTH | RESOLUTION | FRAME-RATE | CODECS |
|---|---|---|---|---|---|
| 1080p | 5,974,640 | 4,818,290 | 1920x1080 | 24.000 | avc1.640028,mp4a.40.2 |
| 720p | 3,450,928 | 2,761,194 | 1280x720 | 24.000 | avc1.64001f,mp4a.40.2 |
| 480p | 1,831,872 | 1,492,194 | 854x480 | 24.000 | avc1.64001e,mp4a.40.2 |
| 360p | 1,102,432 | 938,722 | 640x360 | 24.000 | avc1.64001e,mp4a.40.2 |

The values include the MPEG-TS overhead, so they are higher than the video bitrates of exercise 4.

### Checks

[check_hls.py](ex5/check_hls.py) reads everything over HTTP, as a player does, with the local ffprobe. Full results: [results.md](ex5/results.md).

- ffprobe opens `master.m3u8` and finds the 4 versions: H.264 High at levels 40, 31, 30 and 30, 24 fps and AAC. Every playlist lasts 20.000 s.
- The `BANDWIDTH` and `AVERAGE-BANDWIDTH` computed again from the segment sizes are exactly the ones in the playlist.
- **All 40 segments** last 2.000 s, have 48 frames and start 2 s after the previous one. Their first frame is a keyframe, and its first slice is an IDR (NAL type 5).
- The S2 clip (640 × 360) gives a master playlist with only 360p.
- Errors: an unknown `job_id` gives 404, and `../../etc/passwd` and `ABC` give 422. `/media/../app/main.py` gives 404.
- Browser: [player_test.mjs](ex5/player_test.mjs) drove headless Chrome with the same throttling as DevTools. It got 360p at 1.5 Mbit/s, 480p at 3.5 Mbit/s, 720p at 7 Mbit/s and 1080p without throttling. The 480p button switched in about 1 s, and the video looped 7 times without stopping. Details in [player_results.md](ex5/player_results.md).
- Tests: 105 passed (91 before + 14 new), 92.42% coverage (91.62% before).

### Limits

- Going down is slower than the buffer: the segments already downloaded play first, and a 1080p segment can take several seconds to download at 1.5 Mbit/s.
- The `/media` files have no cache headers. Without **Disable cache**, the browser can read the segments of the next loop from its cache, and the measured bandwidth is far too high.
- The player loads hls.js from a CDN (jsDelivr, with an integrity hash), so it needs internet. We only tested it in Chrome.
- MPEG-TS segments with the audio inside each version: the same audio is stored 4 times, and there is no separate audio playlist.
- `/video/hls` only works on ladders that are already made, and it overwrites the HLS files if it is called again. Old jobs are never deleted, as in exercise 4.

[Agent log](PROMPTS.md#5-hls-streaming)

## Exercise 6 - The Monster API web page

Our demo: AV1 and then the streaming ladder, in our own Chrome with `bbb_1080_20s.mp4`. The GIF is **sped up and cut**: the 118 s recording became 26 s (2-3 times faster when we click and when the video plays, 8 times faster during the two encodes, and a scroll and the last 6 s, where nothing changes, were cut).

![Demo: AV1 conversion and streaming ladder in the Monster API page](ex6/demo.gif)

In the recording the AV1 job took 32.1 s and the ladder 37.5 s. Then the HLS player starts at 720p, goes up to 1080p on Auto, and we click 360p and 1080p.

### Start it from zero

You need Docker (Docker Desktop on Windows). From the repository root:

```bash
cd P1
docker compose up --build -d
docker compose ps
```

Both containers (`api` and `ffmpeg`) must be `Up`. Then open `http://localhost:8000/` (the API only listens on this computer). The label at the top right must say "FFmpeg ready". `docker compose down` stops it; `docker compose down -v` also deletes the videos made by the page.

`http://localhost:8000/` is a web page for the whole API. It starts with `docker compose up` like the rest: it is one HTML file ([P1/app/index.html](../P1/app/index.html)) with plain CSS and JavaScript, no framework, no build step and no images (the monster is drawn with SVG shapes in the page).

What it does:

1. **Feed the monster:** click or drag a video onto the box. The page shows its name, its size and a bar against the 32 MB limit. A bigger file is refused at once, before the upload.
2. **Choose a recipe:** *Convert* (VP8, VP9, H.265 or AV1, bitrate 100-20000 kbit/s, with a slider and quick buttons) or *Streaming ladder* (the 4 H.264 versions of exercise 4 and then the HLS of exercise 5, automatically). The codecs come from `GET /video/encoders`, so a codec the FFmpeg container cannot encode is greyed out.
3. **Let it chew:** two bars. *Upload* is the real upload progress of the browser (`XMLHttpRequest.upload.onprogress`). *FFmpeg* is the real progress of the encode, read from FFmpeg's `-progress` output, with the seconds of video already encoded and the speed. For the ladder it then says "Packaging HLS".
4. **Result:** a normal `<video>` player for a converted file, or our HLS player of exercise 5 with its quality buttons for a ladder. Below: codec, container, resolution, duration, size, bitrate, processing time and a download button (one per version for the ladder, plus the `master.m3u8` link).

### Background jobs

The page cannot wait 20-40 s for one HTTP answer and still show progress, so we added two routes. `/video/convert`, `/video/ladder` and `/video/hls` did not change.

| Route | What it does |
|---|---|
| `POST /video/jobs` | `file`, `operation` (`convert` or `ladder`), and for `convert` also `codec` and `bitrate`. Answers **202** with a `job_id` as soon as the FFmpeg service has saved and checked the file. |
| `GET /video/jobs/{job_id}` | `state` (`running`, `done`, `failed`), `stage` (`encoding`, `packaging`), `percent`, `encoded_seconds`, `duration`, `speed`, `elapsed`, `error`, and at the end the `result` with the `/media` URLs. |

How it works:

- **FFmpeg service** ([P1/ffmpeg/jobs.py](../P1/ffmpeg/jobs.py)): saves the upload in a temporary folder, checks with ffprobe that it has a video stream (a text file or a PNG gets a 400 at once) and runs the job in a thread. It writes two files in `/data/jobs/<job_id>/`: `status.json` (state, start time, input duration, result or error) and `progress.txt`, written by FFmpeg itself with `-progress` about twice a second (`out_time_us=...`, `speed=...`).
- **Same commands, reused:** the job calls the helpers of the existing routes: `convert_options()` + `encode_args()` (from `/convert` and `encode_video()`), `make_ladder()` (from `/ladder`) and `hls_video()`, and `run_ffmpeg()` got an optional `progress` file. A ladder job uses the same `job_id` for its folder in `/data/ladder/`, so `/player?job=<job_id>` works with it.
- **API** ([P1/app/jobs.py](../P1/app/jobs.py)): reads the two files from the shared volume (read-only) and computes `percent = out_time / duration` (at most 99.9% until the job says it is done).
- **Never stuck at 50%:** every error in the thread ends as `failed` with a message. If FFmpeg or its container dies, nobody writes the files any more: the API reports the job as failed when `progress.txt` and `status.json` have not changed for 60 s, or when the job is older than 660 s (300 s encode + 360 s HLS).
- **Same limits:** `/video/jobs` is in `VIDEO_ROUTES` (32 MB, 2 at a time). A job keeps its slot after its request has ended: `UploadLimits` got an optional `also_active` function that counts the jobs that are still running, so 2 running jobs also make `/video/convert`, `/video/info`, ... answer 503.
- **Errors in the page:** 413 → "File too big", 400 → "That doesn't look like a video", 503 → "The monster is busy", 502 → "FFmpeg is not available" (also a red banner when the page loads), a failed job → "FFmpeg failed" with the reason, and the FFmpeg bar turns red where it stopped.
- **Codec the browser cannot play:** the page checks `canPlayType()` with the codec of the file, the `error` event of the video, and a video width of 0 (Chrome plays only the audio of an MP4 when it has no decoder for the video). In those cases it hides the player, says so and keeps the download button.

### Browser test

[gui_test.mjs](ex6/gui_test.mjs) drives headless Chrome 158 through the page like a user: it drops or picks the file, clicks the codec and Start, reads the two bars every 250 ms and saves screenshots. The upload was limited to 50 Mbit/s with the DevTools protocol, so the upload bar can be seen (on localhost it takes 0.2 s). Every output was then checked with ffprobe in the FFmpeg container. Full results: [results.md](ex6/results.md) and [gui_test.json](ex6/gui_test.json).

![The page while FFmpeg encodes VP8](ex6/vp8_progress.png)

| Test | Result |
|---|---|
| VP8 (file dropped on the page) | 17.8 s, WebM, vp8 + opus, 1920 × 1080, 20.02 s, 5.2 MB, 2169 kbit/s, plays |
| VP9 | 20.0 s, WebM, vp9 + opus, 1920 × 1080, 20.02 s, 5.2 MB, 2173 kbit/s, plays |
| H.265 | 19.2 s, MP4 (`hvc1`), hevc + aac, 1920 × 1080, 20.01 s, 4.7 MB, 1987 kbit/s, plays in Chrome 158 |
| H.265, Chrome without HEVC decoder | "This browser can't play H.265 (HEVC) video", download button kept |
| AV1 | 20.0 s, MP4, av1 + aac, 1920 × 1080, 20.01 s, 5.0 MB, 2089 kbit/s, plays |
| Ladder | 21.5 s (4 versions + HLS), player plays 1080p on Auto, the 360p button gives 360p |
| Text file / PNG | "That doesn't look like a video" (400) |
| 40 MB file | refused in the page; sent anyway with `fetch`, the API answers 413 |
| 2 jobs running | "The monster is busy" (503), also for `/video/info` |
| FFmpeg container stopped | "FFmpeg offline" banner and "FFmpeg is not available" (502) |
| FFmpeg restarted at 30% of an AV1 job | "FFmpeg failed" 61 s later, red bar stopped at 41.7% |

The FFmpeg bar showed 30 to 39 different percentages during each 20 s encode, from 2.5% to 99.9%. The synchronous `/video/convert` with VP9 gives a file of exactly the same size as the job (5,437,004 bytes), so both run the same command.

| A converted video (H.265) | H.265 without decoder | FFmpeg stopped during a job |
|---|---|---|
| ![H.265 result with its facts and download button](ex6/h265_result.png) | ![Message when the browser cannot play H.265](ex6/h265_no_hevc_result.png) | ![Failed job with the red bar at 41.7%](ex6/restart_error.png) |

The other errors: [not a video](ex6/not_video_error.png), [too big](ex6/too_big_error.png), [server busy](ex6/busy_error.png) and [FFmpeg not available](ex6/ffmpeg_down_error.png).

What we fixed after looking at the screenshots: the Start button touching the bars, labels ("opus" → "Opus", "WEBM" → "WebM"), a big empty space around the HLS player in the iframe, a status line that still said "checking the file" after an error, a bar that kept moving after a failure, and "0.0 MB" for tiny files. Details in [results.md](ex6/results.md).

Tests: 142 passed (105 before + 37 new in [test_jobs.py](../P1/tests/test_jobs.py)), 94.70% coverage (92.42% before).

### Limits

- Old jobs are never deleted from `/data/jobs` and `/data/ladder`, as in exercises 4 and 5.
- If the FFmpeg container restarts during a job, the page waits up to 60 s before saying that the job failed, and the temporary copy of the upload stays in the container's `/tmp` until the container is recreated.
- The job list for the 2 slots is kept in the memory of the API: if the API restarts while jobs run, they no longer count against the limit.
- The page asks for the state every 0.5 s, and the API reads the last 4 KB of `progress.txt` each time.
- There are no users: anyone who can open the page and knows a `job_id` can see its videos. This is fine only because the API listens on `127.0.0.1`.
- The HLS player still loads hls.js from jsDelivr, so the ladder result needs internet. We only tested in Chrome.

## Exercise 7 - AI pipeline

We created [GitHub issue #1](https://github.com/ritacots/SCAV_SashaRita/issues/1) for a video thumbnail endpoint. Codex implemented it on a separate branch, `p2-ex7-thumbnail`.

`POST /video/thumbnail` accepts a video and a timestamp in seconds. It returns a JPEG of the frame at that time. The public route reuses `process_video()` and the existing upload limits. The FFmpeg service reuses `probe_path()` to check the duration and `run_ffmpeg()` to extract the frame.

### Testing

From `P1/`, with Docker Compose running:

```bash
curl -fsS -F 'file=@../S2/videos/bbb_20s.mp4' -F timestamp=5 http://localhost:8000/video/thumbnail -o ../P2/ex7/thumbnail.jpg
```

We used the 640 × 360, 24 fps BBB clip from S2 because the 1080p P2 clip was unavailable on Sasha's Mac.

![Thumbnail at 5 seconds](ex7/thumbnail.jpg)

| Test | Result |
|---|---|
| 5 seconds | HTTP 200, 640 × 360 JPEG, 61,186 bytes, 0.33 s |
| 0 seconds | HTTP 200, JPEG |
| 19.99 seconds | HTTP 200, JPEG |
| 20 or 21 seconds | HTTP 400 |
| Negative timestamp | HTTP 422 |
| Non-video file | HTTP 400 |
| Full pytest suite | 151 passed, 94.75% coverage |

We checked the 5-second thumbnail against frame 120, extracted independently from the 24 fps source. The RGB PSNR was 40.52 dB, compared with 11.28 dB against frame 0. In the first implementation, the fallback returned the last available frame near the end of the video. At 19.99 seconds its PSNR against frame 479 was 40.55 dB.

### AI pipeline and review

1. We wrote [issue #1](https://github.com/ritacots/SCAV_SashaRita/issues/1) with the feature and the expected errors and tests.
2. Codex implemented the endpoint on `p2-ex7-thumbnail`, reused the two-container architecture and added nine tests. It committed the feature ([`f419baf`](https://github.com/ritacots/SCAV_SashaRita/commit/f419baf)) and opened [Pull Request #2](https://github.com/ritacots/SCAV_SashaRita/pull/2), linked to the issue.
3. We tried Copilot and Claude Code, but could not get a review with our accounts. Rita installed CodeRabbit. Since the repository has fewer than 10 stars, Sasha started the automated review manually using **Trigger review** in GitHub.
4. CodeRabbit completed its [review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6467266616) on 22 December 2026. It rated the merge risk as moderate and the security architecture risk as low, with partial coverage.

![CodeRabbit processing the pull request](ex7/coderabbit_processing.png)

| Problem found by CodeRabbit | Verification with the running API |
|---|---|
| Embedded cover art can be selected as video. | Audio-only M4A with a yellow cover returned HTTP 200 and the cover at 0 s. An MP3 with a cover returned 400. |
| A timestamp between frame starts can return the next frame. | A 25 fps clip with a red first frame and blue later frames returned blue at 0.01 s. The expected frame was red. |
| The one-second fallback can miss valid frames at very low FPS. | A 4-second clip at 0.5 fps returned HTTP 400 at 3.5 s. |

The reviewer did not run FFmpeg in its sandbox. Codex reproduced all three issues against our running containers using synthetic files. We saved the [original review comments](ex7/coderabbit_review.json) and the [verification results](ex7/review_checks.md).

### Our first decision

We decided to keep the Pull Request open until the three problems are fixed. The normal video tests passed, but the additional tests show that the endpoint can still return a wrong thumbnail or reject a valid video. We want to fix these cases and run the tests again before merging.

The Pull Request remained open.

### Changes after the review

Codex reused the background job video validation to reject attached cover art and still images. The first fix mapped the selected video stream by index and kept the last frame at or before the timestamp, using the stream time base.

We ran [the regression script](ex7/review_test.py), which passed all nine requests. The audio-only M4A returned 400, the 25 fps clip returned the correct red frame at 0.01 s and the 0.5 fps clip returned 200 at 3.5 s. On Big Buck Bunny, the 5.01 s request matched frame 120 (40.52 dB) and the 19.99 s request matched frame 479 (40.55 dB). All 151 pytest tests passed with 94.75% coverage. Full results are in [review_checks.md](ex7/review_checks.md).

We requested a [second CodeRabbit review](https://github.com/ritacots/SCAV_SashaRita/pull/2#issuecomment-7965430720). CodeRabbit reported that the free review limit had been reached, with the next review available in 41 minutes. We retried after the limit reset.


### Second review

CodeRabbit completed the [second review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6468166919) on 22 December 2026. The GitHub check passed and merge risk went from moderate to low. Security architecture risk remained low (partial coverage). It found extra edge cases related to track start/end times and very precise timestamps. It also suggested verifying the JPEG format in the regression script.

We tested the suggestions and accepted them. The final implementation uses `probe_path()` to obtain the actual video frame timestamps and durations and selects the corresponding frame number in FFmpeg. We added the JPEG format check and tested a video track starting at 2 s, a video with a 1/1000000000 time base, and an MKV where the audio lasts longer than the video. All 18 live regression checks passed. The full suite still passed 151 tests with 94.75% coverage. The live BBB test at 5.01 s took 0.54 s. The second probe reads frame timestamps, so very long or difficult videos may time out. We do not return a thumbnail beyond a final frame if its duration cannot be established.

Evidence: [second review](ex7/coderabbit_second_review.json), [all verification results](ex7/review_checks.md). The latest corrections were verified locally after the second review.

### Final decision

We decided to merge the Pull Request. The independent review reduced the merge risk to low, and we accepted and tested the additional findings. The 18 live regression checks and all 151 pytest tests passed, with 94.75% coverage. The final timeline changes were tested locally after the second review. Sasha confirmed the merge decision.

## Exercise 8 - Refactor with AI

Before changing the code, we measured the current API at commit [`aed5767`](https://github.com/ritacots/SCAV_SashaRita/commit/aed57678b6af0ae8c6e91f17628b3a6a62c430e4). We used cloc 2.06, pytest with pytest-cov, and radon 6.0.1. We then asked Codex to refactor the repeated or complex parts and measured the same files again.

### Main improvements

- Reused one upload helper for streaming video and image uploads to disk.
- Reused `probe_path()` for GOP analysis and `run_ffmpeg()` for packaging and image processing.
- Shared the HTTP request and error handling between the video and image clients and the encoder-list route.
- Shared the download response code, preserving the media types and filenames.
- Separated job status, deadline and progress logic, and simplified the thumbnail and ladder routes.

The GUI files and video encoding settings stayed the same. We kept the existing tests.

### Before and after

| Metric | Before | After | Difference |
|---|---:|---:|---:|
| Python code lines | 1569 | 1531 | -38 |
| Total production code lines | 2685 | 2647 | -38 |
| Test code lines | 1089 | 1089 | 0 |
| Passing tests | 151 | 151 | 0 |
| Failing tests | 0 | 0 | 0 |
| Test coverage | 94.75% | 96.30% | +1.55 pp |
| Radon blocks | 107 | 115 | +8 |
| Average complexity | 3.03 (A) | 2.72 (A) | -0.31 |
| Total complexity | 324 | 313 | -11 |
| Maximum complexity | 16 (C) | 11 (C) | -5 |
| Grade-C blocks | 4 | 1 | -3 |

Coverage is for `app/` and `services/`, as configured by our pytest suite. Radon measures the Python code of both containers. We added some small helpers, which increased the number of blocks and blank lines (440 to 453). The total code lines and total complexity still decreased. The thumbnail's timestamp calculation is now in `frame_index_at()`, which has complexity 11.

### Git diff statistics

Output of `git diff --stat aed57678b6af0ae8c6e91f17628b3a6a62c430e4 -- P1`:

```text
 P1/app/jobs.py        |  49 ++++++-----
 P1/app/video.py       |  54 ++++--------
 P1/ffmpeg/jobs.py     |   7 +-
 P1/ffmpeg/server.py   |  22 +++--
 P1/ffmpeg/video.py    | 232 +++++++++++++++++++++++++-------------------------
 P1/services/ffmpeg.py |  47 ++++++----
 P1/services/video.py  |  48 +++--------
 7 files changed, 217 insertions(+), 242 deletions(-)
```

[Baseline measurements](ex8/before.md) · [Refactoring and live checks](ex8/after.md) · [Final results and checks](ex8/results.md) · [Agent log](PROMPTS.md#8-refactor-with-ai)

### Final verification

We reran the 151 tests (0 failures), the 24 live API scenarios and the 18 thumbnail regressions. All passed. We also used the 1080p BBB clip to check video info (1920 × 1080, 24 fps), tracks (2), GOP (480 frames), resize (320 × 180) and a full-resolution thumbnail at 5.01 s. Invalid thumbnail timestamps returned 400, invalid resolution and codec parameters returned 422. Some encoded sizes differed between runs; the actual FFmpeg argument lists for the ladder matched, and the encoding settings and GUI source were unchanged.

## Exercise 9 - Evaluate your agent

We evaluated Claude Code, Codex and CodeRabbit using real examples from exercises 1 to 8. We looked at what worked, the bugs and incorrect claims, the tasks that needed several attempts, and our own intervention. We used the prompts, Git commits, screenshots and measurements as evidence. We included the known iteration counts and stated when information was missing.

[AI_EVALUATION.md](AI_EVALUATION.md) · [Agent log](PROMPTS.md#9-evaluate-your-agent)

## Exercise 10 - The final video

We made a trailer of our Monster API called **Codec Wars** using our own screen recording. We gave Codex the task of editing the recording into an action movie trailer with a dark style, cinematic titles, music and English narration. The prompt describes the AV1 conversion, real encoding progress, the streaming ladder and quality changes, and introduces FastAPI, FFmpeg and the AI tools used in our project.

Codex generated the final video, `ex10_trailer.mp4`, which is saved in our Google Drive submission folder.

[Video generation prompt](PROMPTS.md#10-the-final-video)

[Reflection on the use of AI in a real job](ex10/REFLECTION.md)
