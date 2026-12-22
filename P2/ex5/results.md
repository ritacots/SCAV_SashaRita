# HLS check (P2 exercise 5)

job_id `1fbd3a633fa04f4dac37f34eec68cc40`, read over HTTP from `http://localhost:8000/media/ladder/<job_id>/` by `check_hls.py`.

Master playlist content type: `application/vnd.apple.mpegurl`

```
#EXTM3U
#EXT-X-VERSION:6
#EXT-X-INDEPENDENT-SEGMENTS
#EXT-X-STREAM-INF:BANDWIDTH=5974640,AVERAGE-BANDWIDTH=4818290,RESOLUTION=1920x1080,FRAME-RATE=24.000,CODECS="avc1.640028,mp4a.40.2"
1080p.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=3450928,AVERAGE-BANDWIDTH=2761194,RESOLUTION=1280x720,FRAME-RATE=24.000,CODECS="avc1.64001f,mp4a.40.2"
720p.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=1831872,AVERAGE-BANDWIDTH=1492194,RESOLUTION=854x480,FRAME-RATE=24.000,CODECS="avc1.64001e,mp4a.40.2"
480p.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=1102432,AVERAGE-BANDWIDTH=938722,RESOLUTION=640x360,FRAME-RATE=24.000,CODECS="avc1.64001e,mp4a.40.2"
360p.m3u8
```

## ffprobe on master.m3u8

| Program | variant_bitrate | Video | Audio |
|---|---|---|---|
| 0 | 5974640 | h264 High level 40, 1920x1080, 24/1 fps | aac |
| 1 | 3450928 | h264 High level 31, 1280x720, 24/1 fps | aac |
| 2 | 1831872 | h264 High level 30, 854x480, 24/1 fps | aac |
| 3 | 1102432 | h264 High level 30, 640x360, 24/1 fps | aac |

## Declared values against the segments

| Playlist | BANDWIDTH | measured peak | AVERAGE-BANDWIDTH | measured average | RESOLUTION | FRAME-RATE | CODECS | ffprobe duration |
|---|---|---|---|---|---|---|---|---|
| 1080p.m3u8 | 5974640 | 5974640 | 4818290 | 4818290 | 1920x1080 | 24.000 | avc1.640028,mp4a.40.2 | 20.000 s |
| 720p.m3u8 | 3450928 | 3450928 | 2761194 | 2761194 | 1280x720 | 24.000 | avc1.64001f,mp4a.40.2 | 20.000 s |
| 480p.m3u8 | 1831872 | 1831872 | 1492194 | 1492194 | 854x480 | 24.000 | avc1.64001e,mp4a.40.2 | 20.000 s |
| 360p.m3u8 | 1102432 | 1102432 | 938722 | 938722 | 640x360 | 24.000 | avc1.64001e,mp4a.40.2 | 20.000 s |

## Segments

Start: time of the first frame minus the first frame of the first segment. Content types: playlists `application/vnd.apple.mpegurl`, segments `video/mp2t`.

| Segment | EXTINF (s) | Start (s) | Bytes | Frames | First frame | First slice NAL |
|---|---|---|---|---|---|---|
| 1080p_000.ts | 2.000 | 0.000 | 1118976 | 48 | key I | 5(IDR) |
| 1080p_001.ts | 2.000 | 2.000 | 1236100 | 48 | key I | 5(IDR) |
| 1080p_002.ts | 2.000 | 4.000 | 723612 | 48 | key I | 5(IDR) |
| 1080p_003.ts | 2.000 | 6.000 | 940188 | 48 | key I | 5(IDR) |
| 1080p_004.ts | 2.000 | 8.000 | 1131384 | 48 | key I | 5(IDR) |
| 1080p_005.ts | 2.000 | 10.000 | 1217864 | 48 | key I | 5(IDR) |
| 1080p_006.ts | 2.000 | 12.000 | 1230272 | 48 | key I | 5(IDR) |
| 1080p_007.ts | 2.000 | 14.000 | 1485576 | 48 | key I | 5(IDR) |
| 1080p_008.ts | 2.000 | 16.000 | 1493660 | 48 | key I | 5(IDR) |
| 1080p_009.ts | 2.000 | 18.000 | 1468092 | 48 | key I | 5(IDR) |
| 720p_000.ts | 2.000 | 0.000 | 644652 | 48 | key I | 5(IDR) |
| 720p_001.ts | 2.000 | 2.000 | 659880 | 48 | key I | 5(IDR) |
| 720p_002.ts | 2.000 | 4.000 | 451200 | 48 | key I | 5(IDR) |
| 720p_003.ts | 2.000 | 6.000 | 592576 | 48 | key I | 5(IDR) |
| 720p_004.ts | 2.000 | 8.000 | 675296 | 48 | key I | 5(IDR) |
| 720p_005.ts | 2.000 | 10.000 | 683756 | 48 | key I | 5(IDR) |
| 720p_006.ts | 2.000 | 12.000 | 707820 | 48 | key I | 5(IDR) |
| 720p_007.ts | 2.000 | 14.000 | 807460 | 48 | key I | 5(IDR) |
| 720p_008.ts | 2.000 | 16.000 | 862732 | 48 | key I | 5(IDR) |
| 720p_009.ts | 2.000 | 18.000 | 817612 | 48 | key I | 5(IDR) |
| 480p_000.ts | 2.000 | 0.000 | 308320 | 48 | key I | 5(IDR) |
| 480p_001.ts | 2.000 | 2.000 | 388972 | 48 | key I | 5(IDR) |
| 480p_002.ts | 2.000 | 4.000 | 270908 | 48 | key I | 5(IDR) |
| 480p_003.ts | 2.000 | 6.000 | 340468 | 48 | key I | 5(IDR) |
| 480p_004.ts | 2.000 | 8.000 | 368668 | 48 | key I | 5(IDR) |
| 480p_005.ts | 2.000 | 10.000 | 359268 | 48 | key I | 5(IDR) |
| 480p_006.ts | 2.000 | 12.000 | 370548 | 48 | key I | 5(IDR) |
| 480p_007.ts | 2.000 | 14.000 | 424128 | 48 | key I | 5(IDR) |
| 480p_008.ts | 2.000 | 16.000 | 457968 | 48 | key I | 5(IDR) |
| 480p_009.ts | 2.000 | 18.000 | 441236 | 48 | key I | 5(IDR) |
| 360p_000.ts | 2.000 | 0.000 | 175592 | 48 | key I | 5(IDR) |
| 360p_001.ts | 2.000 | 2.000 | 259252 | 48 | key I | 5(IDR) |
| 360p_002.ts | 2.000 | 4.000 | 181420 | 48 | key I | 5(IDR) |
| 360p_003.ts | 2.000 | 6.000 | 221652 | 48 | key I | 5(IDR) |
| 360p_004.ts | 2.000 | 8.000 | 231616 | 48 | key I | 5(IDR) |
| 360p_005.ts | 2.000 | 10.000 | 228420 | 48 | key I | 5(IDR) |
| 360p_006.ts | 2.000 | 12.000 | 238948 | 48 | key I | 5(IDR) |
| 360p_007.ts | 2.000 | 14.000 | 260192 | 48 | key I | 5(IDR) |
| 360p_008.ts | 2.000 | 16.000 | 275608 | 48 | key I | 5(IDR) |
| 360p_009.ts | 2.000 | 18.000 | 274104 | 48 | key I | 5(IDR) |

**40 segments; all start with an IDR keyframe: yes.**
