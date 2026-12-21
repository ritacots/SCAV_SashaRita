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
