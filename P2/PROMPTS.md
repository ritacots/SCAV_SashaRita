# P2 – Prompts and agent log
**Alexandra Anashkina & Rita Cots**

**AI tools:** Claude Code (Rita) and Codex (Sasha).

## 0. Setup and context

### Prompt 0.1 (Rita)
> We have to do P2 now. Read the slides and our repository to understand what we have until now. We want to continue with the same structure and not change the things that already work. Help us do the exercises one by one, keep the code simple and tell us how to test each exercise and what screenshots we need for the readme. Use the P2 folder for the documentation, like we did with S2

(Attached: the P2 Codec Wars slides.)

**AI output:** It read the slides, the repository and the S2 notes. It ran the test suite (70 passed, 88.96% coverage) and listed the encoders of the FFmpeg container: `libvpx`, `libvpx-vp9`, `libx265`, `libsvtav1`, `libaom-av1` and `librav1e` are available, but `libvmaf` is not (only `vmafmotion`). It found that the local FFmpeg 9.0.2 is a full build and that `gh` is not installed.

## 1. Level up your agent

### Prompt 1.1 (Rita)
> Look at our AI_CONTEXT.md from S2 and improve it for P2. Add what is missing, the rules of our project and the errors we had before. Make sure Claude Code reads it automatically. Keep it simple and not too long

**AI output:** It rewrote [AI_CONTEXT.md](../AI_CONTEXT.md) for P2 (64 lines): the FFmpeg encoders available in the container, 12 project rules and a table of seven errors from P1 and S2 with the rule that now prevents each one. It found the errors in `P1/PROMPTS.md`, `S2/PROMPTS.md` and `S2/ex10/NOTES.md`. It created [CLAUDE.md](../CLAUDE.md), which imports `AI_CONTEXT.md` with `@AI_CONTEXT.md` so Claude Code loads it in every session, and [AGENTS.md](../AGENTS.md) for Codex. It added three reusable prompts in [.claude/commands/](../.claude/commands/): `/endpoint`, `/verify` and `/log`.

**What was wrong:** It also tried to create `.claude/settings.json` with allowed and denied commands. Claude Code's safety check blocked it, because an agent should not write its own permissions.

**Fixed by hand:** None.

**Verification:** After the files were created, Claude Code listed `endpoint`, `log` and `verify` as available commands in the same session. We will check in a new session that it follows the rules without being reminded.

### Prompt 1.2 (Rita)
> Create two reusable commands for Claude Code, one to add a new endpoint with its tests and another one to check everything before a commit

**AI output:** `/endpoint` already existed from Prompt 1.1, so it made the test step explicit (a TestClient test with a fake `process_video`, and a 422 test for each invalid parameter) and added a step to check FFmpeg options inside the container before using them. It created [/check](../.claude/commands/check.md), which runs before a commit: changed files, no videos or big files, no secrets, the test suite compared with the baseline, a live check if a route changed, line length and the subprocess rules on the added lines, and the docs. It reports a checklist and proposes the commit message and the `git add` command, but does not commit. It listed the new command in `CLAUDE.md`, `AGENTS.md` and the README.

**Fixed by hand:** None.

**Verification:** We ran `/check` on the Exercise 1 setup before the commit:

| Check | Result |
|---|---|
| Changes | ✅ 9 files, all part of the setup: `AI_CONTEXT.md` (+45 -18), `CLAUDE.md`, `AGENTS.md`, the four files in `.claude/commands/`, `P2/README.md`, `P2/PROMPTS.md`. |
| Videos and big files | ✅ No video files and no new file over 1 MB. `git check-ignore` confirmed that `P2/videos/` is ignored. |
| Secrets | ✅ No `.env` file. The only matches for "secret", "token" and "password" were the text of `/check` itself. |
| Tests | ✅ 70 passed, 88.96% coverage, the same as the baseline. No Python code changed. |
| Live check | Not needed: no route changed. |
| Code rules | ✅ No Python lines added. |
| Docs | ✅ No broken relative links. The only `TODO` left is the first task, which we do next. |

### Prompt 1.3 (Rita)
> /endpoint GET /video/encoders that returns which of VP8, VP9, H.265 and AV1 our ffmpeg container can encode. It doesn't receive a video, so don't use process_video or the upload limits. Test also what happens if the ffmpeg container is not available. Leave the containers running when you finish

This was the first task with the new setup, in a new Claude Code session.

**AI output:** It read the files named in `/endpoint` and said that `encode_video()` and `probe_path()` do not fit, because both need an input file. It reused `FFMPEG_URL` and the httpx error handling of `process_video` instead. Before writing code, it ran `ffmpeg -hide_banner -encoders` inside the container to see the real output. It added:

- [P1/ffmpeg/video.py](../P1/ffmpeg/video.py): `CODEC_ENCODERS` and an internal `GET /video/encoders` that runs `ffmpeg -hide_banner -encoders` (list, `check=True`, 10 s timeout) and looks for `libvpx` (VP8), `libvpx-vp9` (VP9), `libx265` (H.265) and `libsvtav1`, `libaom-av1`, `librav1e` (AV1). It left out `hevc_vaapi` because it needs a GPU the container does not have.
- [P1/services/video.py](../P1/services/video.py): `get_encoders()`, a GET without upload (15 s timeout). It returns 502 if FFmpeg cannot be reached or returns an error, and 504 on a timeout.
- [P1/app/video.py](../P1/app/video.py): the public `GET /video/encoders`. It is not in `VIDEO_ROUTES`, and the upload limits only check POST anyway.
- [P1/tests/test_video.py](../P1/tests/test_video.py): 6 tests. The response with a fake `get_encoders`, POST returns 405 (instead of a 422 test, because the route has no parameters), and the real `get_encoders()` with an httpx `MockTransport`: a normal response, FFmpeg unreachable (502), FFmpeg timeout (504) and FFmpeg error 500 (502).

Then it ran `/verify` by itself on the new route.

**What was wrong:** The first live request, 3 s after `docker compose up --build -d`, failed: `HTTP 000` after 0.22 s and no file written. The output folder existed, so the API was probably not ready yet. **Fix:** It sent the same request again and got HTTP 200. It reported the failure instead of hiding it.

**Fixed by hand:** None.

**Verification:**

| Check | Result |
|---|---|
| Tests | 76 passed (baseline 70 + 6 new), 89.40% coverage (baseline 88.96%) |
| `GET /video/encoders` | HTTP 200 in 0.41 s. VP8, VP9, H.265 and AV1 all `available: true`; AV1 with `libsvtav1`, `libaom-av1` and `librav1e` |
| Cross-check in the container | `ffmpeg -encoders` lists the same 6 encoders |
| `POST /video/encoders` | HTTP 405 `{"detail":"Method Not Allowed"}` |
| `?codec=xyz` | HTTP 200, the extra parameter is ignored |
| `docker compose stop ffmpeg`, then GET | HTTP 502 `{"detail":"Cannot reach FFmpeg service"}` in 4.24 s |
| `docker compose start ffmpeg`, then GET | HTTP 200 in 0.56 s, both containers Up |

The route returns JSON, not a video, so there was no ffprobe check. The response was saved in `P2/videos/encoders.json` (not in Git). It noted one pytest warning that it did not check.
