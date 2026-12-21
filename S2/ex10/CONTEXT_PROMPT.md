# Exercise 10 - Context prompt

We gave this context prompt to both agents (Codex and Claude Code) in a new session, on its own branch created from the same commit. We then gave them the task prompt.

## Context prompt

```text
You are working on our SCAV university repository. Before writing any code, read AI_CONTEXT.md in the repository root. It describes the architecture, conventions, how we call FFmpeg and how we test. Then look at P1/app/video.py, P1/ffmpeg/video.py, P1/services/video.py and P1/tests/test_video.py to see how the existing S2 video endpoints are built.

Current state: exercises 1-9 of S2 are done. The public video routes are /video/resize, /chroma, /info, /tracks, /motion, /histogram, /gop and /package. The test suite has 70 passing tests with about 89% coverage. They must still pass after your change.

This task is a comparison exercise between two AI agents. A /video/info endpoint already exists. Do not modify it and do not import or copy its code. Build a new, independent endpoint at POST /video/battle-info, following the same structure: a public route in the API, the ffprobe call in the FFmpeg service, and a TestClient test.

Rules:
- Only add code for this endpoint. Do not change or refactor existing routes, limits or tests.
- Do not edit S2/README.md, S2/PROMPTS.md or AI_CONTEXT.md. We document the result ourselves.
- Do not commit or push. We review and commit ourselves.
- Test it: run the suite with "docker compose run --build --rm api pytest" from P1/, then start the containers and call the endpoint with S2/videos/bbb_20s.mp4.
- At the end, list the files you changed, the test result, and the JSON response for bbb_20s.mp4.

Reply "Ready" when you have read the context. I will then send the task.
```

## Task prompt

```text
Create a FastAPI endpoint that receives a video and returns its codec, resolution, bitrate, fps, pixel format and duration using ffprobe. Follow the structure of our repository and add tests. Keep the code simple.
```
