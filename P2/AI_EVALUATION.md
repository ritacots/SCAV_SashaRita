# Exercise 9 - Evaluate your agent
**Alexandra Anashkina & Rita Cots**

## 1. Introduction and AI tools used

In P2 we used Claude Code (Rita, exercises 1 to 6) and Codex (Sasha, exercises 7 and 8) to extend our Monster API. We also used CodeRabbit to review the thumbnail Pull Request written by Codex.

We looked at our [prompts and agent log](PROMPTS.md), [README](README.md), Git history, screenshots, test results and browser logs. We wanted to see where the agents helped us, where they made mistakes and how much work was needed to fix them.

We count the prompts and attempts that appear in our records. We do not have a complete record of all the internal edits and retries of the agents. One commit can contain several attempts.

## 2. Tasks where the AI worked well

### Checking the available encoders (exercise 1)

Our first task was to test the new agent context by adding `GET /video/encoders`. Claude read the context files and checked the real encoders inside the FFmpeg container before writing the endpoint. It reused our existing API architecture and added six tests.

It also stopped FFmpeg to check that the API returned 502. When it started the container again, the endpoint returned 200. The test suite went from 70 to 76 passing tests, and coverage went from 88.96% to 89.40%.

Evidence — [Prompt 1.3](PROMPTS.md#1-level-up-your-agent), [final test screenshot](ex1/final_summary.png), [commit `6c64d77`](https://github.com/ritacots/SCAV_SashaRita/commit/6c64d77).

### Encoding ladder and HLS (exercises 4 and 5)

Claude created the four ladder versions in one FFmpeg run and used the same keyframe times in every version. It tested both orders of creating a new Docker volume and showed that the FFmpeg container could write to `/data` without root. The API volume was read-only, as required.

For HLS, Claude checked the files that FFmpeg generated. The default master playlist was missing the codec information and used an estimated bandwidth, so Claude calculated the real values and wrote the master playlist. It verified that all 40 segments were two seconds long and started with an IDR keyframe. The suite reached 105 passing tests with 92.42% coverage.

Evidence — [ladder checks](ex4/checks.md), [HLS checks](ex5/results.md), [ladder commit `cfbd2e6`](https://github.com/ritacots/SCAV_SashaRita/commit/cfbd2e6), [HLS commit `748cb94`](https://github.com/ritacots/SCAV_SashaRita/commit/748cb94).

### Background jobs and browser testing (exercise 6)

Claude reused the encoding and HLS functions to create background jobs. It read the actual progress from FFmpeg, so the percentage on the website followed the real work. The browser test recorded 30 to 39 different percentage values during each conversion.

It also tested files that were too large, invalid videos, two running jobs and a stopped FFmpeg container. To test a browser without H.265 support, it disabled the HEVC decoder in Chrome and checked that the download button remained available. We reached 142 passing tests and 94.70% coverage.

Evidence — [browser results](ex6/results.md), [initial browser log](ex6/gui_test.log), [H.265 unsupported screenshot](ex6/h265_no_hevc_result.png), [commit `d3d5163`](https://github.com/ritacots/SCAV_SashaRita/commit/d3d5163).

### Refactoring (exercise 8)

Codex measured the code before changing it, reused the upload, FFmpeg and HTTP request helpers, and simplified the job status and download responses. It checked the same metrics after the changes.

| Metric | Before | After |
|---|---:|---:|
| Production code lines | 2685 | 2647 |
| Average complexity | 3.03 | 2.72 |
| Total complexity | 324 | 313 |
| Maximum complexity | 16 | 11 |
| Tests passed | 151 | 151 |
| Tests failed | 0 | 0 |
| Coverage | 94.75% | 96.30% |

The number of Radon blocks increased from 107 to 115 because we added helpers, and blank lines increased from 440 to 453. The frame-selection helper still has a complexity of 11. Some encoded sizes and hashes changed between runs. Codex compared the actual FFmpeg arguments for the ladder and confirmed that the settings were identical. The GUI page hashes also stayed the same.

All 24 live API scenarios and 18 thumbnail checks passed again. Coverage measures the API and services. The FFmpeg worker runs in another container. The final pytest run took 4.38 s compared with 4.37 s before, so we cannot claim a speed improvement. We did not record any new failing tests during the refactor.

Evidence — [baseline](ex8/before.md), [changes and live checks](ex8/after.md), [final results](ex8/results.md), [baseline commit `aed5767`](https://github.com/ritacots/SCAV_SashaRita/commit/aed57678b6af0ae8c6e91f17628b3a6a62c430e4). Exercise 8 is still uncommitted at the time of this evaluation.

## 3. Bugs and mistakes introduced by the AI

### VP9 bitrate (exercise 2)

We asked Claude to create the codec converter. All four codecs worked, but VP9 gave a video bitrate of 2578 kbit/s when we asked for 2000 kbit/s. The tests passed because they used a fake FFmpeg operation. This problem only appeared when we tested a real video.

Rita asked Claude to fix the bitrate while keeping one pass. Claude tried several options and used realtime mode, CBR, a 2-second buffer and a fixed keyframe interval in the final version.

| VP9 at 2000 kbit/s | Before | After |
|---|---:|---:|
| Real video bitrate | 2578k | 2065k |
| Difference from target | +28.9% | +3.3% |
| Size | 6,719,956 B | 5,437,004 B |
| Time | 74.5 s | 17.1 s |
| PSNR | 41.26 dB | 39.95 dB |

The final bitrate was within our 5% limit. The quality measured by PSNR decreased, so the fix had a cost. All 87 tests still passed.

Evidence — [Prompt 2.1 and 2.2](PROMPTS.md#2-codec-converter), [VP9 fix screenshot](ex2/vp9_fix.png), [commit `c4cce80`](https://github.com/ritacots/SCAV_SashaRita/commit/c4cce80).

### Wrong VMAF calculation (exercise 3)

We asked Claude to compare the four codecs using two passes at the same target bitrate. In the first version of the script, VMAF compared 481 frames when the video only had 480. Some scores were close to 2, and FFmpeg printed a warning about non-monotonically increasing DTS.

Claude found that the WebM timestamps were rounded and that `libvmaf` paired some frames with the wrong source frame. It changed the script to compare by frame number and check that exactly 480 frames were compared. VP8 VMAF changed from 79.2 to 88.11, and VP9 from 83.37 to 93.57. The first quality results were invalid and had to be replaced.

Evidence — [results and explanation](ex3/results.md), [script](ex3/codec_wars.py), [commit `45f7993`](https://github.com/ritacots/SCAV_SashaRita/commit/45f7993).

### HLS player and GUI (exercises 5 and 6)

The first HLS player kept old high-quality segments in its buffer when the video looped. The Auto button also cleared the buffer and caused unnecessary quality changes. Claude added its own loop and changed the Auto button to use `hls.nextLevel = -1`. It also fixed the cut-off numbers in the quality change list.

In the Monster API website, the Start button was too close to the progress bars, the HLS player had too much empty space and a 39-byte file was shown as 0.0 MB. After an FFmpeg failure, the page still looked as if it was encoding. Claude corrected the layout, labels, size and failure status. Its first failure-state fix also turned the successful upload bar red. It corrected that again so only the FFmpeg bar showed the failure.

The initial browser log shows an active encode at 41.4% after the worker stopped. The new log shows the final message at 41.7%, and the screenshot shows the red error bar.

Evidence — [HLS player results](ex5/player_results.md), [first GUI log](ex6/gui_test.log), [GUI rerun log](ex6/gui_test_rerun.log), [restart error screenshot](ex6/restart_error.png).

### Thumbnail endpoint (exercise 7)

Codex added the thumbnail route and nine tests. The 151 tests passed, but the first CodeRabbit review found three problems. Codex reproduced all three using real requests.

| Problem found by CodeRabbit | Result before the fix |
|---|---|
| Audio-only M4A with cover art | HTTP 200 returned the cover image |
| Timestamp 0.01 s in a 25 fps red/blue video | Returned blue instead of the expected red frame |
| Timestamp 3.5 s in a 4-second video at 0.5 fps | HTTP 400 for a valid timestamp |

Codex excluded cover art and changed the way it selected frames. The first fix passed nine live checks. CodeRabbit's second review found more cases with delayed video tracks, trailing audio and precise timestamps, and suggested checking the JPEG format in the test. Codex reproduced the three new timing problems and changed the implementation to use the frame timestamps and durations from ffprobe. It added the JPEG-format assertion and all 18 live checks passed.

The merge risk went from moderate to low in the second review. That review assessed commit `6082522`. The last timing fixes were tested locally after the review, before we merged the PR. There was no third independent review of those last fixes.

Evidence — [issue #1](https://github.com/ritacots/SCAV_SashaRita/issues/1), [PR #2](https://github.com/ritacots/SCAV_SashaRita/pull/2), [first review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6467266616), [second review](https://github.com/ritacots/SCAV_SashaRita/pull/2#pullrequestreview-6468166919), [our live checks](ex7/review_checks.md), [first fix `c3872e4`](https://github.com/ritacots/SCAV_SashaRita/commit/c3872e4), [final fix `7d8de71`](https://github.com/ritacots/SCAV_SashaRita/commit/7d8de71).

## 4. Tasks that needed several iterations

These are the attempts we can count from the records. The total number of smaller edits is unknown.

| Task | Recorded attempts | Final result |
|---|---|---|
| Exercise 1, agent setup and encoder endpoint | 3 numbered prompts. The first live request failed with HTTP 000 and one retry worked. | HTTP 200 and 76 passing tests |
| Exercise 2, VP9 bitrate | 2 numbered prompts and 21 measured encoder option combinations for the fix | 2065 kbit/s, within 5% of the target |
| Exercise 3, Codec Wars | 3 numbered prompts, 2 initial benchmarks and 3 final timed rounds | Correct VMAF frame count and median encoding times |
| Exercise 4, encoding ladder | 2 numbered prompts (plan and implementation), 3 timed ladder runs, 2 clean-volume tests | Four versions with aligned keyframes and correct volume permissions |
| Exercise 5, HLS player | 2 numbered prompts. Three player defects were recorded. The exact browser run count is unknown. | Correct quality switching and looping |
| Exercise 6, GUI and GIF | 2 numbered prompts, initial browser log and rerun log. The failure-state fix also required a correction. | Working GUI and a GIF below 10 MB |
| Exercise 7, thumbnail | 5 numbered prompts, 3 committed implementation stages (`f419baf`, `c3872e4`, `7d8de71`) and 2 completed independent reviews | Corrected edge cases and 18 passing live checks |
| Exercise 8, refactor | 3 numbered prompts (measure, refactor and measure again), full pytest runs at all three stages | 151 passing tests and improved metrics |

The VP9 trials count 21 encoder configurations. They are separate from the number of prompts.

For Codec Wars, the second H.265 encoding time was 1087.3 s compared with 28.9 s in the first run, even though the file was identical. The cause was unknown, so Rita asked for three timed rounds with Docker stopped. The final median was 30.9 s, and the long run did not happen again. [Measurement explanation](ex3/results.md).

During the GUI demo work, the first contact-sheet command used `drawtext` and FFmpeg crashed with a Fontconfig error. Claude removed the text overlay. The first GIF was also too big (21.6 MB), so Claude lowered the frame rate, removed dithering and sped up the recording. The final GIF was 9,260,627 bytes. These attempts are recorded in [Prompt 6.2](PROMPTS.md#6-monster-api-website) and the [demo GIF](ex6/demo.gif).

During the thumbnail correction, an FFmpeg command failed because it used a small duration in scientific notation (`7.8125e-05`). Codex changed the duration format and the retry worked. The second CodeRabbit review later found more timing cases, which required a different solution. [Review checks](ex7/review_checks.md).

Some delays came from the environment. During exercise 7, Copilot returned `ACTOR_INELIGIBLE`, Claude login was unavailable and CodeRabbit required a manual trigger because the repository had fewer than ten stars. Two commands posted through VS Code were registered as reviews, and the second request hit the free review limit. We switched to the browser and waited for the limit to reset. [Prompt 7.3–7.5](PROMPTS.md#7-ai-pipeline).

## 5. Incorrect claims or confusion

We found these examples where the agent made a claim that we could check against the evidence.

| Claim or problem | What we found | Correction |
|---|---|---|
| Claude first thought VP9's initial rate-control buffer was too large. | The debug log showed 1500 ms with a 2000 ms buffer. | It tested more configurations and found the effect of scene-cut keyframes. |
| Claude said it tested 17 other VP9 combinations. | It actually tested 21 combinations including the winner, so there were 20 others. | We corrected the number in our log. |
| Claude said our ladder bitrates matched Apple's guidance before reading it. It also said the 480p to 360p pixel ratio was 2.2. | The ranges did not match and the ratio was about 1.78. | Rita asked the agent to read the specification and correct the explanation. |
| Claude wrote a 41-second encoding time in the ladder timeout comment before measuring. | The real runs took 13.8, 15.0 and 16.9 seconds. | It changed the comment to 14–17 seconds. |
| Claude said our own Codec Wars analysis was included in `45f7993`. | The README in the commit ends with the analysis heading. Our text was still unsaved in the editor. | We saved our analysis and added it in `bbb50a1`. |

Evidence — [VP9 investigation](PROMPTS.md#2-codec-converter), [ladder plan and corrections](PROMPTS.md#4-encoding-ladder), [README at `45f7993`](https://github.com/ritacots/SCAV_SashaRita/blob/45f7993713eec9dcdb5ed1ca486f7be85d4fe123/P2/README.md), [student analysis commit `bbb50a1`](https://github.com/ritacots/SCAV_SashaRita/commit/bbb50a1).

There were also cases where an agent needed help with tools. Claude tried to create its own permission settings in exercise 1, but its safety check blocked it. In exercise 6, `docker compose cp` left a root-owned file, so the non-root worker could not delete it. Claude recreated the container. Codex's first GitHub API attempt in exercise 7 failed with a certificate error, which it fixed using the project's CA bundle. These cases are in our [agent log](PROMPTS.md).

## 6. Human intervention and verification

We provided the requirements and decided what results were acceptable. The agents wrote the code, ran tests and prepared the measurements. We had to check their results and decide which changes to accept.

| Our work | AI work |
|---|---|
| Rita set the project rules and asked to test a new endpoint with them. | Claude prepared the context, reusable commands and encoder endpoint. |
| Rita chose to keep one pass for VP9 and required the bitrate to be within 5%. | Claude tested 21 configurations and applied the fix. |
| We requested repeated Codec Wars measurements and wrote our own codec analysis. | Claude wrote the measurement script, corrected the VMAF comparison and saved the data and chart. |
| Rita reviewed the ladder plan, corrected the Apple bitrate explanation and chose the small-source policy. | Claude implemented the ladder and tested the clean volume, keyframes and output files. |
| Rita tried AV1 and the ladder in her browser and recorded the HLS and GUI demos. She specified the real quality changes in the first recording. | Claude implemented the player and website, ran the browser tests and created the GIFs. |
| Sasha proposed the thumbnail feature and created the GitHub issue. Rita installed CodeRabbit and Sasha triggered the first review. Sasha confirmed the decisions to request changes and later merge. | Codex implemented the feature and fixes, tested the reviewer findings, requested the second review and executed the authorised merge. CodeRabbit performed the independent reviews. |
| Sasha asked for the baseline measurements, reviewed the proposed refactor and required all results to be reported. | Codex refactored the code, tested real videos and compared the cloc, coverage and Radon results. |

We did not manually edit the implementations in the cases where the log says so. Our intervention was mainly in choosing requirements, testing the outputs, reviewing the evidence and making decisions. We also wrote and saved the Exercise 3 analysis ourselves. The agents' tests alone could miss real problems, as we saw with VP9 and the thumbnail route.

Evidence — [our prompt history](PROMPTS.md), [student demo](ex6/demo.gif), [CodeRabbit review starting](ex7/coderabbit_processing.png), [merged PR](https://github.com/ritacots/SCAV_SashaRita/pull/2).

## 7. Overall evaluation

The agents worked well when we gave them a clear task and asked for real checks. They could reuse our architecture, write tests, investigate encoder settings and correct bugs. The browser tests and the independent review were especially important because they found problems that we would have missed by checking only the test count.

However, we could not trust every first result or every claim. Claude reported wrong numbers in the VP9 and ladder tasks and incorrectly said our analysis had been committed. Codex's thumbnail endpoint passed all the existing tests while it still had problems with some valid videos. The independent review helped us find and test those cases. We also saw failures caused by tools, account access and the computer environment. We do not know the exact cause of the long H.265 encoding run.

We cannot calculate an overall success rate or the total number of attempts. Claude Code and Codex worked on different tasks, so a direct comparison of their performance would be unfair. Our records show that both can produce working code, but they still need clear requirements, real tests, independent review and human decisions.

### Sasha's observations

For me, exercise 7 was more difficult than I expected because I had problems setting up the AI review. I tried Copilot and Claude before we finally got CodeRabbit to work. Even though all the tests passed, CodeRabbit still found errors in the thumbnail endpoint. I think it was good that we waited and fixed them before merging.

In exercise 8, I found it helpful to compare the results before and after the changes. I wanted to make sure that the AI was actually improving our code and that everything we had done before still worked. I think using AI saved us time, but we still had to check what it was doing and make our own decisions.
