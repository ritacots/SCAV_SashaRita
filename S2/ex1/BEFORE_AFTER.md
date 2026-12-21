# Exercise 1 - Agent context comparison

## Task

> Create an endpoint to change the resolution of a video using ffmpeg.

We used the same task for both attempts in Codex.

## Without context (Prompt 1.2)

The agent added one route to the public API and another to the FFmpeg service in a temporary copy of P1. The API forwards the uploaded MP4 via HTTP. FFmpeg uses the scale filter and returns an H.264 MP4 with AAC audio. [First implementation](without_context.patch)

## With context (Prompt 1.3)

The agent kept the same public endpoint and split the new video code into three modules:

- `P1/app/video.py` contains the public router.
- `P1/services/video.py` forwards the video to the FFmpeg service.
- `P1/ffmpeg/video.py` performs the resize.

It also added video-specific upload and concurrency limits, made a small change to the existing middleware to allow separate route sets, included the new worker module in the Docker image, and added two TestClient tests.

## Results

Both implementations were tested locally with the same 640 × 360, 20-second BBB sample, using width 320 and height 180. TestClient connected to the internal FastAPI app using an in-process HTTP transport, and the worker ran the installed FFmpeg executable.

| Aspect | Without context | With context |
|---|---|---|
| HTTP response | 200 | 200 |
| Output resolution | 320 × 180 | 320 × 180 |
| Video and audio | H.264 and AAC | H.264 and AAC |
| Duration | 20 seconds | 20 seconds |
| Structure | Code in the two existing route files | Separate video router and client modules |
| Video upload limits | No separate limit | 32 MiB multipart request, two simultaneous requests |
| Tests | Manual in-process check | Same check and two added TestClient tests |

The context-guided version also passed all 59 tests in Docker Compose with 87.75% coverage. A request over the published API port returned HTTP 200 with a 320 × 180 H.264 MP4, AAC audio and 20.015 seconds duration.

The context-guided version is the one kept in P1 because it fits the architecture and provides reusable code for the remaining S2 exercises.

The prompts were supplied together and processed in order. The first implementation used a temporary copy without AI_CONTEXT.md, but Codex had seen the draft earlier in the conversation. These are two actual implementations from one agent session, not a blinded comparison.
