#!/usr/bin/env python3
"""Cut the pauses, filler words and repeated lines out of a talking video.

Usage:
  python3 roughcut.py take.mp4 words.json            show the plan, change nothing
  python3 roughcut.py take.mp4 words.json out.mp4    make the cut
  python3 roughcut.py take.mp4 words.json out.mp4 --captions    burn captions in too

words.json holds the time of every word. WhisperX makes one: whisperx take.mp4 --output_format json
A plain list like [{"s": 0.75, "e": 0.91, "w": "This"}] works too.

Next to out.mp4 it also saves out.words.json and out.srt, timed to the new cut.
Needs Python 3 and ffmpeg. The original video is never changed.

Options:
  --gap 0.12         longest silence to leave between words, in seconds
  --keep-fillers     leave um and uh in
  --keep-repeats     leave repeated lines in
"""
import argparse
import difflib
import json
import os
import re
import subprocess
import sys
import tempfile

FILLERS = {"um", "umm", "uh", "uhh", "uhm", "erm", "hmm", "mm", "mmm"}
PAD = 0.05            # room kept on each side of a word so it isn't clipped
LINE_PAUSE = 0.45     # a pause this long, or a full stop, ends a line
SAME_LINE = 0.8       # how alike two lines must be to count as a repeat
CAPTION_WORDS = 3
CAPTION_MAX = 2.0     # longest a caption stays up
CAPTION_GAP = 0.02    # a caption leaves this long before the next one


class Problem(Exception):
    pass


def bare(word):
    return re.sub(r"[^\w']", "", word.lower())


def load_words(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict):
        data = data.get("word_segments") or [w for s in data.get("segments", []) for w in s.get("words", [])]
    if not isinstance(data, list):
        raise Problem("That file has no list of words in it.")
    words = []
    for item in data:
        text = str(item.get("w", item.get("word", ""))).strip()
        if text:
            words.append({"w": text, "s": item.get("s", item.get("start")), "e": item.get("e", item.get("end"))})
    if not any(w["s"] is not None and w["e"] is not None for w in words):
        raise Problem("No word in that file has a start and end time.")
    # WhisperX can leave times off numbers. Fit those words between their neighbors.
    i = 0
    while i < len(words):
        if words[i]["s"] is not None and words[i]["e"] is not None:
            i += 1
            continue
        j = i
        while j < len(words) and (words[j]["s"] is None or words[j]["e"] is None):
            j += 1
        left = words[i - 1]["e"] if i else max(0, words[j]["s"] - 0.3 * (j - i))
        right = words[j]["s"] if j < len(words) else left + 0.3 * (j - i)
        step = max(right - left, 0.02) / (j - i)
        for n in range(i, j):
            words[n]["s"], words[n]["e"] = left + step * (n - i), left + step * (n - i + 1)
        i = j
    for w in words:
        w["s"], w["e"] = float(w["s"]), float(w["e"])
    words.sort(key=lambda w: w["s"])
    return words


def split_lines(words):
    lines = [[]]
    for i, w in enumerate(words):
        lines[-1].append(w)
        pause = words[i + 1]["s"] - w["e"] if i + 1 < len(words) else 0
        if i + 1 < len(words) and (pause >= LINE_PAUSE or w["w"][-1] in ".?!"):
            lines.append([])
    return lines


def is_retake(first, second):
    a, b = [bare(w["w"]) for w in first], [bare(w["w"]) for w in second]
    if len(a) < 3:
        return False
    if b[: len(a)] == a:      # a false start, then the whole line
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= SAME_LINE


def choose(words, fillers=True, repeats=True):
    """Mark each word to keep or cut, and say why."""
    dropped = []
    kept = []
    for w in words:
        if fillers and bare(w["w"]) in FILLERS:
            dropped.append((w["s"], "filler", w["w"]))
        else:
            kept.append(w)
    if repeats:
        lines, out = split_lines(kept), []
        for i, line in enumerate(lines):
            if i + 1 < len(lines) and is_retake(line, lines[i + 1]):
                dropped.append((line[0]["s"], "repeat, kept the later take", " ".join(w["w"] for w in line)))
            else:
                out += line
        kept = out
    return kept, sorted(dropped)


def spans(words, kept, gap, length, fps):
    """Turn kept words into pieces of video, on whole frames so sound and picture stay together."""
    ids = {id(w) for w in kept}
    pieces = []
    for i, w in enumerate(words):
        if id(w) not in ids:
            continue
        before = words[i - 1]["e"] if i else 0.0
        after = words[i + 1]["s"] if i + 1 < len(words) else length
        start = max(w["s"] - PAD, min(before, w["s"]) if i and id(words[i - 1]) in ids else (before + w["s"]) / 2 if i else 0.0)
        end = min(w["e"] + PAD, max(after, w["e"]) if i + 1 < len(words) and id(words[i + 1]) in ids else (w["e"] + after) / 2)
        joined = pieces and i and id(words[i - 1]) in ids and w["s"] - words[i - 1]["e"] <= gap
        if joined:
            pieces[-1][1] = max(pieces[-1][1], end)
        else:
            pieces.append([start, end])
    result = []
    for start, end in pieces:
        a, b = round(max(0, start) * fps), round(min(length, end) * fps)
        if result and a <= result[-1][1]:
            result[-1][1] = max(result[-1][1], b)
        elif b > a:
            result.append([a, b])
    return result


def retime(kept, pieces, fps):
    out = []
    for w in kept:
        done = 0
        for a, b in pieces:
            if w["s"] < b / fps and w["e"] > a / fps:
                s = max(w["s"], a / fps) - a / fps + done / fps
                e = min(w["e"], b / fps) - a / fps + done / fps
                out.append({"s": round(s, 3), "e": round(e, 3), "w": w["w"]})
                break
            done += b - a
    return out


def captions(words):
    groups = [[]]
    for i, w in enumerate(words):
        groups[-1].append(w)
        last = i + 1 == len(words)
        if not last and (len(groups[-1]) == CAPTION_WORDS or w["w"][-1] in ".?!," or words[i + 1]["s"] - w["e"] > 0.3):
            groups.append([])
    out = []
    for i, g in enumerate(groups):
        end = g[-1]["e"] + 0.25
        if i + 1 < len(groups):
            end = min(end, groups[i + 1][0]["s"] - CAPTION_GAP)
        end = min(max(end, g[0]["s"] + 0.1), g[0]["s"] + CAPTION_MAX)
        out.append((g[0]["s"], end, " ".join(w["w"] for w in g)))
    return out


def clock(t, mark):
    ms = round(t * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{mark}{ms % 1000:03}"


def probe(path):
    run = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,avg_frame_rate,width,height:format=duration",
                          "-of", "json", path], capture_output=True, text=True)
    if run.returncode:
        raise Problem(f"ffprobe couldn't read {path}.")
    info = json.loads(run.stdout)
    video = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if not video or not any(s["codec_type"] == "audio" for s in info["streams"]):
        raise Problem("The take needs both a picture and sound.")
    top, bottom = (int(n) for n in video["avg_frame_rate"].split("/"))
    return float(info["format"]["duration"]), (top / bottom if top and bottom else 30.0)


def render(source, target, pieces, fps, srt=None):
    parts = []
    for i, (a, b) in enumerate(pieces):
        start, end = a / fps, b / fps
        fade = min(0.008, (end - start) / 4)
        parts.append(f"[0:v]fps={fps},trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}];"
                     f"[0:a]atrim=start={start:.6f}:end={end:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d={fade:.4f},afade=t=out:st={end - start - fade:.6f}:d={fade:.4f}[a{i}]")
    joined = "".join(f"[v{i}][a{i}]" for i in range(len(pieces)))
    graph = ";".join(parts) + f";{joined}concat=n={len(pieces)}:v=1:a=1[v][a]"
    folder = None
    if srt:
        # Work beside the caption file, so its path needs no escaping inside the filter.
        folder = os.path.dirname(os.path.abspath(srt))
        look = "FontName=Arial,Bold=1,FontSize=15,Outline=2,Shadow=0,Alignment=2,MarginV=80"
        graph += f";[v]subtitles=captions.srt:force_style='{look}'[v2]"
    run = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.abspath(source), "-filter_complex", graph,
                          "-map", "[v2]" if srt else "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", os.path.abspath(target)],
                         capture_output=True, text=True, cwd=folder)
    if run.returncode:
        raise Problem("ffmpeg stopped: " + run.stderr.strip()[-400:])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage=argparse.SUPPRESS)
    p.add_argument("take")
    p.add_argument("words")
    p.add_argument("out", nargs="?")
    p.add_argument("--gap", type=float, default=0.12)
    p.add_argument("--captions", action="store_true")
    p.add_argument("--keep-fillers", action="store_true")
    p.add_argument("--keep-repeats", action="store_true")
    a = p.parse_args()
    if a.out and os.path.abspath(a.out) == os.path.abspath(a.take):
        raise Problem("Save the cut under a new name. The original stays as it is.")
    length, fps = probe(a.take)
    words = load_words(a.words)
    kept, dropped = choose(words, not a.keep_fillers, not a.keep_repeats)
    pieces = spans(words, kept, a.gap, length, fps)
    if not pieces:
        raise Problem("Nothing is left after the cuts.")
    after = sum(b - x for x, b in pieces) / fps
    print(f"{length:.1f} s down to {after:.1f} s, in {len(pieces)} pieces\n")
    for t, why, text in dropped:
        print(f"  cut at {t:6.2f} s  {why}: {text}")
    if not a.out:
        print("\nNothing saved yet. Read the cuts above, then add an output name to make it.")
        return
    timed = retime(kept, pieces, fps)
    base = os.path.splitext(a.out)[0]
    lines = "\n".join(f"{i}\n{clock(s, ',')} --> {clock(e, ',')}\n{text}\n" for i, (s, e, text) in enumerate(captions(timed), 1))
    with open(base + ".words.json", "w", encoding="utf-8") as f:
        json.dump(timed, f, ensure_ascii=False, indent=1)
    with open(base + ".srt", "w", encoding="utf-8") as f:
        f.write(lines)
    if a.captions:
        with tempfile.TemporaryDirectory() as d:
            srt = os.path.join(d, "captions.srt")
            with open(srt, "w", encoding="utf-8") as f:
                f.write(lines.upper())
            render(a.take, a.out, pieces, fps, srt)
    else:
        render(a.take, a.out, pieces, fps)
    print(f"\nSaved {a.out}, {base}.words.json and {base}.srt. Watch it once with sound before you post.")


if __name__ == "__main__":
    try:
        main()
    except (Problem, OSError, json.JSONDecodeError) as err:
        print(f"Couldn't do that. {err}", file=sys.stderr)
        sys.exit(1)
