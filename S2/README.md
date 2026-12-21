# S2 – MPEG-4 Lab
**Alexandra Anashkina & Rita Cots**

S2 continues P1 by adding video endpoints to the existing API and FFmpeg containers. We keep the S2 documentation and screenshots in this folder.

## Video used for the lab

We downloaded [Big Buck Bunny](https://download.blender.org/peach/bigbuckbunny_movies/) from the official Blender download site. The original film is stored locally in `S2/videos/BigBuckBunny_640x360.m4v`.

For testing the video endpoints, we prepared a 20-second sample starting at 30 seconds. We padded the original 640 × 359 frame to 640 × 360 and encoded it with H.264 and stereo AAC. The sample is stored locally as `S2/videos/bbb_sample.mp4`.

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
