---
description: Add a new video endpoint with its tests, following the project rules
argument-hint: <what the endpoint should do>
---

Add this endpoint to the monster API: $ARGUMENTS

1. Read `P1/app/video.py`, `P1/services/video.py`, `P1/ffmpeg/video.py` and `P1/tests/test_video.py`. Say in two lines which existing helpers you will reuse.
2. If you need an FFmpeg option, check it first inside the container with `ffmpeg -h encoder=<name>` or `ffmpeg -h filter=<name>`.
3. Public route in `P1/app/video.py`: validate the parameters with `Form(...)` limits or `Literal`, forward with `process_video`, and add the path to `VIDEO_ROUTES`.
4. FFmpeg route in `P1/ffmpeg/video.py`: reuse `encode_video()` or `probe_path()`. If they are missing something, add an optional parameter so the existing routes do not change.
5. Measure one real run and set the timeout with a margin. Use the media type of the output container.
6. Tests in `P1/tests/test_video.py`:
   - a TestClient test that replaces `video.process_video` with a fake and checks the operation, the options and the response;
   - a 422 test for each invalid parameter (wrong value, missing file).
7. Run `/verify` on the new route with a clip from `P2/videos/`. Do not commit.
