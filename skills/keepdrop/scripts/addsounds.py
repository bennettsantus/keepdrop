#!/usr/bin/env python3
"""Put sound effects on a video at exact times, and keep track of who to credit.

    python3 addsounds.py cues.csv                       check the list, change nothing
    python3 addsounds.py cues.csv video.mp4 out.mp4     add the sounds

cues.csv needs time and file. The rest is optional:

    time,file,volume,license,credit
    0.0,sounds/whoosh.wav,-8,cc0,
    2.4,sounds/pop.wav,-12,cc-by,"Pop by Sam, freesound.org/..., CC BY 4.0"

time is in seconds. volume is in dB, and 0 leaves the sound as it is. Files are found
next to the CSV. Sounds that need a credit are written to a text file next to the video.
Needs ffmpeg.
"""
import csv
import json
import math
import subprocess
import sys
from pathlib import Path

DEFAULT_DB = -10
NO_CREDIT = {"cc0", "public domain", "pdm", "own", "made in code"}


def die(message):
    sys.exit(f"Error: {message}")


def probe(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,channels:format=duration",
                              "-of", "json", str(path)], capture_output=True, text=True, check=True).stdout
    except FileNotFoundError:
        die("ffmpeg isn't installed")
    except subprocess.CalledProcessError:
        die(f"can't read {path}")
    data = json.loads(out)
    kinds = {}  # kind of stream: channels in the first one
    for s in data.get("streams", []):
        kinds.setdefault(s.get("codec_type"), s.get("channels", 0))
    try:
        length = float(data["format"]["duration"])
    except (KeyError, ValueError):
        die(f"can't tell how long {path} is")
    return kinds, length


def stereo(channels):
    # ffmpeg makes mono sound 3 dB quieter when it turns it into stereo. This keeps the level.
    return "pan=stereo|c0=c0|c1=c0" if channels == 1 else "aformat=channel_layouts=stereo"


def number(text, what, row):
    try:
        value = float(text)
    except ValueError:
        value = math.nan
    if not math.isfinite(value):
        die(f"row {row}: {what} should be a number, not '{text}'")
    return value


def read_cues(path):
    path = Path(path)
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items() if isinstance(v, (str, type(None)))}
                    for r in csv.DictReader(f)]
    except (OSError, UnicodeDecodeError) as e:
        die(f"can't read {path}: {e}")
    cues, notes = [], []
    for i, r in enumerate(rows, 2):
        if not any(r.values()):
            continue
        if not r.get("time") or not r.get("file"):
            die(f"row {i}: needs a time and a file")
        start = number(r["time"], "time", i)
        if start < 0:
            die(f"row {i}: time can't be below 0")
        sound = path.parent / r["file"]
        if not sound.is_file():
            die(f"row {i}: can't find {sound}")
        kinds, length = probe(sound)
        if "audio" not in kinds:
            die(f"row {i}: {sound} has no sound in it")
        license_ = r.get("license", "").lower()
        if not license_:
            notes.append(f"{r['file']}: no license written down. Check it before you post")
        elif "nc" in license_.replace("_", "-").split("-") or "noncommercial" in license_:
            notes.append(f"{r['file']}: {license_} doesn't allow commercial use")
        elif license_ not in NO_CREDIT and not r.get("credit"):
            notes.append(f"{r['file']}: {license_} may need a credit, and there isn't one")
        cues.append({"time": start, "file": sound, "length": length, "channels": kinds["audio"], "credit": r.get("credit", ""),
                     "volume": number(r["volume"], "volume", i) if r.get("volume") else DEFAULT_DB})
    if not cues:
        die("the list is empty")
    return sorted(cues, key=lambda c: c["time"]), list(dict.fromkeys(notes))


def main():
    if len(sys.argv) not in (2, 4) or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    cues, notes = read_cues(sys.argv[1])
    print("| Time | Sound | Volume | Length |\n|---|---|---|---|")
    for c in cues:
        print(f"| {c['time']:.2f}s | {c['file'].name} | {c['volume']:g} dB | {c['length']:.2f}s |")
    for n in notes:
        print(f"\nCheck: {n}", end="")
    if notes:
        print()
    if len(sys.argv) == 2:
        return

    video, out = Path(sys.argv[2]), Path(sys.argv[3])
    if not video.is_file():
        die(f"can't find {video}")
    if out.exists() and out.resolve() == video.resolve():
        die("save to a new file, so the original stays safe")
    kinds, length = probe(video)
    if "video" not in kinds:
        die(f"{video} has no picture in it")
    late = [c for c in cues if c["time"] >= length]
    if late:
        die(f"{late[0]['file'].name} starts at {late[0]['time']:.2f}s, but the video ends at {length:.2f}s")

    # A silent bed keeps the sound as long as the video, even when the video has none.
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(video), "-f", "lavfi", "-t", f"{length:.3f}",
           "-i", "anullsrc=r=48000:cl=stereo"]
    parts, names = [], ["[1:a]"]
    if "audio" in kinds:
        parts.append(f"[0:a:0]aresample=48000:async=1:first_pts=0,{stereo(kinds['audio'])}[own]")
        names.append("[own]")
    for i, c in enumerate(cues):
        cmd += ["-i", str(c["file"])]
        parts.append(f"[{i + 2}:a:0]aresample=48000,{stereo(c['channels'])},volume={c['volume']}dB,"
                     f"adelay={round(c['time'] * 48000)}S:all=1[s{i}]")
        names.append(f"[s{i}]")
    parts.append(f"{''.join(names)}amix=inputs={len(names)}:duration=first:normalize=0,"
                 "alimiter=limit=0.89:level=0:latency=1[mix]")
    cmd += ["-filter_complex", ";".join(parts), "-map", "0:v:0", "-map", "[mix]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode:
        die(f"ffmpeg stopped: {done.stderr.strip()[-400:]}")
    print(f"\nSaved {out}")
    credits = list(dict.fromkeys(c["credit"] for c in cues if c["credit"]))
    if credits:
        path = out.with_name(out.stem + "-credits.txt")
        path.write_text("Sounds\n" + "\n".join(credits) + "\n", encoding="utf-8")
        print(f"Saved {path}. Put these in the caption or a comment")


if __name__ == "__main__":
    main()
