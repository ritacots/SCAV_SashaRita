---
description: Test a route with pytest, a live request and ffprobe
argument-hint: <route> <clip in P2/videos>
---

Verify $ARGUMENTS. Run the commands from `P1/`.

1. `docker compose run --build --rm api pytest` and note the number of tests and the coverage.
2. `docker compose up --build -d`, then send the clip to the route with curl. Save the output in `P2/videos/` and note the HTTP status and the time it took.
3. Check the output with `ffprobe -v error -show_entries stream=codec_name,codec_type,width,height,pix_fmt,avg_frame_rate,bit_rate:format=duration,size -of json`.
4. Try one invalid input (wrong parameter or a file that is not a video) and note the status.
5. Report a table with the commands and what you observed. Report failures exactly as they happened.
