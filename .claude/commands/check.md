---
description: Check everything before a commit and propose a commit message
argument-hint: [what the commit is about]
---

Check the work before a commit: $ARGUMENTS. Run the commands from the repository root unless said otherwise. Do not fix anything without asking, and do not commit.

1. **Changes.** Run `git status --short` and `git diff --stat`. List the changed files and say if any of them is not related to this commit.
2. **No videos or big files.** No video file (`.mp4`, `.webm`, `.mov`, `.mkv`, `.m4v`, `.ts`, `.yuv`) and nothing from `P2/videos/` may be staged or untracked outside the ignored folders. Flag any new file larger than 1 MB.
3. **No secrets.** Search the diff for keys, tokens and passwords, and flag any `.env` file.
4. **Tests.** From `P1/`, run `docker compose run --build --rm api pytest`. Report the number of tests and the coverage, and compare them with the baseline in `AI_CONTEXT.md` (it must not go down without a reason).
5. **Live check.** If a route changed, run `/verify` on it with a clip from `P2/videos/`.
6. **Code rules.** In the added Python lines only:
   - lines longer than 79 characters: `git diff -U0 -- '*.py' | grep '^+[^+]' | awk 'length > 80'`, plus new untracked `.py` files;
   - `subprocess.run` without a list, `check=True` or a timeout;
   - copied helpers instead of reused ones, code without comments, internet code without a cited URL;
   - leftover `print`, debug code or commented-out code.
7. **Docs.** `P2/README.md` and `P2/PROMPTS.md` describe this change, the screenshots they link exist in `P2/exN/`, and there is no `TODO` left for this exercise.
8. **Report** a checklist with ✅ or ❌ for each step and the evidence, then propose a short commit message (`P2 exN: ...`) and the exact `git add` command with the files to include.
