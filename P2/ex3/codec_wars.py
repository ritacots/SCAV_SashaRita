"""P2 exercise 3 - Codec Wars: VP8, VP9, H.265 and AV1 at 2000 kbit/s.

Run from anywhere with the local FFmpeg (it has libvmaf):

    python P2/ex3/codec_wars.py

The script:
1. encodes P2/videos/bbb_1080_20s.mp4 without audio in two passes, at
   the same target bitrate, and times both passes together. It does
   RUNS rounds (VP8, VP9, H.265, AV1, then again), so if the laptop
   gets hot or slower it affects all the codecs, and keeps the median;
2. measures the file size and the real video bitrate (sum of the video
   packet sizes divided by the duration);
3. checks that the output has the same resolution, fps, pixel format
   and frame count as the original;
4. computes VMAF against the original once per codec, on the file of
   the last round.

It writes results.csv, results.md, chart.png and commands.md next to
this file. The encoded videos and the pass logs go to P2/videos/ex3/,
which is not in Git.
"""
import csv
import json
import os
import platform
import shlex
import statistics
import subprocess
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to a file, no window
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "P2" / "videos" / "bbb_1080_20s.mp4"
WORK = ROOT / "P2" / "videos" / "ex3"

TARGET_KBPS = 2000
TOLERANCE = 0.05  # the real bitrate must be within 5% of the target
TIMEOUT = 3600  # seconds for one FFmpeg run
RUNS = 3  # timed rounds of the 4 codecs
# A codec's times are "very different" if the slowest and the
# fastest run differ by more than this share of the median.
SPREAD_WARNING = 0.20

# Encoder options. Every codec uses two passes and a normal quality
# mode (not the realtime VP9 settings of /video/convert):
# - libvpx (VP8, VP9): "-deadline good" is the normal mode (the others
#   are "best" and "realtime"); cpu-used 1 is the libvpx default.
# - libx265: "medium" is the default preset.
# - libsvtav1: presets go from -2 (slowest) to 13 (fastest); 6 is in
#   the middle. Two passes were checked to work in this FFmpeg before.
CODECS = [
    {
        "codec": "VP8",
        "container": "webm",
        "preset": "deadline good, cpu-used 1",
        "args": ["-c:v", "libvpx", "-deadline", "good", "-cpu-used", "1"],
    },
    {
        "codec": "VP9",
        "container": "webm",
        "preset": "deadline good, cpu-used 1, row-mt 1",
        "args": [
            "-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "1",
            "-row-mt", "1",
        ],
    },
    {
        "codec": "H.265",
        "container": "mp4",
        "preset": "preset medium",
        "args": ["-c:v", "libx265", "-preset", "medium", "-tag:v", "hvc1"],
    },
    {
        "codec": "AV1",
        "container": "mp4",
        "preset": "preset 6",
        "args": ["-c:v", "libsvtav1", "-preset", "6"],
    },
]

# Every command run by the script, saved later in commands.md
COMMANDS = []


def run(command, capture=False):
    """Run a command in WORK with an argument list and a timeout."""
    COMMANDS.append(command)
    return subprocess.run(
        command, cwd=WORK, check=True, timeout=TIMEOUT,
        capture_output=capture, text=True,
    )


def pass_args(item, number):
    """Options that turn on pass 1 or pass 2 and name the stats file.

    The stats file name is relative, because the script runs in WORK.
    libx265 keeps its stats in its own file (-x265-stats).
    """
    name = item["codec"].replace(".", "").lower()
    args = ["-pass", str(number), "-passlogfile", f"{name}_pass"]
    if item["codec"] == "H.265":
        args += ["-x265-stats", f"{name}_pass.log"]
    return args


def encode(item, output):
    """Encode in two passes and return the time of both passes."""
    base = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-i", str(SOURCE), "-an", "-pix_fmt", "yuv420p",
        *item["args"], "-b:v", f"{TARGET_KBPS}k",
    ]
    start = time.perf_counter()
    # Pass 1 only analyses the video: the output is thrown away
    run([*base, *pass_args(item, 1), "-f", "null", "-"])
    run([*base, *pass_args(item, 2), output.name])
    return time.perf_counter() - start


def probe(path):
    """Return the video stream data and the total video packet bytes."""
    stream = json.loads(run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-count_packets", "-show_entries",
        "stream=codec_name,width,height,pix_fmt,avg_frame_rate,"
        "nb_read_packets",
        "-of", "json", str(path),
    ], capture=True).stdout)["streams"][0]
    sizes = run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "packet=size", "-of", "csv=p=0", str(path),
    ], capture=True).stdout.split()
    return stream, sum(int(size) for size in sizes)


def vmaf(output, name, rate):
    """Compute VMAF (model vmaf_v0.6.1) of output against the original.

    libvmaf takes the distorted video first and the reference second.
    The frames are paired by number, not by timestamp: WebM stores
    timestamps in milliseconds, so at 24 fps they are rounded, and
    pairing by timestamp compared some VP8/VP9 frames with the wrong
    original frame (481 frames, some with VMAF 2). settb + setpts=N
    give frame n the timestamp n on both inputs.
    """
    numerator, denominator = rate.split("/")
    retime = f"settb={denominator}/{numerator},setpts=N"
    log = f"vmaf_{name}.json"
    graph = (
        f"[0:v]{retime}[dist];"
        f"[1:v]{retime}[ref];"
        f"[dist][ref]libvmaf=log_fmt=json:log_path={log}"
        f":n_threads={os.cpu_count()}"
    )
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
        "-i", output.name, "-i", str(SOURCE),
        "-lavfi", graph, "-f", "null", "-",
    ])
    result = json.loads((WORK / log).read_text())
    pooled = result["pooled_metrics"]["vmaf"]
    return pooled, len(result["frames"])


def cpu_name():
    """Return the CPU model (Windows), or what Python knows."""
    try:
        return subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-CimInstance Win32_Processor).Name"],
            check=True, capture_output=True, text=True, timeout=30,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return platform.processor()


def write_table(rows):
    """Write the results as a markdown table, with why we repeated it."""
    lines = [
        "# Exercise 3 - results",
        "",
        f"Time = median of {RUNS} runs (both passes), done in rounds:",
        "VP8, VP9, H.265, AV1, then again. VMAF was computed once per",
        "codec, on the file of the last round.",
        "",
        "| Codec | Encoder settings | Time, median (s) | Times of the "
        f"{RUNS} runs (s) | Size (bytes) | Real bitrate (kbit/s) "
        "| vs. 2000k | VMAF mean | VMAF min |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        times = ", ".join(
            str(row[f"time_run{run}_s"]) for run in range(1, RUNS + 1)
        )
        lines.append(
            f"| {row['codec']} | {row['preset']} "
            f"| {row['encode_time_s']} | {times} "
            f"| {row['size_bytes']:,} "
            f"| {row['video_kbps']} | {row['deviation_pct']:+}% "
            f"| {row['vmaf_mean']} | {row['vmaf_min']} |"
        )
    lines += [
        "",
        "All outputs: 1920 x 1080, 24 fps, yuv420p, 480 frames, no audio "
        "(checked by the script). VMAF compared the 480 frames of each "
        "output with the original.",
        "",
        "## Why we repeated the measurements",
        "",
        "The first version of the script encoded each codec once.",
        "",
        "- **The H.265 time was 1087 s in one run and 28.9 s in "
        "another**, although the output file was the same, byte for "
        "byte. The extra time was in the first pass. We do not know "
        "the cause (the laptop sleeping, slowing down or being busy). "
        "The other times also changed between the two runs for the "
        "same files: VP9 215 s and 126 s, VP8 22 s and 27 s, AV1 26 s "
        "and 29 s. So now each codec is timed "
        f"{RUNS} times in rounds, with the laptop plugged in and the "
        "Docker containers stopped, and the table shows the median.",
        "- **VMAF of VP8 and VP9 was wrong in the first run.** WebM "
        "stores timestamps in milliseconds, so at 24 fps they are "
        "rounded. The libvmaf filter paired the frames by timestamp "
        "and compared some VP8/VP9 frames with the wrong frame of the "
        "original: it counted 481 frames, and some had a VMAF of 2. "
        "The script now pairs the frames by number (`settb=1/24,"
        "setpts=N` on both inputs) and stops if VMAF does not compare "
        "exactly 480 frames. With the fix, VP8 went from 79.2 to "
        "88.11 and VP9 from 83.37 to 93.57. H.265 and AV1 (MP4) did "
        "not change.",
        "",
    ]
    unstable = [row["codec"] for row in rows if not row["times_stable"]]
    lines.append(
        f"Codecs whose {RUNS} times differ by more than "
        f"{SPREAD_WARNING:.0%} of the median: "
        f"{', '.join(unstable) or 'none'}."
    )
    changing = [row["codec"] for row in rows
                if not row["same_size_all_runs"]]
    if changing:
        lines += [
            "",
            f"The file of {', '.join(changing)} changes a little between "
            "runs (a few kB), although the command is the same. The "
            "size, bitrate and VMAF in the table are from the file of "
            "the last round. VP8, VP9 and H.265 gave the same file, byte "
            "for byte, in every run.",
        ]
    (HERE / "results.md").write_text("\n".join(lines) + "\n")


def draw_chart(rows):
    """Draw one small panel per measure (each has its own scale).

    One measure per panel and the codecs on the x axis, so one colour
    is enough and no legend is needed. The value is written at the top
    of each bar. In the time panel the bar is the median and the grey
    dots are the single runs.
    """
    ink, ink_soft, bar = "#191919", "#666666", "#257de0"
    panels = [
        ("vmaf_mean", "VMAF mean (0-100)", "{:.2f}"),
        ("encode_time_s",
         f"Encoding time, both passes (s): median, dots = {RUNS} runs",
         "{:.0f}"),
        ("video_kbps", "Real video bitrate (kbit/s), dashed = target",
         "{:.0f}"),
        ("size_bytes", "File size (MB)", "{:.2f}"),
    ]
    codecs = [row["codec"] for row in rows]
    figure, axes = plt.subplots(2, 2, figsize=(10, 7), dpi=150)
    for axis, (key, title, label) in zip(axes.flat, panels):
        values = [row[key] for row in rows]
        if key == "size_bytes":
            values = [value / 1e6 for value in values]
        axis.bar(codecs, values, width=0.35, color=bar, zorder=2)
        top = max(values)
        if key == "encode_time_s":
            # The single runs, next to the median bar
            for x, row in enumerate(rows):
                runs = [row[f"time_run{run}_s"]
                        for run in range(1, RUNS + 1)]
                axis.scatter(
                    [x + 0.28] * RUNS, runs, s=16, color=ink_soft,
                    zorder=3,
                )
                top = max(top, *runs)
        for x, value in enumerate(values):
            axis.annotate(
                label.format(value), (x, value), xytext=(0, 6),
                textcoords="offset points", ha="center", va="bottom",
                color=ink, fontsize=9,
            )
        if key == "video_kbps":
            # Target bitrate as a dashed reference line
            axis.axhline(
                TARGET_KBPS, color=ink_soft, linestyle=(0, (6, 4)),
                linewidth=1.5, zorder=3,
            )
        axis.set_title(title, color=ink, fontsize=10, loc="left")
        axis.set_ylim(0, top * 1.18)
        axis.grid(axis="y", color="#e6e6e6", linewidth=0.8, zorder=0)
        axis.tick_params(colors=ink_soft, labelsize=9)
        axis.tick_params(axis="x", colors=ink, labelsize=10)
        for side in ("top", "right", "left"):
            axis.spines[side].set_visible(False)
        axis.spines["bottom"].set_color("#cccccc")
    figure.suptitle(
        "bbb_1080_20s.mp4, two passes at 2000 kbit/s, no audio",
        color=ink, fontsize=12, x=0.01, ha="left",
    )
    figure.tight_layout()
    figure.savefig(HERE / "chart.png", facecolor="white")


def write_commands(version, cpu):
    """Save the environment and every different command that was run."""
    lines = [
        "# Exercise 3 - environment and commands",
        "",
        f"- FFmpeg: `{version}`",
        f"- CPU: {cpu} ({os.cpu_count()} logical processors)",
        f"- OS: {platform.platform()}",
        f"- Python: {platform.python_version()}",
        "- VMAF model: `vmaf_v0.6.1` (libvmaf default)",
        f"- Input: `P2/videos/bbb_1080_20s.mp4`, target "
        f"{TARGET_KBPS} kbit/s, no audio",
        f"- {RUNS} timed rounds (VP8, VP9, H.265, AV1, then again), "
        "one encode at a time, laptop plugged in, Docker containers "
        "stopped.",
        "- Commands run in `P2/videos/ex3/`. Each encode command was "
        f"run {RUNS} times; it is listed once.",
        "",
        "## Encoder settings",
        "",
    ]
    for item in CODECS:
        lines.append(f"- {item['codec']}: `{shlex.join(item['args'])}`")
    lines += ["", "## Commands", "", "```"]
    # dict.fromkeys keeps the order and removes the repeated commands
    unique = dict.fromkeys(shlex.join(command) for command in COMMANDS)
    lines += list(unique)
    lines += ["```", ""]
    (HERE / "commands.md").write_text("\n".join(lines))


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    version = run(
        ["ffmpeg", "-hide_banner", "-version"], capture=True
    ).stdout.splitlines()[0]
    reference, _ = probe(SOURCE)
    rate = reference["avg_frame_rate"]
    frames = int(reference["nb_read_packets"])
    numerator, denominator = (int(part) for part in rate.split("/"))
    duration = frames * denominator / numerator  # 480 / 24 = 20 s

    outputs = {}
    times = {item["codec"]: [] for item in CODECS}
    sizes = {item["codec"]: [] for item in CODECS}
    # Timed rounds: every codec once per round
    for round_number in range(1, RUNS + 1):
        for item in CODECS:
            name = item["codec"].replace(".", "").lower()
            output = WORK / f"{name}_2000k.{item['container']}"
            outputs[item["codec"]] = output
            seconds = encode(item, output)
            times[item["codec"]].append(seconds)
            sizes[item["codec"]].append(output.stat().st_size)
            print(
                f"round {round_number}: {item['codec']} "
                f"{seconds:.1f} s, {sizes[item['codec']][-1]} bytes",
                flush=True,
            )

    # Measurements and VMAF once per codec, on the last round's file
    rows = []
    for item in CODECS:
        codec = item["codec"]
        name = codec.replace(".", "").lower()
        output = outputs[codec]
        stream, video_bytes = probe(output)
        # Same resolution, fps, pixel format and frames as the original
        for key in ("width", "height", "pix_fmt", "avg_frame_rate",
                    "nb_read_packets"):
            if stream[key] != reference[key]:
                raise SystemExit(
                    f"{codec}: {key} is {stream[key]}, "
                    f"the original has {reference[key]}"
                )

        print(f"{codec}: VMAF...", flush=True)
        pooled, vmaf_frames = vmaf(output, name, rate)
        if vmaf_frames != frames:
            raise SystemExit(
                f"{codec}: VMAF compared {vmaf_frames} frames, "
                f"the original has {frames}"
            )
        kbps = video_bytes * 8 / duration / 1000
        deviation = (kbps - TARGET_KBPS) / TARGET_KBPS
        median = statistics.median(times[codec])
        spread = (max(times[codec]) - min(times[codec])) / median
        row = {
            "codec": codec,
            "encoder": item["args"][1],
            "container": item["container"],
            "preset": item["preset"],
            "encode_time_s": round(median, 1),
        }
        for run_number, seconds in enumerate(times[codec], start=1):
            row[f"time_run{run_number}_s"] = round(seconds, 1)
        row.update({
            "time_spread_pct": round(spread * 100, 1),
            "times_stable": spread <= SPREAD_WARNING,
            "same_size_all_runs": len(set(sizes[codec])) == 1,
            "size_bytes": output.stat().st_size,
            "video_kbps": round(kbps),
            "deviation_pct": round(deviation * 100, 1),
            "within_5pct": abs(deviation) <= TOLERANCE,
            "width": stream["width"],
            "height": stream["height"],
            "fps": rate,
            "pix_fmt": stream["pix_fmt"],
            "frames": int(stream["nb_read_packets"]),
            "vmaf_frames": vmaf_frames,
            "vmaf_mean": round(pooled["mean"], 2),
            "vmaf_min": round(pooled["min"], 2),
            "vmaf_harmonic_mean": round(pooled["harmonic_mean"], 2),
        })
        rows.append(row)
        print(f"{codec}: {row}", flush=True)

    with (HERE / "results.csv").open("w", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    write_table(rows)
    draw_chart(rows)
    write_commands(version, cpu_name())

    outside = [row["codec"] for row in rows if not row["within_5pct"]]
    print("Outside 5% of the target:", ", ".join(outside) or "none")
    unstable = [row["codec"] for row in rows if not row["times_stable"]]
    print("Very different times:", ", ".join(unstable) or "none")


if __name__ == "__main__":
    main()
