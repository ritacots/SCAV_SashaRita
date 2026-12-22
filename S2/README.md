# S2 – MPEG-4 Lab
**Alexandra Anashkina & Rita Cots**

S2 continues P1 by adding video endpoints to the existing API and FFmpeg containers. We keep the S2 documentation and screenshots in this folder.

## Video used for the lab

We downloaded [Big Buck Bunny](https://download.blender.org/peach/bigbuckbunny_movies/) from the official Blender download site. The original film is stored locally in `S2/videos/BigBuckBunny_640x360.m4v`.

For testing the video endpoints, we prepared a 20-second sample starting at 30 seconds. We padded the original 640 × 359 frame to 640 × 360 and encoded it with H.264 and stereo AAC. The sample is stored locally as `S2/videos/bbb_sample.mp4`.

Video files are not uploaded to GitHub. The input and output videos of all exercises are available in our **[Google Drive folder](https://drive.google.com/drive/folders/1jHXjEZbgxcJIpk74NaQVKiaeW0DhbKGQ?usp=sharing)**, organised by exercise.

## Exercise 1 - Give the AI some context

We created [AI_CONTEXT.md](../AI_CONTEXT.md) with the architecture of our P1 project, conventions for new endpoints, the way we call FFmpeg and the commands we use for testing.

We asked Codex to create the same video resolution endpoint without and with the context file. Both versions returned a 320 × 180 MP4. We kept the context-guided version, which separates the video modules and adds video-specific limits and tests.

[Before and after comparison](ex1/BEFORE_AFTER.md) · [Agent log](PROMPTS.md)

## Exercise 2 - Resolution

We added `POST /video/resize` to the existing FastAPI service. It accepts a video and the target width and height in pixels. Both dimensions must be even. The API forwards the video to the FFmpeg container, which uses the scale filter and returns an H.264 MP4 with AAC audio.

### Testing and verification

From `P1/`, start the containers:

```bash
docker compose up --build -d
```

Open `http://localhost:8000/docs` and execute `POST /video/resize` with `S2/videos/bbb_sample.mp4`, width 320 and height 180. Download the MP4 response.

Or run from `P1/`:

```bash
curl -f -F 'file=@../S2/videos/bbb_sample.mp4' -F width=320 -F height=180 \
  http://localhost:8000/video/resize -o ../S2/videos/resized.mp4

ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height \
  -of json ../S2/videos/resized.mp4
```

The Docker Compose request returned HTTP 200. FFprobe confirmed H.264 at 320 × 180 pixels, AAC audio and a duration of 20.015 seconds. All 59 tests passed with 87.75% coverage.

[Swagger response](ex2/resize.png) · [FFprobe output](ex2/ffprobe.png)

[Prompt 1.3](PROMPTS.md#prompt-13-sasha--with-context)

## Exercise 3 - Chroma subsampling

We added `POST /video/chroma` to change the chroma sampling of an MP4. We reused the three chroma formats from P1 and the video HTTP client and encoding function from Exercise 2. FFmpeg encodes each output with H.264, using the same preset and CRF (23).

### Testing and verification

With Docker Compose running, we tested the three modes using `bbb_sample.mp4` (640 × 360). Each request returned HTTP 200. We used ffprobe to check the pixel format, dimensions and file size.

| Chroma | Pixel format | File size (bytes) |
|---|---|---:|
| 4:4:4 | yuv444p | 1,736,960 |
| 4:2:2 | yuv422p | 1,803,676 |
| 4:2:0 | yuv420p | 1,711,462 |

All three outputs kept the 640 × 360 resolution. For this clip, 4:2:0 produced the smallest file. 4:2:2 was slightly larger than 4:4:4 because compressed size also depends on the encoder and the image content. The original sample already uses 4:2:0, so converting it to 4:4:4 cannot recover the original discarded chroma detail.

To reproduce the comparison from `P1/`:

```bash
for mode in 4:4:4 4:2:2 4:2:0; do
  suffix=$(printf '%s' "$mode" | tr -d :)
  curl -fsS -w "HTTP %{http_code}\n" \
    -F 'file=@../S2/videos/bbb_sample.mp4' -F "mode=$mode" \
    http://localhost:8000/video/chroma -o "../S2/videos/chroma_$suffix.mp4"
  ffprobe -v error -select_streams v:0 \
    -show_entries stream=codec_name,pix_fmt,width,height:format=size \
    -of json "../S2/videos/chroma_$suffix.mp4"
done
```

All 63 tests passed in Docker Compose with 87.99% coverage.

[Swagger response](ex3/chroma.png) · [FFprobe size and format comparison](ex3/comparison.png)

## Exercise 4 - Video info

We added `POST /video/info` to read video metadata. The API forwards the uploaded MP4 to the FFmpeg container, where ffprobe returns the stream and container information as JSON. We return the video codec, resolution, video bitrate in bits per second, average frame rate in fps, pixel format and container duration in seconds.

### Testing and verification

With the containers running, we uploaded `bbb_sample.mp4` to `/video/info`. The endpoint returned HTTP 200 with the following JSON:

```json
{
  "codec": "h264",
  "resolution": {"width": 640, "height": 360},
  "bitrate": 620694,
  "fps": 24.0,
  "pixel_format": "yuv420p",
  "duration": 20.0
}
```

To reproduce the request from `P1/`:

```bash
curl -fsS -F 'file=@../S2/videos/bbb_sample.mp4' http://localhost:8000/video/info
```

We compared these values with the local ffprobe output. All 64 tests passed in Docker Compose with 88.18% coverage.

[Swagger JSON response](ex4/video_info.png)

## Exercise 5 - The BBB container

We added `POST /video/package` to cut 20 seconds from the original Big Buck Bunny film and create one MP4 with an H.264 video stream and three audio streams. We used FFmpeg's `-map` option to map the original audio three times and encode each version with different settings.

| Audio track | Codec | Channels | Target bitrate |
|---|---|---:|---:|
| 1 | AAC | 1 (mono) | 128 kbit/s |
| 2 | MP3 | 2 (stereo) | 64 kbit/s |
| 3 | AC3 | 2 (stereo) | 192 kbit/s |

We chose a lower bitrate for MP3 and kept the video at 640 × 360 by padding the original odd frame height. The packaging endpoint accepts an optional start time in seconds, with a default of 30. We gave this route a separate 160 MiB request limit to support the original 121 MB film.

### Testing and verification

From `P1/`, with Docker Compose running:

```bash
curl -fsS -w '\nHTTP %{http_code}\n' \
  -F 'file=@../S2/videos/BigBuckBunny_640x360.m4v' -F start=30 \
  http://localhost:8000/video/package -o ../S2/videos/bbb_20s.mp4

ffprobe -v error \
  -show_entries stream=index,codec_type,codec_name,channels,bit_rate,duration:format=nb_streams,duration \
  -of json ../S2/videos/bbb_20s.mp4
```

The endpoint returned HTTP 200. FFprobe showed four tracks:

| Index | Type | Codec | Channels | Measured bitrate (bit/s) |
|---|---|---|---|---:|
| 0 | Video | H.264 | — | 602,296 |
| 1 | Audio | AAC | 1 | 122,480 |
| 2 | Audio | MP3 | 2 | 64,034 |
| 3 | Audio | AC3 | 2 | 192,000 |

The video stream lasts exactly 20 seconds. The MP4 container lasts 20.022 seconds because of AC3 audio frame rounding. The resulting `bbb_20s.mp4` is stored locally in `S2/videos/` for the next exercises. All 66 tests passed with 88.40% coverage.

[Swagger response](ex5/package.png) · [FFprobe four-track output](ex5/ffprobe.png)

## Exercise 6 - Track counter

We added `POST /video/tracks` using the ffprobe helper from Exercise 4. It reads the streams of the uploaded MP4 and returns the total number of tracks, with the index, type and codec of each.

### Testing and verification

We tested the endpoint with the `bbb_20s.mp4` file from Exercise 5. From `P1/`:

```bash
curl -fsS -F 'file=@../S2/videos/bbb_20s.mp4' http://localhost:8000/video/tracks
```

The endpoint returned HTTP 200 and correctly detected all four tracks:

```json
{
  "track_count": 4,
  "tracks": [
    {"index": 0, "type": "video", "codec": "h264"},
    {"index": 1, "type": "audio", "codec": "aac"},
    {"index": 2, "type": "audio", "codec": "mp3"},
    {"index": 3, "type": "audio", "codec": "ac3"}
  ]
}
```

All 67 tests passed with 88.54% coverage.

[Swagger track count](ex6/tracks.png)

## Exercise 7 - Macroblocks & motion vectors

We added `POST /video/motion`. It returns the uploaded video with the macroblock grid and the motion vectors drawn on top. Before decoding, the FFmpeg container asks the H.264 decoder to export two kinds of side data:

- `mvs`: the motion vectors. The `codecview` filter draws them with `mv=pf+bf+bb` (forward vectors of P-frames, forward and backward vectors of B-frames).
- `venc_params`: the per-macroblock encoding parameters. With `block=1`, `codecview` uses them to draw the 16 × 16 macroblock grid.

```bash
ffmpeg -export_side_data +mvs+venc_params -i bbb_20s.mp4 \
  -vf codecview=mv=pf+bf+bb:block=1 -c:v libx264 -pix_fmt yuv420p output.mp4
```

### What the AI got wrong

The first command the AI gave us was:

```bash
ffmpeg -flags2 +export_mvs -debug vis_mb_type -i bbb_20s.mp4 \
  -vf codecview=mv=pf+bf+bb -c:v libx264 -an bbb_mb_mv.mp4
```

When we ran it in our FFmpeg container (FFmpeg 5.1.9), it failed with `Unable to parse option value "vis_mb_type"` and produced a 0-byte file. The `-debug vis_mb_type` option, which used to colour the macroblocks, was removed from FFmpeg. Without that option, the command only drew motion vectors and showed no macroblocks. The fix was to export `venc_params` and use the `block=1` option of `codecview`, which we found in `ffmpeg -h filter=codecview`.

### Testing and verification

From `P1/`, with Docker Compose running:

```bash
curl -fsS -F 'file=@../S2/videos/bbb_20s.mp4' \
  http://localhost:8000/video/motion -o ../S2/videos/motion_vectors.mp4

ffprobe -v error -show_entries stream=codec_type,codec_name,width,height:format=duration \
  -of compact ../S2/videos/motion_vectors.mp4
```

The endpoint returned HTTP 200 and a 20.02-second H.264 MP4 at 640 × 360. We opened the video and checked single frames. Frame 400 is a P-frame: the grid covers the whole picture and the arrows follow the bunny's movement, while the static background only shows dots (zero motion). Frame 250 is an I-frame: it only shows the grid, because I-frames have no motion vectors. We checked the frame types with `ffprobe -show_entries frame=pict_type`.

To check that the drawing really comes from the decoder data, we removed one part of the command at a time and counted, on grayscale frame 400, the pixels that differ from the original frame:

| Variant | Pixels changed | Result |
|---|---:|---|
| Full command | 42,768 | Grid and arrows |
| Without `venc_params` | 1,365 | Arrows only, no grid |
| Without `mvs` | 41,415 | Grid only, no arrows |
| `codecview=block=1` only | 41,415 | Grid only |

`venc_params` with `block=1` draws the grid, and `mvs` with `mv=pf+bf+bb` draws the arrows. We also found the grid lines: horizontal lines at y = 0, 16, 32… (23 rows, because 360 / 16 = 22.5 is rounded up) and vertical lines on both edges of each block at x = 0, 15, 16, 31… (40 columns, because 640 / 16 = 40). This matches the 16 × 16 H.264 macroblock size. Finally, drawing only the motion vectors changed 0 pixels on I-frame 250, as expected for a frame without motion prediction.

The grid always shows full 16 × 16 macroblocks. It does not show the smaller H.264 sub-partitions (8 × 8, 4 × 4). All 68 tests passed with 88.69% coverage.

[Swagger response](ex7/swagger.png) · [Output video in a player](ex7/video_player.png) · [Frame 400 with macroblocks and motion vectors](ex7/motion_frame.png) · [I-frame (top) vs P-frame (bottom)](ex7/iframe_vs_pframe.png)

## Exercise 8 - YUV histogram

We added `POST /video/histogram`. It returns a video in which each frame is the histogram of the corresponding input frame. We used the FFmpeg `histogram` filter with its default stack mode:

```bash
ffmpeg -i bbb_20s.mp4 -vf format=yuv420p,histogram -c:v libx264 -pix_fmt yuv420p yuv_histogram.mp4
```

The output is 256 × 636 pixels and shows three graphs: Y at the top (grey scale bar), U in the middle (green to blue) and V at the bottom (green to pink). The x axis is the component value from 0 to 255, and the height of each column is the number of pixels with that value. `format=yuv420p` ensures that the filter receives YUV frames. The filter draws the components of its input pixel format, so an RGB input would otherwise produce an RGB histogram.

### Testing and verification

From `P1/`, with Docker Compose running:

```bash
curl -fsS -F 'file=@../S2/videos/bbb_20s.mp4' \
  http://localhost:8000/video/histogram -o ../S2/videos/yuv_histogram.mp4
```

The endpoint returned HTTP 200 and a 20.02-second H.264 video at 256 × 636. In frame 400 (the bunny in the dark burrow), the Y histogram is concentrated on the left, which corresponds to a dark image. U and V form narrow peaks near the centre (128), which corresponds to colours with low saturation.

To check that the histogram is correct, we created a 2-second solid red video and sent it to the endpoint:

```bash
ffmpeg -f lavfi -i color=c=0xFF0000:s=320x240:d=2 -c:v libx264 -pix_fmt yuv420p ../S2/videos/red.mp4
```

The `signalstats` filter measured Y = 81, U = 90 and V = 240 for this video, which are the BT.601 values for pure red. The histogram returned by the endpoint shows exactly one spike per graph at x = 81 (Y), x = 90 (U) and x = 240 (V). All 69 tests passed with 88.82% coverage.

[Swagger response](ex8/swagger.png) · [Output video in a player](ex8/video_player.png) · [Original frame 400](ex8/original_frame.png) · [Histogram of frame 400](ex8/histogram_frame.png) · [Red test video histogram](ex8/red_histogram.png)

## Exercise 9 - GOP explorer

We added `POST /video/gop`. It uses ffprobe to decode the video and list every frame in display order with its type (`pict_type`) and its compressed size in bytes (`pkt_size`):

```bash
ffprobe -v error -select_streams v:0 -show_entries frame=pict_type,pkt_size -of json bbb_20s.mp4
```

The endpoint returns JSON with the number of frames, the total size, the frame type sequence as a string, the count and average size of the I, P and B frames, and the list of all frames.

### Testing and verification

From `P1/`, with Docker Compose running:

```bash
curl -fsS -F 'file=@../S2/videos/bbb_20s.mp4' http://localhost:8000/video/gop
```

The endpoint returned HTTP 200 for `bbb_20s.mp4` from Exercise 5 (shortened response):

```json
{
  "frame_count": 480,
  "total_size": 1504771,
  "sequence": "IBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBBPBBPBBBP...",
  "summary": {
    "I": {"count": 3, "average_size": 60445},
    "P": {"count": 122, "average_size": 9079},
    "B": {"count": 355, "average_size": 608}
  },
  "frames": [
    {"index": 0, "type": "I", "size": 57442},
    {"index": 1, "type": "B", "size": 433},
    {"index": 2, "type": "B", "size": 869},
    "..."
  ]
}
```

We checked the result against two independent ffprobe commands. `-count_frames` read 480 frames (20 seconds at 24 fps), and the sum of all video packet sizes (`-show_entries packet=size`) was 1,504,771 bytes, the same as `total_size`. The I-frames are at positions 0, 250 and 425. libx264 uses a default maximum GOP of 250 frames and also inserts an I-frame at scene changes. All 70 tests passed with 88.96% coverage.

[Swagger JSON response](ex9/gop.png)

### Comparing -g and -bf

We encoded the same 20 seconds of the original film (from 30 seconds, as in Exercise 5) four times with libx264. Only `-g` (maximum distance between I-frames) and `-bf` (maximum number of consecutive B-frames) changed. From `S2/videos/`:

```bash
for s in "250 3" "24 3" "24 0" "12 2"; do
  set -- $s
  ffmpeg -ss 30 -i BigBuckBunny_640x360.m4v -t 20 -an \
    -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2,setsar=1" \
    -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -g $1 -bf $2 gop_g$1_bf$2.mp4
  curl -fsS -F "file=@gop_g$1_bf$2.mp4" http://localhost:8000/video/gop -o gop_g$1_bf$2.json
done
```

| Setting | Start of the sequence | I-frames | P-frames | B-frames | Avg I (bytes) | Avg P (bytes) | Avg B (bytes) | Total video (bytes) | vs `-g 250 -bf 3` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `-g 250 -bf 3` | `IBBBPBBBPBBBP…` | 3 | 122 | 355 | 60,343 | 9,037 | 764 | 1,554,718 | 1.00× |
| `-g 24 -bf 3` | `IBBBPBBBPBBBPBBBPBBBPBBPIBBB…` | 21 | 121 | 338 | 53,731 | 6,769 | 775 | 2,209,451 | 1.42× |
| `-g 24 -bf 0` | `IPPPPPPPPPPPPPPPPPPPPPPPIPPP…` | 21 | 459 | 0 | 47,275 | 3,188 | — | 2,456,225 | 1.58× |
| `-g 12 -bf 2` | `IBBPBBPBBPBPIBBPBBPBBPBPIBBP…` | 41 | 160 | 279 | 49,303 | 4,356 | 694 | 2,911,922 | 1.87× |

I-frame positions:

- `-g 250`: 0, 250, 425
- `-g 24`: 0, 24, 48, …, 384, 408, **425**, 449, 473
- `-g 12`: 0, 12, 24, …, 408, 420, **425**, 437, 449, 461, 473

All four videos have 480 frames. Frame 425 is a scene change, so the encoder inserts an I-frame there and counts the next GOP from that frame.

Full JSON responses: [g250 bf3](ex9/gop_g250_bf3.json) · [g24 bf3](ex9/gop_g24_bf3.json) · [g24 bf0](ex9/gop_g24_bf0.json) · [g12 bf2](ex9/gop_g12_bf2.json)

### Our explanation
When comparing the four encodings, the first thing we can see is that I-frames take much more space than P-frames and B-frames. In the -g 24 -bf 3 version, an I-frame has an average size of 53,731 bytes, a P-frame 6,769 bytes and a B-frame only 775 bytes. This means that one I-frame takes about as much space as 69 B-frames or 8 P-frames. This happens because an I-frame is encoded independently, using only information from the same image. P-frames and B-frames can also use information from other frames through motion vectors, which makes them smaller.

This is why the GOP size is important. When we change from -g 250 to -g 24, the number of I-frames increases from 3 to 21, and the file size grows from 1,554,718 to 2,209,451 bytes (about 42% bigger). With -g 12, there are 41 I-frames and the file size reaches 2,911,922 bytes, almost twice the size of the -g 250 version. However, this last comparison is not completely fair because it also uses -bf 2. Since all versions use -crf 23, the extra bytes do not give us better quality. They only provide more entry points, which make seeking easier and help recover from errors, since the decoder can only start decoding correctly from an I-frame.

B-frames also make a difference. When we remove them (-bf 0), the file size increases from 2,209,451 to 2,456,225 bytes (11% bigger), even though B-frames are the smallest frames. This is because B-frames can use information from both previous and future frames, so they usually find better matches and need fewer bytes. Another interesting point is that P-frames are smaller in the -bf 0 version (3,188 instead of 6,769 bytes). This is because in an IPPPP... sequence, each P-frame uses the frame just before it as a reference. In an IBBBP... sequence, the P-frame is four frames away from its reference, so there are more changes in the image and more information needs to be encoded.

Another detail is the I-frame at frame 425. It appears in all versions, eve with -g 250, and the frame count starts again after  it. This is probably caused by the scene change. The encoder detects this change and decides to use an I-frame instead of a P-frame, because predicting the neww image would be difficult. 

We can also see that some sequences end with patterns like ...BBP or ...BP before an I-frame. This happens because -bf sets the maximum number of B-frames, not a fixed number. For example, with -g 24, there are 23 frames left after the I-frame. These cannot be divided into complete groups of 4, so the last group can be shorter, like BBP. 

In conclusion, -g 250 -bf 3 is the most efficient option for storage. However, real videos do not always use such long GOPs. This is because seeking to a specific point could require decoding up to 250 frames from the last keyframe, and errors could affect more frames. For streaming, a GOP of around 1–2 seconds is usually a good balance between compression and making seeking easier.


## Exercise 10 - Prompt battle

We generated the same endpoint with two AI coding agents, **Codex** and **Claude Code**, and compared the results. We chose the video info endpoint from Exercise 4 because it is easy to check. Since `/video/info` already exists, both agents had to build a new and independent `POST /video/battle-info` without copying the existing code.

### Method

- Both agents started from the same commit (`d8a1581`) on their own branch (`battle-codex` and `battle-claude`), each in a new session.
- Both received the same [context prompt and task prompt](ex10/CONTEXT_PROMPT.md). The context prompt points them to [AI_CONTEXT.md](../AI_CONTEXT.md) and gives the rules: only add this endpoint, do not edit the documentation, and do not commit.
- We measured both branches in the same way: `git diff --stat main <branch>` for lines of code, the full pytest suite in Docker Compose, live requests with `bbb_20s.mp4`, a file that is not a video, and a 29.97 fps clip.

### Comparison

| | Codex | Claude Code |
|---|---|---|
| Does it work? (`bbb_20s.mp4`) | Yes, HTTP 200 | Yes, HTTP 200 |
| Same result as `/video/info` (ex 4) | Yes | Yes |
| Not a video (JSON file) | HTTP 400 | HTTP 400 |
| 29.97 fps clip | `29.97002997002997` | `29.97` (rounded) |
| Lines added (code + tests) | 77 (51 + 26) | 102 (70 + 32) |
| New tests | 1 | 2 (also a request without a file returns 422) |
| Test suite | 71 passed, 89.09% | 72 passed, 89.09% |
| Followed the rules | Mostly. The parsing is almost the same as the ex 4 code, and one line is 108 characters long. | Yes. It wrote its own parsing with a container bitrate fallback. |
| Ran the tests and the live request itself | Yes | Yes |
| Extra checks without being asked | None | Direct ffprobe comparison, upload of an invalid file |
| Time until working | 4 min | 4 min |
| Time spent fixing it | 0 (nothing to fix) | 0 (nothing to fix) |
| Prompts after the task prompt | 0 | 0 |
| Permissions needed | 3 (Docker access for pytest, Docker Compose, curl) | 0 |
| Commands that failed | 0 | 2 (fixed by itself) |

Both agents returned exactly the same JSON for `bbb_20s.mp4`:

```json
{"codec": "h264", "resolution": {"width": 640, "height": 360}, "bitrate": 601908, "fps": 24.0, "pixel_format": "yuv420p", "duration": 20.022}
```

In both versions, the tests replace the FFmpeg service with a fake, so they do not test the ffprobe parsing itself. We checked it with the live requests. More details are in our [battle notes](ex10/NOTES.md).

### Our verdict

Overall, both agents completed the task successfully, but they have different strengths. Codex is a better option for simple and well-defined tasks because its code is shorter, easier to read and solves the task in a simple way. However, it did not follow all the instructions as carefully as Claude. Claude could be more useful for complex tasks because it writes more tests and checks its results in more detail, although this also means more code and, in this case, bypassing a security setting. For this exercise, we would choose Codex for its simplicity. However, we should mention that we used Claude Pro, while Codex was the free version, so the comparison is not completely equal. 
