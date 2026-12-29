#!/usr/bin/env python3
"""Score short videos from a CSV and say which tests have a real winner.

Usage: python3 score.py posts.csv

Required columns: post, views, skip_pct
Optional columns: test, version, length_s, avg_watch_s, saves, sends, comments

Rows that share a "test" name are compared with each other on skip rate. If a version
has more than one post, whole groups are compared, which says more about the next post.
Cutoffs are starting points. Change the constants to fit your account.
"""
import csv
import math
import statistics
import sys

MIN_VIEWS = 50        # below this, don't read the post at all
SKIP_GOOD = 40        # under this, reuse the opening
SKIP_BAD = 60         # at or above this, change the opening
WATCHED_LOW = 25      # percent watched that points at a weak middle
WIN_GAP = 10          # points of skip rate a winner needs
NOISE = 2             # how many standard errors the gap must clear
LEAD_POSTS = 3        # posts of each type before a group can be a lead
WIN_POSTS = 4         # posts of each type before a group can be a win


class BadInput(Exception):
    pass


def number(row, key, line, required=False):
    raw = (row.get(key) or "").strip().rstrip("%").replace(",", "")
    if not raw:
        if required:
            raise BadInput(f"Line {line}: '{key}' is empty.")
        return None
    try:
        value = float(raw)
    except ValueError:
        raise BadInput(f"Line {line}: '{key}' should be a number, got '{raw}'.")
    if not math.isfinite(value) or value < 0:
        raise BadInput(f"Line {line}: '{key}' can't be '{raw}'.")
    return value


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = {"post", "views", "skip_pct"} - set(reader.fieldnames or [])
        if missing:
            raise BadInput("Missing columns: " + ", ".join(sorted(missing)))
        posts = []
        for row in reader:
            line = reader.line_num
            post = {
                "post": (row["post"] or "").strip() or f"line {line}",
                "test": (row.get("test") or "").strip(),
                "version": (row.get("version") or "").strip(),
                "views": number(row, "views", line, required=True),
                "skip": number(row, "skip_pct", line, required=True),
                "length": number(row, "length_s", line),
                "watch": number(row, "avg_watch_s", line),
                "saves": number(row, "saves", line),
                "sends": number(row, "sends", line),
                "comments": number(row, "comments", line),
            }
            if post["skip"] > 100:
                raise BadInput(f"Line {line}: 'skip_pct' can't be over 100.")
            posts.append(post)
    if not posts:
        raise BadInput("No posts in the file.")
    return posts


def watched(post):
    if post["length"] and post["watch"] is not None:
        return 100 * post["watch"] / post["length"]
    return None


def advice(post):
    if post["views"] < MIN_VIEWS:
        return "Too few views to read"
    if post["skip"] >= SKIP_BAD:
        return "Change the first frame and first line"
    pct = watched(post)
    if post["skip"] < SKIP_GOOD:
        if pct is not None and pct < WATCHED_LOW:
            return "Hook works. Fix the middle"
        return "Reuse this opening on the next 3 posts"
    return "Keep the topic, sharpen the hook"


def views_needed(p1, p2):
    """Views each version needs before this gap clears the noise."""
    gap = abs(p1 - p2)
    spread = p1 * (1 - p1) + p2 * (1 - p2)
    return math.ceil(spread * (NOISE / gap) ** 2)


def compare(a, b):
    """Compare two versions. Lower skip rate is better."""
    best, other = sorted((a, b), key=lambda p: p["skip"])
    if min(a["views"], b["views"]) < MIN_VIEWS:
        return None, f"too few views, need at least {MIN_VIEWS} on each"
    gap = other["skip"] - best["skip"]
    if gap < WIN_GAP:
        return None, f"tie, {gap:.0f} points apart"
    p1, p2 = best["skip"] / 100, other["skip"] / 100
    error = math.sqrt(p1 * (1 - p1) / best["views"] + p2 * (1 - p2) / other["views"])
    if p2 - p1 < NOISE * error:
        need = max(MIN_VIEWS, views_needed(p1, p2))
        return None, f"too early, {gap:.0f} points apart but needs about {need} views on each"
    return best, f"{gap:.0f} points lower skip"


def label(post):
    return post["version"] or post["post"]


def judge_groups(groups):
    """Compare types of post. A type leads when all its posts beat all of the other's."""
    usable = {name: [p["skip"] for p in posts if p["views"] >= MIN_VIEWS] for name, posts in groups.items()}
    order = sorted(usable, key=lambda n: statistics.median(usable[n]) if usable[n] else 101)
    facts = ", ".join(f"{n} {statistics.median(usable[n]):.0f}% over {len(usable[n])}" if usable[n] else f"{n} has no post with {MIN_VIEWS} views"
                      for n in order)
    fewest = min(len(s) for s in usable.values())
    if fewest < LEAD_POSTS:
        return f"Too early, needs {LEAD_POSTS} posts of each. Middle skip rate: {facts}"
    best, rest = order[0], order[1:]
    apart = all(max(usable[best]) < min(usable[o]) for o in rest)
    gap = min(statistics.median(usable[o]) for o in rest) - statistics.median(usable[best])
    if not apart or gap < WIN_GAP:
        return f"Tie so far, the groups overlap. Middle skip rate: {facts}"
    word = "wins" if fewest >= WIN_POSTS else "leads"
    return f"{best} {word}, every post beat the others. Middle skip rate: {facts}"


def judge(versions):
    groups = {}
    for p in versions:
        groups.setdefault(p["version"] or p["post"], []).append(p)
    if len(groups) < 2:
        return "Only one version so far"
    if any(len(g) > 1 for g in groups.values()):
        return judge_groups(groups)
    ranked = sorted(versions, key=lambda p: p["skip"])
    results = [(other, *compare(ranked[0], other)) for other in ranked[1:]]
    if all(winner is ranked[0] for _, winner, _ in results):
        notes = ", ".join(f"{why} than {label(o)}" for o, _, why in results)
        return f"{label(ranked[0])} wins: {notes}"
    notes = "; ".join(f"{label(ranked[0])} against {label(o)}: {why}" for o, _, why in results)
    return f"No winner yet. {notes}"


def cell(value, suffix=""):
    return "" if value is None else f"{value:,.0f}{suffix}"


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if len(argv) == 2 else 2
    try:
        posts = load(argv[1])
    except (BadInput, OSError, UnicodeDecodeError) as err:
        print(f"Couldn't read the file. {err}", file=sys.stderr)
        return 1

    print("| Post | Views | Skip | Watched | Saves | Sends | Comments | Next step |")
    print("|---|---|---|---|---|---|---|---|")
    for p in posts:
        name = p["post"].replace("|", "/")
        print(
            f"| {name} | {cell(p['views'])} | {cell(p['skip'], '%')} | {cell(watched(p), '%')} "
            f"| {cell(p['saves'])} | {cell(p['sends'])} | {cell(p['comments'])} | {advice(p)} |"
        )

    tests = {}
    for p in posts:
        if p["test"]:
            tests.setdefault(p["test"], []).append(p)
    if tests:
        print("\n**Tests**\n")
        for name, versions in tests.items():
            print(f"- {name}: {judge(versions)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
