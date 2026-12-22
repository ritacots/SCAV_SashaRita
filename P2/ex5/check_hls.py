"""Check the HLS output of POST /video/hls (P2 exercise 5).

Usage, from the repository root, with the API running:

    python P2/ex5/check_hls.py <job_id>

Everything is read over HTTP from /media, as a player would read it.
It uses the local ffprobe and ffmpeg (any recent version) and checks:
- the content type of the playlists and segments;
- that ffprobe can open the master playlist and finds every version;
- that every segment starts with a keyframe that is an IDR frame,
  lasts 2 s (48 frames at 24 fps) and starts 2 s after the previous;
- the BANDWIDTH and AVERAGE-BANDWIDTH of the master playlist, computed
  again from the segment sizes (Content-Length).
The results are written to results.md and results.json in this folder.
"""
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

BASE_URL = "http://localhost:8000"
HERE = Path(__file__).parent


def fetch(url: str, method: str = "GET"):
    """Return (content type, body) of a URL."""
    request = urllib.request.Request(url, method=method)
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.headers, response.read()


def run(command: list[str]) -> str:
    """Run ffprobe or ffmpeg and return what it printed (stdout+stderr)."""
    result = subprocess.run(
        command, check=True, capture_output=True, text=True, timeout=120,
    )
    return result.stdout + result.stderr


def ffprobe_json(*args: str) -> dict:
    return json.loads(run(["ffprobe", "-v", "error", *args, "-of", "json"]))


def parse_master(text: str) -> list[dict]:
    """Return the attributes and the URI of each EXT-X-STREAM-INF."""
    variants, lines = [], text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("#EXT-X-STREAM-INF:"):
            # Split on commas that are not inside quotes (CODECS="a,b")
            pairs = re.findall(r'([A-Z-]+)=("[^"]*"|[^,]*)', line)
            attributes = {key: value.strip('"') for key, value in pairs}
            attributes["URI"] = lines[index + 1]
            variants.append(attributes)
    return variants


def parse_media(text: str) -> tuple[int, list]:
    """Return the target duration and (seconds, file) of each segment."""
    target = int(re.search(r"#EXT-X-TARGETDURATION:(\d+)", text)[1])
    segments = re.findall(r"#EXTINF:([\d.]+),\s*\n(\S+)", text)
    return target, [(float(seconds), name) for seconds, name in segments]


def first_slice_nal(url: str) -> str:
    """Return the NAL type of the first slice of the first video frame.

    The trace_headers bitstream filter prints every NAL unit it reads;
    "5(IDR)" means the segment can be decoded on its own.
    """
    log = run([
        "ffmpeg", "-hide_banner", "-loglevel", "trace", "-i", url,
        "-map", "0:v:0", "-c", "copy", "-bsf:v", "trace_headers",
        "-frames:v", "1", "-f", "null", "-",
    ])
    for line in log.splitlines():
        match = re.search(r"\[trace_headers.*nal_unit_type: (\d+\(\w+\))",
                          line)
        # Types 1 (non-IDR slice) and 5 (IDR slice) carry the picture
        if match and match[1].split("(")[0] in ("1", "5"):
            return match[1]
    return "none"


def check_segment(url: str) -> dict:
    """First frame, frame count and NAL type of one segment."""
    first = ffprobe_json(
        "-select_streams", "v:0", "-read_intervals", "%+#1",
        "-show_entries", "frame=key_frame,pict_type,pts_time", url,
    )["frames"][0]
    count = ffprobe_json(
        "-select_streams", "v:0", "-count_packets",
        "-show_entries", "stream=nb_read_packets", url,
    )["streams"][0]["nb_read_packets"]
    return {
        "key_frame": first["key_frame"] == 1,
        "pict_type": first["pict_type"],
        "pts_time": float(first["pts_time"]),
        "frames": int(count),
        "first_slice": first_slice_nal(url),
    }


def peak(target: int, segments: list) -> float:
    """RFC 8216 section 4.3.4.2 peak (same definition as the API)."""
    best = 0.0
    for first in range(len(segments)):
        bits = duration = 0
        for size, seconds in segments[first:]:
            bits += 8 * size
            duration += seconds
            if duration > 1.5 * target:
                break
            if duration >= 0.5 * target:
                best = max(best, bits / duration)
    return best


def main(job_id: str):
    base = f"{BASE_URL}/media/ladder/{job_id}"
    headers, body = fetch(f"{base}/master.m3u8")
    master_text = body.decode()
    report = {
        "job_id": job_id,
        "master_content_type": headers["content-type"],
        "master": master_text,
        "ffprobe_programs": [],
        "variants": [],
    }

    # ffprobe opens the master playlist like a player: one program per
    # version, with the BANDWIDTH as the variant_bitrate tag
    probe = ffprobe_json(
        "-show_entries",
        "program=program_id:program_tags=variant_bitrate:"
        "stream=codec_name,profile,level,width,height,avg_frame_rate",
        f"{base}/master.m3u8",
    )
    for program in probe["programs"]:
        video = next(s for s in program["streams"] if "width" in s)
        audio = [s["codec_name"] for s in program["streams"]
                 if "width" not in s]
        report["ffprobe_programs"].append({
            "variant_bitrate": int(program["tags"]["variant_bitrate"]),
            "video": f"{video['codec_name']} {video['profile']} "
                     f"level {video['level']}, "
                     f"{video['width']}x{video['height']}, "
                     f"{video['avg_frame_rate']} fps",
            "audio": audio,
        })

    for attributes in parse_master(master_text):
        playlist_url = f"{base}/{attributes['URI']}"
        headers, body = fetch(playlist_url)
        target, segments = parse_media(body.decode())
        duration = ffprobe_json(
            "-show_entries", "format=duration", playlist_url,
        )["format"]["duration"]

        rows, sized = [], []
        for seconds, name in segments:
            segment_url = f"{base}/{name}"
            segment_headers, _ = fetch(segment_url, method="HEAD")
            size = int(segment_headers["content-length"])
            sized.append((size, seconds))
            rows.append({
                "name": name, "seconds": seconds, "bytes": size,
                "content_type": segment_headers["content-type"],
                **check_segment(segment_url),
            })
        start = rows[0]["pts_time"]
        for row in rows:
            row["start"] = round(row["pts_time"] - start, 3)

        total_seconds = sum(seconds for _, seconds in sized)
        report["variants"].append({
            "uri": attributes["URI"],
            "playlist_content_type": headers["content-type"],
            "ffprobe_duration": float(duration),
            "target_duration": target,
            "declared": {key: attributes[key] for key in (
                "BANDWIDTH", "AVERAGE-BANDWIDTH", "RESOLUTION",
                "FRAME-RATE", "CODECS")},
            "measured_peak": round(peak(target, sized)),
            "measured_average": round(
                8 * sum(size for size, _ in sized) / total_seconds),
            "segments": rows,
        })

    (HERE / "results.json").write_text(json.dumps(report, indent=2))
    write_markdown(report)
    print((HERE / "results.md").read_text())


def write_markdown(report: dict):
    """Write the tables of results.md."""
    out = [
        "# HLS check (P2 exercise 5)", "",
        f"job_id `{report['job_id']}`, read over HTTP from "
        f"`{BASE_URL}/media/ladder/<job_id>/` by `check_hls.py`.", "",
        f"Master playlist content type: `{report['master_content_type']}`",
        "", "```", report["master"].strip(), "```", "",
        "## ffprobe on master.m3u8", "",
        "| Program | variant_bitrate | Video | Audio |",
        "|---|---|---|---|",
    ]
    for index, program in enumerate(report["ffprobe_programs"]):
        out.append(f"| {index} | {program['variant_bitrate']} | "
                   f"{program['video']} | {', '.join(program['audio'])} |")

    out += [
        "", "## Declared values against the segments", "",
        "| Playlist | BANDWIDTH | measured peak | AVERAGE-BANDWIDTH | "
        "measured average | RESOLUTION | FRAME-RATE | CODECS | "
        "ffprobe duration |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for variant in report["variants"]:
        declared = variant["declared"]
        out.append(
            f"| {variant['uri']} | {declared['BANDWIDTH']} | "
            f"{variant['measured_peak']} | "
            f"{declared['AVERAGE-BANDWIDTH']} | "
            f"{variant['measured_average']} | {declared['RESOLUTION']} | "
            f"{declared['FRAME-RATE']} | {declared['CODECS']} | "
            f"{variant['ffprobe_duration']:.3f} s |")

    out += [
        "", "## Segments", "",
        "Start: time of the first frame minus the first frame of the "
        "first segment. Content types: playlists "
        f"`{report['variants'][0]['playlist_content_type']}`, segments "
        f"`{report['variants'][0]['segments'][0]['content_type']}`.", "",
        "| Segment | EXTINF (s) | Start (s) | Bytes | Frames | "
        "First frame | First slice NAL |",
        "|---|---|---|---|---|---|---|",
    ]
    all_ok = True
    for variant in report["variants"]:
        for row in variant["segments"]:
            first = ("key " if row["key_frame"] else "not key ") + \
                row["pict_type"]
            ok = row["key_frame"] and row["first_slice"] == "5(IDR)"
            all_ok = all_ok and ok
            out.append(
                f"| {row['name']} | {row['seconds']:.3f} | "
                f"{row['start']:.3f} | {row['bytes']} | {row['frames']} | "
                f"{first} | {row['first_slice']} |")
    count = sum(len(v["segments"]) for v in report["variants"])
    out += ["", f"**{count} segments; all start with an IDR keyframe: "
            f"{'yes' if all_ok else 'NO'}.**", ""]
    (HERE / "results.md").write_text("\n".join(out), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
