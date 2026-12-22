# Player test (P2 exercise 5)

`node P2/ex5/player_test.mjs 1fbd3a633fa04f4dac37f34eec68cc40` opened
`http://localhost:8000/player?job=...` in headless Google Chrome and changed
the download speed with the DevTools protocol (`Network.emulateNetworkConditions`,
the same throttling as the Network tab), with the cache disabled. Raw samples
(one per second): [player_test.json](player_test.json). Screenshots:
`player_<step>.png`.

`MediaSource.isTypeSupported('video/mp4; codecs="avc1.640028"')`: `true`.

| Step | Duration | Quality at the end | hls.js estimate at the end |
|---|---|---|---|
| No throttling | 20 s | 1080p | 250.60 Mbit/s |
| 1500 kbit/s | 30 s | 360p | 1.46 Mbit/s |
| 3500 kbit/s | 30 s | 480p | 2.89 Mbit/s |
| 7000 kbit/s | 30 s | 720p | 5.92 Mbit/s |
| No throttling | 25 s | 1080p | 24.89 Mbit/s |
| Click "480p" | 12 s | 480p | 30.96 Mbit/s |
| Click "Auto" | 15 s | 1080p | 40.76 Mbit/s |

Quality changes listed by the page (final run):

```
16:30:41  (video 0.2 s)  start -> 720p  [auto]
16:30:43  (video 2.0 s)  720p -> 1080p  [auto]
16:31:09  (video 8.0 s)  1080p -> 360p  [auto]
16:31:49  (video 6.1 s)  360p -> 480p  [auto]
16:32:14  (video 10.1 s)  480p -> 720p  [auto]
16:32:42  (video 16.1 s)  720p -> 1080p  [auto]
16:32:59  (video 12.4 s)  1080p -> 480p  [manual]
16:33:12  (video 6.1 s)  480p -> 1080p  [auto]
```

- The video looped 7 times in 164 s and was never paused. No error was shown.
- Buffer ahead of the playhead: at most 8.0 s (hls.js defaults keep 30 s).
- hls.js compares its estimate with the **peak** `BANDWIDTH`, and goes up
  only if the level needs less than 70% of the estimate: 480p (1.83 Mbit/s
  peak) was chosen at an estimate of about 2.6 Mbit/s, 720p (3.45 Mbit/s) at
  about 4.7 Mbit/s.
- Going down is slower than the buffer: after throttling to 1500 kbit/s the
  1080p segment already downloading took several seconds, and 360p was on
  screen after about 8 s.
- A manual button shows the new quality in about 1 s (`hls.currentLevel`
  empties the buffer). "Auto" (`hls.nextLevel = -1`) does not empty it.

## What we fixed during the test

The first version used the `loop` attribute of `<video>`. The browser then
jumped back to 0 but kept the last segments of the previous pass in the
buffer: at 1500 kbit/s the video still showed 1080p from 16 s to 20 s in
every loop, and the buffer jumped to about 10 s. The player now empties the
buffer on `ended` and then starts again at 0. Clicking "Auto" used
`hls.currentLevel = -1`, which also emptied the buffer and showed
1080p -> 480p -> 1080p within 3 s; it now uses `hls.nextLevel = -1`.
