"""P2 exercise 4: measure the versions made by POST /video/ladder.

Run from anywhere with the local FFmpeg (it has libvmaf):
    python P2/ex4/measure_ladder.py

It reads the versions saved in P2/videos/ladder/ (downloaded from the
/media URLs of the API) and writes P2/ex4/results.md:
- codec, resolution, duration, target and real video bitrate, size;
- the highest bitrate of one 2-second GOP (useful for HLS BANDWIDTH);
- VMAF against the original, after scaling the version back to the
  size of the original;
- the keyframe times of every version, and whether they are the same.
"""
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LADDER_DIR = ROOT / "P2" / "videos" / "ladder"
TIMEOUT = 1800  # seconds for one FFmpeg run

# (original clip, API response saved by curl, prefix of the versions)
SOURCES = [
    (ROOT / "P2" / "videos" / "bbb_1080_20s.mp4",
     HERE / "ladder_1080.json", "bbb_1080"),
    (ROOT / "S2" / "videos" / "bbb_20s.mp4",
     HERE / "ladder_s2.json", "bbb_20s"),
]


def run(command):
    """Run a command with an argument list and return its output."""
    return subprocess.run(
        command, check=True, timeout=TIMEOUT, capture_output=True,
        text=True,
    ).stdout


def probe(path):
    """Return the video stream, the duration and the video packets."""
    data = json.loads(run([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries",
        "stream=codec_name,profile,width,height,avg_frame_rate"
        ":format=duration:packet=pts_time,size,flags",
        "-of", "json", str(path),
    ]))
    packets = sorted(
        data["packets"], key=lambda packet: float(packet["pts_time"])
    )
    return data["streams"][0], float(data["format"]["duration"]), packets


def keyframes(packets):
    """Times of the keyframes (packets with the K flag) in seconds."""
    return [
        round(float(packet["pts_time"]), 3)
        for packet in packets if "K" in packet["flags"]
    ]


def peak_gop_kbps(packets, keys):
    """Highest bitrate of one GOP (from one keyframe to the next)."""
    bounds = keys + [float("inf")]
    peaks = []
    for start, end in zip(bounds, bounds[1:]):
        size = sum(
            int(p["size"]) for p in packets
            if start <= float(p["pts_time"]) < end
        )
        length = min(end, float(packets[-1]["pts_time"])) - start
        if length > 0.5:  # skip a very short last GOP
            peaks.append(size * 8 / length / 1000)
    return max(peaks)


def vmaf(version, original, width, height, rate):
    """VMAF (model vmaf_v0.6.1) of a version against the original.

    The version is scaled back to the size of the original (bicubic),
    as a player does on a 1080p screen. The frames are paired by
    number (settb + setpts=N on both inputs), as in exercise 3.
    """
    numerator, denominator = rate.split("/")
    retime = f"settb={denominator}/{numerator},setpts=N"
    log = LADDER_DIR / f"vmaf_{version.stem}.json"
    graph = (
        f"[0:v]scale={width}:{height}:flags=bicubic,{retime}[dist];"
        f"[1:v]{retime}[ref];"
        # libvmaf wants a relative or escaped path: run it in LADDER_DIR
        f"[dist][ref]libvmaf=log_fmt=json:log_path={log.name}"
        f":n_threads={os.cpu_count()}"
    )
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin",
            "-i", str(version), "-i", str(original),
            "-lavfi", graph, "-f", "null", "-",
        ],
        check=True, timeout=TIMEOUT, cwd=LADDER_DIR,
    )
    result = json.loads(log.read_text())
    return result["pooled_metrics"]["vmaf"], len(result["frames"])


def main():
    lines = ["# P2 exercise 4 - Encoding ladder results", ""]
    for original, response, prefix in SOURCES:
        ref, ref_duration, _ = probe(original)
        job = json.loads(response.read_text())
        lines += [
            f"## {original.name} ({ref['width']} x {ref['height']}, "
            f"{ref['codec_name']}, {ref_duration:.2f} s)",
            "",
            "| Version | Resolution | Target | Real video bitrate "
            "| Peak 2 s GOP | Size | Duration | VMAF mean | VMAF min "
            "| Frames |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        all_keys = {}
        for rendition in job["renditions"]:
            path = LADDER_DIR / f"{prefix}_{rendition['name']}.mp4"
            stream, duration, packets = probe(path)
            keys = keyframes(packets)
            all_keys[rendition["name"]] = keys
            real = sum(int(p["size"]) for p in packets) * 8 / duration
            score, frames = vmaf(
                path, original, ref["width"], ref["height"],
                ref["avg_frame_rate"],
            )
            lines.append(
                f"| {rendition['name']} "
                f"| {stream['width']} x {stream['height']} "
                f"| {rendition['bitrate']}k | {real / 1000:.0f}k "
                f"| {peak_gop_kbps(packets, keys):.0f}k "
                f"| {path.stat().st_size / 1e6:.2f} MB "
                f"| {duration:.2f} s | {score['mean']:.2f} "
                f"| {score['min']:.2f} | {frames} |"
            )
            print(lines[-1])
        lines += ["", f"Codec and profile of every version: "
                  f"{stream['codec_name']} ({stream['profile']}).", ""]

        # Keyframes: every version must have the same list of times
        first = next(iter(all_keys.values()))
        same = all(keys == first for keys in all_keys.values())
        lines += [
            "Keyframe times (s), from the K flag of the video packets:",
            "",
            "| Version | Count | Times |",
            "|---|---|---|",
        ]
        for name, keys in all_keys.items():
            times = ", ".join(f"{t:g}" for t in keys)
            lines.append(f"| {name} | {len(keys)} | {times} |")
        lines += [
            "",
            f"Same keyframe times in all versions: "
            f"**{'yes' if same else 'NO'}**",
            "",
        ]
        print(f"{original.name}: same keyframes = {same}")

    (HERE / "results.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
