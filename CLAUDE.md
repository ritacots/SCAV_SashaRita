# Claude Code instructions

@AI_CONTEXT.md

## Workflow for every task

1. Read the files you will change before editing them, and say in one or two lines where the change fits.
2. Make the smallest change that does the task. Do not refactor code you were not asked to touch.
3. Run the test suite and a live request, check the output with ffprobe, and report the numbers.
4. End with: files changed, test result, live result, and anything that failed or that you were unsure about.

## Reusable commands

- `/endpoint <description>`: add a new video endpoint with its tests, following the project rules.
- `/verify <route> <clip>`: run the tests and a live request, and check the output.
- `/check [topic]`: check everything before a commit and propose the commit message.
- `/log <exercise>`: write the agent log entry for `P2/PROMPTS.md`.
