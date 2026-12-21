# S2 – Prompts and agent log
**Alexandra Anashkina & Rita Cots**

**AI tool:** Codex.

## 0. Setup and context

### Prompt 0.1 (Sasha)
> We have to do S2 now. Read the pdf and our repository to understand what we have until now. We want to continue with the same structure and not change the things that already work. Help us do the exercices one by one, keep the code simple and tell us how to test each exercice and what screenshots we need for the readme

(Attached: the S2 MPEG-4 Lab slides.)

**AI output:** It read the slides and reviewed the S1 and P1 repository. It proposed keeping the existing P1 API and FFmpeg containers, using a separate S2 folder for documentation and screenshots, and excluding video files from Git. It also prepared an initial context file and a planning comparison.

**Fixed by hand:** We wrote the three prompts for Exercise 1 ourselves.

**Verification:** The agent checked the repository structure and confirmed that input and output video files were ignored by Git.

## 1. Give the AI some context

### Prompt 1.1 (Sasha)
> Look at our repository and help us create the AI_CONTEXT.md file. Include how our project is organized, how we use ffmpeg, docker and how we do the tests. Keep it simple and not too long.

**AI output:** It prepared [AI_CONTEXT.md](../AI_CONTEXT.md) describing the existing P1 API and FFmpeg containers, HTTP communication, upload limits, Docker files, conventions and pytest commands.

**Fixed by hand:** Pending student review.

**Verification:** Checked the file against the existing P1 source and Compose configuration.

### Prompt 1.2 (Sasha) — Without context
> Create an endpoint to change the resolution of a video using ffmpeg.

**AI output:** It generated a first implementation with a public route in `app/main.py` and an FFmpeg route in `ffmpeg/server.py`. The implementation was tested in a temporary copy of P1 without the context file. [First implementation](ex1/without_context.patch)

**Fixed by hand:** None reported.

**Verification:** With the 20-second BBB sample, the route returned HTTP 200 and an MP4. ffprobe reported 320 × 180 pixels, H.264 video, AAC audio and 20 seconds duration. The test used TestClient and an in-process HTTP transport to the FFmpeg service.

### Prompt 1.3 (Sasha) — With context
> Create an endpoint to change the resolution of a video using ffmpeg.

**AI output:** It created a public video router, a reusable MP4 HTTP client and an internal FFmpeg video router. It added separate video upload and concurrency limits, kept the image limits, and updated the worker Dockerfile and tests.

**Fixed by hand:** Pending student review.

**Verification:** The same sample passed the same in-process check. Docker Compose was rebuilt and the full suite passed 59 tests with 87.75% coverage. A live local curl request returned HTTP 200 and ffprobe confirmed 320 × 180 H.264 video with AAC audio and a duration of 20.015 seconds. See the [before/after comparison](ex1/BEFORE_AFTER.md).

The three prompts were supplied together by Sasha on December 21 and processed in sequence. Codex had already prepared a context draft in the same conversation, so the two implementations were not independent fresh-session runs.

## 2. Resolution

The video endpoint is the implementation from Prompt 1.3. See [Exercise 2 in the README](README.md#exercise-2---resolution).

**Verification:** We tested the endpoint in Swagger and returned HTTP 200. FFprobe confirmed H.264 at 320 × 180 pixels. Screenshots: [Swagger response](ex2/resize.png) and [FFprobe output](ex2/ffprobe.png).

## 3. Chroma subsampling

### Prompt 3.1 (Sasha)
> Create an endpoint to change the chroma subsampling of a video to 4:4:4, 4:2:2 or 4:2:0. Reuse the code from P1 if possible

**AI output:** It added `POST /video/chroma` and reused the video HTTP client, the P1 chroma-format mapping, and the FFmpeg encoding code from Exercise 2. It added tests for all three modes and an invalid mode.

**Fixed by hand:** None reported.

**Verification:** All three requests returned HTTP 200 with the BBB sample. FFprobe confirmed yuv444p (1,736,960 bytes), yuv422p (1,803,676 bytes) and yuv420p (1,711,462 bytes), each at 640 × 360. The Docker suite passed all 63 tests with 87.99% coverage.

Screenshots: [Swagger response](ex3/chroma.png) · [FFprobe size and format comparison](ex3/comparison.png)

## 4. Video info

### Prompt 4.1 (Sasha)
> Now create an endpoint that gives us information about a video using ffprobe. We want to return the codec, resolution, bitrate, fps, pixel format and duration in json format

**AI output:** It added `POST /video/info` using the existing video HTTP client and ffprobe inside the FFmpeg container. It parses the JSON metadata, converts the average frame-rate fraction to fps, and returns six fields. It added a TestClient test for the JSON response.

**Fixed by hand:** None reported.

**Verification:** The endpoint returned HTTP 200 with H.264, 640 × 360, 620,694 bits/s, 24 fps, yuv420p and a duration of 20 seconds. The results matched local ffprobe output. All 64 tests passed with 88.18% coverage.

Screenshot: [Swagger JSON response](ex4/video_info.png).

## 5. The BBB container

### Prompt 5.1 (Sasha)
> For ex 5 we need to cut Big Buck Bunny to 20 seconds and create 3 different audio tracks, AAC mono, MP3 stereo with lower bitrate and AC3. Then put the video and the 3 audios together in one mp4 file. Do it in a new endpoint using ffmpeg

**AI output:** It added `POST /video/package` to the existing video router. It mapped the original audio three times and encoded AAC mono at 128 kbit/s, MP3 stereo at 64 kbit/s, and AC3 stereo at 192 kbit/s. It added a separate upload limit for the original BBB film, reused the ffprobe helper, and added two TestClient tests.

**Fixed by hand:** None reported.

**Verification:** A request with the original BBB film and start time 30 returned HTTP 200. FFprobe confirmed four tracks: H.264 video (20 seconds), AAC mono, MP3 stereo and AC3 stereo. The container duration was 20.022 seconds. All 66 tests passed with 88.40% coverage. The output MP4 is stored locally as `S2/videos/bbb_20s.mp4`.

Screenshots: [Swagger response](ex5/package.png) · [FFprobe four-track output](ex5/ffprobe.png).

## 6. Track counter

### Prompt 6.1 (Sasha)
> Create an endpoint that reads an mp4 and returns how many tracks it has, the type of each track and its codec. Try to reuse the ffprobe code from exercice 4 if possible. Test it with the mp4 we created in exercice 5 and check if it detects the 4 tracks correctly

**AI output:** It added `POST /video/tracks`, reused the ffprobe helper and the existing video HTTP client, and added a TestClient test for the JSON response.

**Fixed by hand:** None reported.

**Verification:** A Docker Compose request with `bbb_20s.mp4` returned HTTP 200 and detected four tracks: one H.264 video stream and three audio streams (AAC, MP3 and AC3). All 67 tests passed with 88.54% coverage.

Screenshot: [Swagger track count](ex6/tracks.png).

## 7. Macroblocks & motion vectors

**AI tool:** Claude Code (Rita).

### Prompt 7.1 (Rita)
> For exercice 7 we need to create an endpoint that returns a video where we can see the macroblocks and motion vectors. How can we do this using ffmpeg?

**AI output (first command, exactly as given):**

```bash
ffmpeg -flags2 +export_mvs -debug vis_mb_type -i bbb_20s.mp4 \
  -vf codecview=mv=pf+bf+bb -c:v libx264 -an bbb_mb_mv.mp4
```

**What was wrong:** The agent tested its own command in the FFmpeg container before writing the endpoint. It failed: `Undefined constant or missing '(' in 'vis_mb_type'` / `Unable to parse option value "vis_mb_type"`, exit code 1, and a 0-byte output. `vis_mb_type` was removed from FFmpeg. Without it, `codecview=mv=...` only draws motion vectors, so the macroblocks would still be missing.

**Fix:** The agent listed the filter options with `ffmpeg -h filter=codecview` and found `block=1`, which draws the block structure from the decoder's `venc_params` side data. The final command is `-export_side_data +mvs+venc_params -i input -vf codecview=mv=pf+bf+bb:block=1`. The agent added `POST /video/motion` to the API and FFmpeg service. It reused `encode_video` from Exercise 2 with a new optional `input_args` parameter, which leaves the existing routes unchanged, and added a TestClient test.

**Verification:** The endpoint returned HTTP 200 with `bbb_20s.mp4` from Exercise 5. FFprobe showed H.264, 640 × 360 and 20.02 seconds. We extracted frames 250 (I-frame: grid only, no vectors) and 400 (P-frame: grid plus arrows on the moving bunny) and checked the frame types with ffprobe. All 68 tests passed with 88.69% coverage.

Images: [frame 400](ex7/motion_frame.png) · [I-frame vs P-frame](ex7/iframe_vs_pframe.png).

### Prompt 7.2 (Rita)
> Explain what each part of the ffmpeg command does and how can we check that it really shows the macroblocks and motion vectors.

**AI output:** It explained that `-export_side_data` is a decoder option placed before `-i`: `mvs` keeps the motion vectors and `venc_params` keeps the per-macroblock parameters. `codecview` only draws this data: `mv=pf+bf+bb` draws the P forward, B forward and B backward vectors, and `block=1` draws the block outlines. The final `libx264` encoding only makes the result playable. The drawn data describes how the input video was encoded.

To check this, the agent ran an experiment in the FFmpeg container. It removed one part of the command at a time and counted the changed pixels on grayscale frame 400 (P-frame): full command 42,768; without `venc_params` 1,365 (arrows only); without `mvs` 41,415 (grid only); `block=1` only 41,415. It found grid lines every 16 pixels (23 rows, 40 columns with both block edges drawn), which matches the H.264 macroblock size. On I-frame 250, drawing only the motion vectors changed 0 pixels.

**Fixed by hand:** None.

**Verification:** We reviewed the numbers. They explain why the first command could not show macroblocks: it only exported motion vectors.

## 8. YUV histogram

**AI tool:** Claude Code (Rita).

### Prompt 8.1 (Rita)
> For exercise 8. Create an endpoint that takes a video and returns another video showing the YUV histogram. Use the histogram filter from ffmpeg and keep it simple.

**AI output:** The agent first listed the filter options with `ffmpeg -h filter=histogram` and rendered one test frame in the FFmpeg container (256 × 636, Y/U/V stacked). It then added `POST /video/histogram`, reusing `encode_video` with the filter `format=yuv420p,histogram`. It explained that `format=yuv420p` is needed because the filter draws the components of its input pixel format. It added a TestClient test.

**Fixed by hand:** None.

**Verification:** The endpoint returned HTTP 200 with `bbb_20s.mp4` (H.264, 256 × 636, 20.02 seconds). As a known-answer test, the agent generated a solid red video. `signalstats` measured Y = 81, U = 90, V = 240, and the histogram returned by the endpoint had exactly one spike per graph at x = 81, 90 and 240. All 69 tests passed with 88.82% coverage.

Images: [original frame 400](ex8/original_frame.png) · [histogram of frame 400](ex8/histogram_frame.png) · [red test histogram](ex8/red_histogram.png).

## 9. GOP explorer

**AI tool:** Claude Code (Rita). The explanation paragraph in the README was written by us without AI.

### Prompt 9.1 (Rita)
> We need an endpoint that shows the sequence of I, P and B frames of a video and the size of each frame. Use ffprobe and return the information in json.

**AI output:** The agent first checked the ffprobe JSON in the FFmpeg container (`pict_type` and `pkt_size` per frame, in display order, with `pkt_size` returned as a string). It then added `POST /video/gop` with its own ffprobe call (`-show_entries frame=pict_type,pkt_size`, 60-second timeout). The response contains the frame count, total size, the sequence string, the count and average size per frame type, and the list of frames. It added a TestClient test.

**Fixed by hand:** None.

**Verification:** With `bbb_20s.mp4` the endpoint returned HTTP 200: 480 frames (3 I, 122 P, 355 B) and a total of 1,504,771 bytes. Two independent ffprobe commands agreed: `-count_frames` gave 480 frames, and the sum of the video packet sizes was 1,504,771 bytes. All 70 tests passed with 88.96% coverage.

### Prompt 9.2 (Rita)
> leave the endpoint as it is with the four settings that you suggest, explain what i should look/put in order to make the correct paragraph

**AI output:** The agent encoded the same 20 seconds of BBB four times with `-g 250 -bf 3`, `-g 24 -bf 3`, `-g 24 -bf 0` and `-g 12 -bf 2` (same preset and CRF), sent each file to `/video/gop`, and saved the four JSON responses in `S2/ex9/`. It added the comparison table and the I-frame positions to the README. It found an extra I-frame at frame 425 in every encoding and identified it as a scene change. As agreed, it did not write the explanation. It only gave us a list of things to look at in the data.

**Fixed by hand:** None.

**Verification:** Every encoding has 480 frames. The I-frame counts agree with the `-g` values (20 regular I-frames plus 1 at the scene change for `-g 24`, and 40 + 1 for `-g 12`), and `-bf 0` gives 0 B-frames.
