#!/usr/bin/env python3
"""KeepDrop's memory: what to keep, what to drop and what to test next. Python 3 only.

  setup            start a business: the starter library and its main goal
  brief            the one page to read before any work. It never grows past a set size
  rule             the business's current rules: add, replace, drop, list
  goal             save this week's number for the main goal
  import FILE      add or update posts from a CSV (see assets/posts-template.csv)
  plan             save the hook options for a new post
  pick             save which option you chose, and your final wording
  posted           mark a picked post as live
  result           save the numbers for a post
  type             set or fix a post's hook type
  due              posts that are ready to score
  list             every post and its scored numbers
  suggest          hook types to try next
  check            is the model better than a simple median?
  run              the checklist for a working session: start, status, skip, finish
  source           notes the run must read: add, read, list
  lesson           what a scored post taught you
  library          hooks, stories, scripts, value and asks to reuse: add, list
  export           write a CSV that score.py can read

Run "python3 keepdrop.py COMMAND -h" for the options.
"""
import argparse
import csv
import difflib
import hashlib
import json
import math
import random
import re
import sqlite3
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

DB = Path.home() / ".keepdrop" / "keepdrop.db"
STARTER = Path(__file__).resolve().parent.parent / "assets" / "starter-library.csv"
SCORE_AFTER = timedelta(hours=48)
MIN_VIEWS = 50          # same floor as score.py: below this, skip rate is noise
MIN_CHECKS = 20         # predictions needed before "check" gives a verdict
DRAWS = 5000

# How far apart we expect things to be before seeing data. Starting guesses.
#   post: spread between posts of one hook type.  kind: spread between hook types.
PRIOR = {"skip": {"post": 15.0, "kind": 10.0}, "views": {"post": 0.8, "kind": 0.5}}
PRIOR_WEIGHT = 4        # the post spread guess counts as this many posts

SCHEMA = """
CREATE TABLE IF NOT EXISTS ideas (
  id INTEGER PRIMARY KEY, business TEXT NOT NULL, platform TEXT NOT NULL,
  topic TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS options (
  idea_id INTEGER NOT NULL REFERENCES ideas(id), n INTEGER NOT NULL,
  hook_type TEXT NOT NULL, hook TEXT NOT NULL,
  picked INTEGER NOT NULL DEFAULT 0, why TEXT, PRIMARY KEY (idea_id, n));
CREATE TABLE IF NOT EXISTS posts (
  id INTEGER PRIMARY KEY, idea_id INTEGER UNIQUE REFERENCES ideas(id),
  business TEXT NOT NULL, platform TEXT NOT NULL, posted_at TEXT,
  hook TEXT NOT NULL, hook_type TEXT, look TEXT, topic TEXT, ask TEXT,
  test TEXT, version TEXT, length_s REAL, held_back INTEGER NOT NULL DEFAULT 0, notes TEXT);
CREATE TABLE IF NOT EXISTS results (
  id INTEGER PRIMARY KEY, post_id INTEGER NOT NULL REFERENCES posts(id),
  measured_at TEXT NOT NULL, views REAL NOT NULL, skip_pct REAL, avg_watch_s REAL,
  saves REAL, sends REAL, comments REAL, UNIQUE (post_id, measured_at));
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY, business TEXT NOT NULL, plan_target INTEGER NOT NULL,
  started_at TEXT NOT NULL, first_idea INTEGER NOT NULL, finished_at TEXT);
CREATE TABLE IF NOT EXISTS skips (
  run_id INTEGER NOT NULL REFERENCES runs(id), item TEXT NOT NULL, why TEXT NOT NULL,
  PRIMARY KEY (run_id, item));
CREATE TABLE IF NOT EXISTS sources (
  id INTEGER PRIMARY KEY, business TEXT NOT NULL, name TEXT NOT NULL, path TEXT NOT NULL,
  read_text TEXT, reading_text TEXT, part INTEGER NOT NULL DEFAULT 0, UNIQUE (business, name));
CREATE TABLE IF NOT EXISTS lessons (
  post_id INTEGER PRIMARY KEY REFERENCES posts(id), verdict TEXT NOT NULL, why TEXT NOT NULL,
  created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS library (
  id INTEGER PRIMARY KEY, business TEXT, kind TEXT NOT NULL, text TEXT NOT NULL,
  type TEXT, origin TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS uses (
  idea_id INTEGER NOT NULL REFERENCES ideas(id), item_id INTEGER NOT NULL REFERENCES library(id),
  PRIMARY KEY (idea_id, item_id));
CREATE TABLE IF NOT EXISTS rules (
  id INTEGER PRIMARY KEY, business TEXT NOT NULL, text TEXT NOT NULL, ban TEXT,
  created_at TEXT NOT NULL, retired_at TEXT);
CREATE TABLE IF NOT EXISTS goals (business TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS goal_values (
  business TEXT NOT NULL, day TEXT NOT NULL, value REAL NOT NULL, PRIMARY KEY (business, day));
"""
KINDS = ["hook", "story", "script", "value", "ask"]
PROVEN_POSTS = 4        # same as score.py: 4 posts before a type can be a win
MAX_TESTS = 3           # open tests at once
MAX_RULES = 10          # current rules per business
MAX_LINE = 140          # characters in a rule or a lesson
MAX_BRIEF = 3000        # characters in the brief, however many posts there are
MAX_SOURCE = 24000      # a longer file mixes rules with history, so it gets skimmed
OWN_CUTOFFS = 12        # scored posts before a business gets its own cutoffs
PART = 6000             # characters shown at a time, small enough not to get cut off
TEXT = ["hook_type", "look", "topic", "ask", "test", "version", "notes"]
METRICS = ["views", "skip_pct", "avg_watch_s", "saves", "sends", "comments"]
COLUMNS = ["business", "platform", "posted_at", "hook", *TEXT, "length_s", "held_back",
           "measured_at", *METRICS, "hold_pct"]
# assets/posts-template.csv uses these names. EXTRA columns are kept as they are.
RENAME = {"date": "posted_at", "hook_text": "hook"}
EXTRA = ["reason_held_back", "big_change_by_3s", "voice", "sound", "time_slot", "new_footage", "goal_count"]


class Problem(Exception):
    pass


# ---------- reading input ----------

def slug(text):
    return "-".join((text or "").lower().replace("_", " ").replace("-", " ").split())


def when(text, what="date"):
    """Parse a local date or time. A date alone means the end of that day."""
    text = (text or "").strip()
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        raise Problem(f"{what} should look like 2026-12-28 or 2026-12-28 16:30, got '{text}'")
    if value.tzinfo:
        value = value.astimezone().replace(tzinfo=None)
    return value.replace(hour=23, minute=59) if len(text) <= 10 else value


def stamp(value):
    return value.isoformat(sep=" ", timespec="minutes")


def ready_at(posted_at):
    """When a post can be scored. A post saved with only a date is ready from the start of day 2."""
    at = datetime.fromisoformat(posted_at) + SCORE_AFTER
    return at.replace(hour=0, minute=0) if posted_at.endswith("23:59") else at


def number(raw, what, top=None):
    if raw is None or str(raw).strip() == "":
        return None
    try:
        value = float(str(raw).strip().rstrip("%").replace(",", ""))
    except ValueError:
        raise Problem(f"{what} should be a number, got '{raw}'")
    if not math.isfinite(value) or value < 0 or (top is not None and value > top):
        raise Problem(f"{what} can't be '{raw}'")
    return value


def metrics(row):
    found = {k: number(row.get(k), k, 100 if k == "skip_pct" else None) for k in METRICS}
    hold = number(row.get("hold_pct"), "hold_pct", 100)
    if hold is not None:
        if found["skip_pct"] is not None and abs(found["skip_pct"] + hold - 100) > 1:
            raise Problem("skip_pct and hold_pct disagree, they should add up to 100")
        if found["skip_pct"] is None:
            found["skip_pct"] = 100 - hold
    if found["views"] is None:
        if any(v is not None for v in found.values()):
            raise Problem("views is needed when other numbers are filled in")
        return None
    return found


# ---------- storage ----------

def connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    if "extra" not in [c["name"] for c in con.execute("PRAGMA table_info(posts)")]:
        con.execute("ALTER TABLE posts ADD COLUMN extra TEXT")
    if "builds_on" not in [c["name"] for c in con.execute("PRAGMA table_info(posts)")]:
        con.execute("ALTER TABLE posts ADD COLUMN builds_on INTEGER REFERENCES posts(id)")
        con.execute("ALTER TABLE posts ADD COLUMN change TEXT")
    return con


def save_result(con, post, found, measured):
    if not post["posted_at"]:
        raise Problem(f"post {post['id']} isn't marked as posted yet")
    if measured < datetime.fromisoformat(post["posted_at"]) and \
            measured.date() < datetime.fromisoformat(post["posted_at"]).date():
        raise Problem("the numbers are dated before the post went up")
    con.execute(
        f"INSERT INTO results (post_id, measured_at, {', '.join(METRICS)}) VALUES (?,?,?,?,?,?,?,?) "
        "ON CONFLICT (post_id, measured_at) DO UPDATE SET "
        + ", ".join(f"{m} = excluded.{m}" for m in METRICS),
        [post["id"], stamp(measured), *(found[m] for m in METRICS)])


def import_csv(con, path, business=None):
    """All or nothing. A post is matched on business, platform, day and hook."""
    added = updated = scored = 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [RENAME.get(n, n) for n in reader.fieldnames or []]
        names = set(reader.fieldnames) | ({"business"} if business else set())
        missing = {"business", "platform", "posted_at", "hook"} - names
        if missing:
            raise Problem("missing columns: " + ", ".join(sorted(missing)))
        unknown = names - {*COLUMNS, *EXTRA, "post", "hours_live"}
        if unknown:
            raise Problem("unknown columns: " + ", ".join(sorted(map(str, unknown))))
        with con:
            for row in reader:
                try:
                    owner, platform = slug(row.get("business") or business), slug(row["platform"])
                    hook = (row["hook"] or "").strip()
                    if not (owner and platform and hook):
                        raise Problem("business, platform and hook can't be empty")
                    posted = when(row["posted_at"], "posted_at")
                    fields = {k: (row.get(k) or "").strip() or None for k in TEXT}
                    fields["hook_type"] = slug(fields["hook_type"]) or None
                    fields["length_s"] = number(row.get("length_s"), "length_s")
                    held = slug(row.get("held_back"))
                    if held not in ("", "yes", "no", "1", "0"):
                        raise Problem("held_back should be yes or no")
                    fields["held_back"] = None if not held else int(held in ("yes", "1"))
                    # An empty cell never wipes something already saved.
                    fields = {k: v for k, v in fields.items() if v is not None}
                    old = con.execute(
                        "SELECT id, extra FROM posts WHERE business=? AND platform=? AND lower(hook)=lower(?) "
                        "AND date(posted_at)=date(?)", (owner, platform, hook, stamp(posted))).fetchone()
                    extra = {k: row[k].strip() for k in EXTRA if (row.get(k) or "").strip()}
                    if extra:
                        before = json.loads(old["extra"] or "{}") if old else {}
                        fields["extra"] = json.dumps({**before, **extra})
                    if old:
                        post_id = old["id"]
                        if fields:
                            con.execute(f"UPDATE posts SET {', '.join(k + '=?' for k in fields)} WHERE id=?",
                                        [*fields.values(), post_id])
                        updated += 1
                    else:
                        fields.update(business=owner, platform=platform, hook=hook, posted_at=stamp(posted))
                        post_id = con.execute(
                            f"INSERT INTO posts ({', '.join(fields)}) VALUES ({', '.join('?' * len(fields))})",
                            list(fields.values())).lastrowid
                        added += 1
                    found = metrics(row)
                    if found:
                        hours = number(row.get("hours_live"), "hours_live")
                        if (row.get("measured_at") or "").strip():
                            measured = when(row["measured_at"], "measured_at")
                        elif hours is not None:
                            measured = posted + timedelta(hours=hours)
                        else:
                            raise Problem("measured_at or hours_live is needed with numbers, "
                                          "so we know how old the post was")
                        save_result(con, get_post(con, post_id), found, measured)
                        scored += 1
                except Problem as err:
                    raise Problem(f"line {reader.line_num}: {err}. Nothing was imported")
    return added, updated, scored


def get_post(con, post_id):
    post = con.execute("SELECT * FROM posts WHERE id=?", (post_id,)).fetchone()
    if not post:
        raise Problem(f"there's no post {post_id}")
    return post


def scored_posts(con, business=None, platform=None):
    """Each post with its first numbers from 48 hours on, so posts are compared at a similar age."""
    where, args = ["posted_at IS NOT NULL"], []
    for key, value in (("business", business), ("platform", platform)):
        if value:
            where.append(f"{key}=?")
            args.append(slug(value))
    out = []
    for post in con.execute(f"SELECT * FROM posts WHERE {' AND '.join(where)} ORDER BY posted_at, id", args):
        ready = stamp(ready_at(post["posted_at"]))
        row = con.execute("SELECT * FROM results WHERE post_id=? AND measured_at>=? ORDER BY measured_at LIMIT 1",
                          (post["id"], ready)).fetchone()
        out.append({**dict(post), **({k: row[k] for k in ["measured_at", *METRICS]} if row else
                                     dict.fromkeys(["measured_at", *METRICS]))})
    return out


# ---------- the model ----------

def usable(posts, metric):
    """(hook type, value) pairs, oldest first. Lower is always better."""
    out = []
    for p in posts:
        if p["held_back"] or not p["hook_type"] or p["views"] is None:
            continue
        if metric == "skip" and p["skip_pct"] is not None and p["views"] >= MIN_VIEWS:
            out.append((p["hook_type"], p["skip_pct"]))
        elif metric == "views":
            out.append((p["hook_type"], -math.log(p["views"] + 1)))
    return out


def fit(pairs, metric):
    """Estimate each hook type, pulling types with few posts toward the overall middle.

    The unit is the post, not the view: 2,000 views on one reel is still one try.
    Returns ({type: (estimate, uncertainty)}, estimate for an untried type).
    """
    prior = PRIOR[metric]
    groups = {}
    for kind, y in pairs:
        groups.setdefault(kind, []).append(y)
    means = {k: statistics.fmean(v) for k, v in groups.items()}
    squares = sum((y - means[k]) ** 2 for k, y in pairs)
    freedom = len(pairs) - len(groups)
    noise = (PRIOR_WEIGHT * prior["post"] ** 2 + squares) / (PRIOR_WEIGHT + freedom)
    spread = prior["kind"] ** 2
    weight = {k: 1 / (spread + noise / len(v)) for k, v in groups.items()}
    middle = sum(weight[k] * means[k] for k in groups) / sum(weight.values())
    out = {}
    for k, v in groups.items():
        precision = len(v) / noise + 1 / spread
        out[k] = ((means[k] * len(v) / noise + middle / spread) / precision, math.sqrt(1 / precision))
    return out, (middle, math.sqrt(spread))


def chances(estimates, seed=0):
    """How often each type comes out best when we draw from what we believe."""
    rng = random.Random(seed)
    names = sorted(estimates)
    wins = dict.fromkeys(names, 0)
    for _ in range(DRAWS):
        wins[min(names, key=lambda n: rng.gauss(*estimates[n]))] += 1
    return {n: w / DRAWS for n, w in wins.items()}


def walk_forward(pairs, metric):
    """Predict each post using only the posts before it. Returns average misses."""
    miss = {"overall median": [], "hook type median": [], "model": []}
    for i in range(3, len(pairs)):
        past, (kind, actual) = pairs[:i], pairs[i]
        overall = statistics.median(y for _, y in past)
        same = [y for k, y in past if k == kind]
        estimates, new = fit(past, metric)
        miss["overall median"].append(abs(actual - overall))
        miss["hook type median"].append(abs(actual - (statistics.median(same) if same else overall)))
        miss["model"].append(abs(actual - estimates.get(kind, new)[0]))
    return {k: statistics.fmean(v) for k, v in miss.items() if v}, max(0, len(pairs) - 3)


# ---------- commands ----------

def table(head, rows):
    rows = [[("" if c is None else str(c)).replace("|", "/") for c in r] for r in rows]
    widths = [max(len(r[i]) for r in [head, *rows]) for i in range(len(head))]
    for r in [head, ["-" * w for w in widths], *rows]:
        print("  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip())


def show(value, suffix=""):
    return "" if value is None else f"{value:,.0f}{suffix}"


def cmd_import(con, a):
    added, updated, scored = import_csv(con, a.file, a.business)
    print(f"{added} posts added, {updated} updated, {scored} with numbers.")


def cmd_plan(con, a):
    options = []
    for text in a.option:
        kind, sep, hook = text.partition(":")
        if not sep or not slug(kind) or not hook.strip():
            raise Problem(f"write each option as 'hook type: hook', got '{text}'")
        options.append((slug(kind), hook.strip()))
    if len(options) < 2:
        raise Problem("give at least 2 options, or there's no choice to learn from")
    for _, hook in options:
        check_rules(con, a.business, hook)
    waiting = unlearned(con, slug(a.business))
    if waiting:
        raise Problem("finish the last posts before planning new ones: " + ", ".join(waiting))
    with con:
        idea = con.execute("INSERT INTO ideas (business, platform, topic, created_at) VALUES (?,?,?,?)",
                           (slug(a.business), slug(a.platform), a.topic, stamp(datetime.now()))).lastrowid
        con.executemany("INSERT INTO options (idea_id, n, hook_type, hook) VALUES (?,?,?,?)",
                        [(idea, n, *o) for n, o in enumerate(options, 1)])
        for item in a.use:
            if not con.execute("SELECT 1 FROM library WHERE id=? AND (business IS NULL OR business=?)",
                               (item, slug(a.business))).fetchone():
                raise Problem(f"there's no library item {item} for this business")
            con.execute("INSERT OR IGNORE INTO uses VALUES (?,?)", (idea, item))
    print(f"Saved idea {idea}.")
    table(["#", "Type", "Hook"], [(n, *o) for n, o in enumerate(options, 1)])


def cmd_pick(con, a):
    idea = con.execute("SELECT * FROM ideas WHERE id=?", (a.idea,)).fetchone()
    option = con.execute("SELECT * FROM options WHERE idea_id=? AND n=?", (a.idea, a.number)).fetchone()
    if not idea or not option:
        raise Problem(f"there's no option {a.number} on idea {a.idea}")
    if con.execute("SELECT 1 FROM posts WHERE idea_id=?", (a.idea,)).fetchone():
        raise Problem(f"idea {a.idea} already has a pick")
    business = idea["business"]
    check_rules(con, business, a.final or option["hook"])
    if (a.test or a.builds_on) and not (a.change or "").strip():
        raise Problem("name the one thing that's different with --change")
    if a.builds_on and a.builds_on not in [w["id"] for w in winners(con, business)]:
        raise Problem(f"post {a.builds_on} has no 'keep' lesson for {business}, so there's nothing to build on")
    running = open_tests(con, business)
    if a.test and a.test not in running and len(running) >= MAX_TESTS:
        raise Problem(f"{MAX_TESTS} tests are already open: {', '.join(running)}. Score one first")
    with con:
        con.execute("UPDATE options SET picked=1, why=? WHERE idea_id=? AND n=?", (a.why, a.idea, a.number))
        post = con.execute(
            "INSERT INTO posts (idea_id, business, platform, topic, hook, hook_type, test, version, builds_on, change) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (a.idea, idea["business"], idea["platform"], idea["topic"], a.final or option["hook"],
             option["hook_type"], a.test, a.version, a.builds_on, a.change)).lastrowid
    print(f"Saved as post {post}. When it's live: python3 keepdrop.py posted {post}")


def cmd_posted(con, a):
    get_post(con, a.post)
    at = when(a.at) if a.at else datetime.now()
    with con:
        con.execute("UPDATE posts SET posted_at=? WHERE id=?", (stamp(at), a.post))
    print(f"Post {a.post} went up {stamp(at)}. Score it from {stamp(ready_at(stamp(at)))}.")


def cmd_result(con, a):
    post = get_post(con, a.post)
    found = metrics(vars(a))
    at = when(a.at) if a.at else datetime.now()
    with con:
        save_result(con, post, found, at)
        if a.held_back:
            con.execute("UPDATE posts SET held_back=1 WHERE id=?", (a.post,))
    early = at < ready_at(post["posted_at"])
    print(f"Saved numbers for post {a.post}: {post['hook']}")
    if early:
        print("That's before 48 hours, so it's kept as an early look and not scored.")


def cmd_type(con, a):
    get_post(con, a.post)
    if not slug(a.hook_type):
        raise Problem("give a hook type")
    with con:
        con.execute("UPDATE posts SET hook_type=? WHERE id=?", (slug(a.hook_type), a.post))
    print(f"Post {a.post} is now {slug(a.hook_type)}.")


def cmd_due(con, a):
    now, rows = datetime.now(), []
    for p in scored_posts(con, a.business, a.platform):
        if p["views"] is None:
            ready = ready_at(p["posted_at"])
            rows.append((p["id"], "READY" if ready <= now else stamp(ready), p["platform"], p["hook"], p["notes"]))
    if not rows:
        return print("Nothing is waiting for numbers.")
    table(["Post", "Score from", "Platform", "Hook", "Notes"], rows)


def cmd_list(con, a):
    rows = [(p["id"], p["posted_at"][:10], p["platform"], p["hook"], p["hook_type"], show(p["views"]),
             show(p["skip_pct"], "%"), "held back" if p["held_back"] else "")
            for p in scored_posts(con, a.business, a.platform)]
    if not rows:
        return print("No posts yet.")
    table(["Post", "Date", "Platform", "Hook", "Type", "Views", "Skip", ""], rows)


def cmd_suggest(con, a):
    pairs = usable(scored_posts(con, a.business, a.platform), a.metric)
    if len(pairs) < 3:
        kinds = starter_types(con, slug(a.business), {k for k, _ in pairs} | {slug(t) for t in a.stop})
        print(f"Only {len(pairs)} scored posts, so there's nothing to learn from yet. Try one of each: "
              + ", ".join(kinds[:a.slots]))
        return
    estimates, new = fit(pairs, a.metric)
    stop = {slug(t) for t in a.stop}
    for kind in map(slug, a.also):
        estimates.setdefault(kind, new)
    estimates = {k: v for k, v in estimates.items() if k not in stop}
    if len(estimates) < 2:
        raise Problem("needs at least 2 hook types to choose between. Add one with --also")
    chance = chances(estimates)
    count = {k: sum(kind == k for kind, _ in pairs) for k in estimates}

    def readable(y):
        return f"{min(100, max(0, y)):.0f}%" if a.metric == "skip" else f"{max(0, math.exp(-y) - 1):,.0f}"

    print(f"{slug(a.business)} on {slug(a.platform)}, from {len(pairs)} scored posts\n")
    table(["Hook type", "Posts", "Expected " + a.metric, "Likely range", "Chance it's best"],
          [(k, count[k], readable(m), " to ".join(sorted((readable(m - 1.28 * s), readable(m + 1.28 * s)),
                                                       key=lambda t: float(t.strip("%").replace(",", "")))),
            f"{chance[k]:.0%}") for k, (m, s) in sorted(estimates.items(), key=lambda kv: -chance[kv[0]])])
    # One draw per slot: strong types get more slots, uncertain ones still get some.
    rng = random.Random(a.seed)
    slots = [min(sorted(estimates), key=lambda k: rng.gauss(*estimates[k])) for _ in range(a.slots)]
    print(f"\nNext {a.slots}: " + ", ".join(slots))
    if min(count.values()) < 4:
        print("Some types have under 4 posts. Treat this as what to try, not what works.")


def cmd_check(con, a):
    pairs = usable(scored_posts(con, a.business, a.platform), a.metric)
    miss, n = walk_forward(pairs, a.metric)
    if not n:
        raise Problem(f"only {len(pairs)} usable posts. It needs more than 3")
    unit = "points of skip rate" if a.metric == "skip" else "on a log scale, lower is better"
    print(f"Guessing each of {n} posts from the ones before it. Average miss, {unit}:\n")
    table(["Method", "Average miss"], [(k, f"{v:.2f}") for k, v in sorted(miss.items(), key=lambda kv: kv[1])])
    simple = min(miss["overall median"], miss["hook type median"])
    if n < MIN_CHECKS:
        print(f"\nToo early to judge the model. It needs {MIN_CHECKS} guesses and has {n}.")
    elif miss["model"] < simple:
        print("\nThe model is ahead of both simple methods so far.")
    else:
        print("\nThe model isn't beating a simple median. Use the median.")


def cmd_export(con, a):
    posts = [p for p in scored_posts(con, a.business, a.platform)
             if p["views"] is not None and p["skip_pct"] is not None and not p["held_back"]]
    if not posts:
        raise Problem("no scored posts with a skip rate to export")
    keys = ["test", "version", "views", "skip_pct", "length_s", "avg_watch_s", "saves", "sends", "comments"]
    with open(a.file, "w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(["post", *keys])
        out.writerows([p["hook"], *(p[k] for k in keys)] for p in posts)
    print(f"Wrote {len(posts)} posts to {a.file}")


# ---------- the run: nothing missed, nothing read twice ----------

def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:6]


def source_text(source):
    try:
        return Path(source["path"]).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as err:
        raise Problem(f"can't read source '{source['name']}': {err}")


def unread(source, text):
    """Everything the first time. After that, only the lines that changed, under their heading."""
    if source["read_text"] is None:
        return text
    old, new, out, last = source["read_text"].splitlines(), text.splitlines(), [], None
    for tag, a, b, c, d in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        heading = next((new[i] for i in range(min(c, len(new) - 1), -1, -1) if new[i].startswith("#")), None)
        if heading and heading != last:
            out.append(heading)
            last = heading
        out += ["- removed: " + x for x in old[a:b] if x.strip()] + ["+ now: " + x for x in new[c:d] if x.strip()]
    return "\n".join(out) or "Only blank lines changed."


def open_items(con, run):
    """Work out what's left from the data itself, so nothing depends on anyone's memory."""
    business, items = run["business"], []
    for s in con.execute("SELECT * FROM sources WHERE business=? ORDER BY id", (business,)):
        try:
            text = source_text(s)
        except Problem as err:
            items.append((f"read:{s['name']}", f"{err}"))
            continue
        if text != s["read_text"]:
            what = "new" if s["read_text"] is None else "changed"
            items.append((f"read:{s['name']}", f"{what}, run: source read {s['name']} --business {business}"))
    learned = {row["post_id"] for row in con.execute("SELECT post_id FROM lessons")}
    now = datetime.now()
    for p in scored_posts(con, business):
        name = f"{p['platform']}, {p['hook']}"
        if p["views"] is None:
            if ready_at(p["posted_at"]) <= now and not p["held_back"]:
                items.append((f"score:{p['id']}", name))
        elif p["id"] not in learned:
            items.append((f"learn:{p['id']}", name))
        if not p["hook_type"]:
            items.append((f"type:{p['id']}", f"{name}, set it with: type {p['id']} HOOK-TYPE"))
    for p in con.execute("SELECT * FROM posts WHERE business=? AND posted_at IS NULL ORDER BY id", (business,)):
        items.append((f"live:{p['id']}", f"picked but not marked as posted, {p['hook']}"))
    ideas = con.execute("SELECT i.id, p.id post FROM ideas i LEFT JOIN posts p ON p.idea_id=i.id "
                        "WHERE i.business=? ORDER BY i.id", (business,)).fetchall()
    items += [(f"pick:{i['id']}", "options saved but none picked") for i in ideas if i["post"] is None]
    made = sum(i["id"] > run["first_idea"] for i in ideas)
    if made < run["plan_target"]:
        items.append(("plan", f"{made} of {run['plan_target']} new posts planned"))
    best, need = winners(con, business), run["plan_target"] // 2
    built = con.execute("SELECT count(*) FROM posts WHERE business=? AND idea_id>? AND builds_on IS NOT NULL",
                        (business, run["first_idea"])).fetchone()[0]
    if best and built < need:
        items.append(("build", f"{built} of {need} new posts build on a winner, like post {best[0]['id']}, "
                               f"{best[0]['hook']}. Use: pick --builds-on ID --change WHAT"))
    goal, values = goal_of(con, business)
    if goal and (not values or datetime.now() - datetime.fromisoformat(values[0]["day"]) >= timedelta(days=7)):
        items.append(("goal", f"no number this week for {goal}"))
    return items


def current_run(con, business):
    run = con.execute("SELECT * FROM runs WHERE business=? AND finished_at IS NULL", (slug(business),)).fetchone()
    if not run:
        raise Problem(f"no run is open for {slug(business)}. Start one with: run start --business {slug(business)}")
    return run


def cmd_run(con, a):
    business = slug(a.business)
    if a.step == "start":
        if con.execute("SELECT 1 FROM runs WHERE business=? AND finished_at IS NULL", (business,)).fetchone():
            print("Picking up the run that's already open.\n")
        else:
            with con:
                first = con.execute("SELECT coalesce(max(id), 0) FROM ideas").fetchone()[0]
                con.execute("INSERT INTO runs (business, plan_target, started_at, first_idea) VALUES (?,?,?,?)",
                            (business, a.plan, stamp(datetime.now()), first))
    run = current_run(con, business)
    items = open_items(con, run)
    if a.step == "skip":
        if a.item not in dict(items):
            raise Problem(f"'{a.item}' isn't an open item. See: run status --business {business}")
        if not (a.why or "").strip():
            raise Problem("say why with --why, so the next run knows")
        with con:
            con.execute("INSERT OR REPLACE INTO skips VALUES (?,?,?)", (run["id"], a.item, a.why.strip()))
    skips = {s["item"]: s["why"] for s in con.execute("SELECT * FROM skips WHERE run_id=?", (run["id"],))}
    left = [i for i in items if i[0] not in skips]
    skipped = [(k, skips[k]) for k, _ in items if k in skips]
    if left:
        print(f"Run {run['id']}, {business}: {len(left)} left\n")
        table(["Item", "What"], left)
    if skipped:
        print("\nSkipped this time, and back on the next run:")
        table(["Item", "Why"], skipped)
    if a.step == "finish":
        if left:
            raise Problem(f"{len(left)} items are still open. Do them, or skip each one with a reason")
        with con:
            con.execute("UPDATE runs SET finished_at=? WHERE id=?", (stamp(datetime.now()), run["id"]))
        tidy(con, a.db, business)
        print(f"Run {run['id']} is finished. {len(skipped)} skipped.")
    elif not left:
        print(f"Run {run['id']}: nothing left. Close it with: run finish --business {business}")


def cmd_source(con, a):
    business = slug(a.business)
    if a.step == "list":
        rows = [(s["name"], "new" if s["read_text"] is None else "read", s["path"])
                for s in con.execute("SELECT * FROM sources WHERE business=? ORDER BY id", (business,))]
        return table(["Name", "Status", "File"], rows) if rows else print("No sources yet.")
    if not a.name:
        raise Problem("give the source a name")
    name = slug(a.name)
    if a.step == "add":
        if not a.path:
            raise Problem("give the file's path")
        path = str(Path(a.path).expanduser().resolve())
        size = len(source_text({"name": name, "path": path}))
        if size > MAX_SOURCE:
            raise Problem(f"that file is {size:,} characters and the limit is {MAX_SOURCE:,}. Save what's still true "
                          "with 'rule add', and leave the history out")
        with con:
            con.execute("INSERT INTO sources (business, name, path) VALUES (?,?,?) "
                        "ON CONFLICT (business, name) DO UPDATE SET path=excluded.path", (business, name, path))
        return print(f"Added {name}.")
    s = con.execute("SELECT * FROM sources WHERE business=? AND name=?", (business, name)).fetchone()
    if not s:
        raise Problem(f"there's no source '{name}'")
    text = source_text(s)
    if text == s["read_text"]:
        return print(f"{name} hasn't changed since it was last read. Nothing to read.")
    if s["reading_text"] != text:       # first look, or the file changed halfway through
        if a.code:
            print("The file changed while it was being read, so this starts again.\n")
            a.code = None
        with con:
            con.execute("UPDATE sources SET reading_text=?, part=0 WHERE id=?", (text, s["id"]))
        part = 0
    else:
        part = s["part"]
    body = unread(s, text)
    parts = [body[i:i + PART] for i in range(0, len(body), PART)] or [""]
    codes = [digest(f"{i}:{p}:{digest(text)}") for i, p in enumerate(parts)]
    if a.code:
        if a.code != codes[part]:
            raise Problem(f"that isn't the code at the end of part {part + 1}. Read the part again")
        part += 1
        with con:
            if part == len(parts):
                con.execute("UPDATE sources SET read_text=?, reading_text=NULL, part=0 WHERE id=?", (text, s["id"]))
            else:
                con.execute("UPDATE sources SET part=? WHERE id=?", (part, s["id"]))
        if part == len(parts):
            return print(f"{name} is fully read.")
    print(f"[{name}, part {part + 1} of {len(parts)}{'' if s['read_text'] is None else ', changes only'}]\n")
    print(parts[part])
    print(f"\n[end of part {part + 1}. Next: source read {name} --business {business} --code {codes[part]}]")


def cmd_lesson(con, a):
    post = next((p for p in scored_posts(con) if p["id"] == a.post), None)
    if not post or post["views"] is None:
        raise Problem(f"post {a.post} has no numbers from 48 hours on yet")
    if a.verdict in ("keep", "drop") and post["views"] < MIN_VIEWS:
        raise Problem(f"post {a.post} has under {MIN_VIEWS} views, so the verdict has to be 'unclear'")
    if len(a.why) > MAX_LINE:
        raise Problem(f"keep the lesson under {MAX_LINE} characters")
    with con:
        con.execute("INSERT OR REPLACE INTO lessons VALUES (?,?,?,?)",
                    (a.post, a.verdict, a.why, stamp(datetime.now())))
    print(f"Saved. Post {a.post}: {a.verdict}, {a.why}")


def standing(posts, kind, cutoffs=(40, 60)):
    """What the posts using a library item say about it, on one platform."""
    ok = [p for p in posts if p["views"] is not None and p["views"] >= MIN_VIEWS and not p["held_back"]]
    if not ok:
        return "idea", ""
    if kind == "hook":
        values, good, bad, unit = [p["skip_pct"] for p in ok], *cutoffs, "skip"
    elif kind in ("story", "script"):
        values = [100 - 100 * p["avg_watch_s"] / p["length_s"] if p["avg_watch_s"] is not None and p["length_s"]
                  else None for p in ok]
        good, bad, unit = 60.001, 75.001, "not watched"
    else:       # value and asks: their goal differs per post, so show the counts and let a person judge
        return f"used {len(ok)}x", ", ".join(f"{sum(p[k] or 0 for p in ok):.0f} {k}" for k in ("saves", "sends", "comments"))
    values = [v for v in values if v is not None]
    if not values:
        return "testing", f"{len(ok)} posts, no {unit} numbers"
    middle = statistics.median(values)
    fact = f"{middle:.0f}% {unit} over {len(values)}"
    if len(values) < PROVEN_POSTS:
        return "testing", fact
    return ("works" if middle < good else "weak" if middle >= bad else "mixed"), fact


def cmd_library(con, a):
    business = slug(a.business) or None
    if a.step == "add":
        if not a.kind or not (a.text or "").strip():
            raise Problem("give --kind and --text")
        text = " ".join(a.text.split())
        for old in con.execute("SELECT * FROM library WHERE kind=?", (a.kind,)):
            if old["business"] in (None, business) and \
                    difflib.SequenceMatcher(None, old["text"].lower(), text.lower()).ratio() > 0.9:
                raise Problem(f"that's nearly the same as item {old['id']}: {old['text']}")
        with con:
            item = con.execute("INSERT INTO library (business, kind, text, type, origin, created_at) VALUES (?,?,?,?,?,?)",
                               (business, a.kind, text, slug(a.type) or None, a.origin, stamp(datetime.now()))).lastrowid
        return print(f"Saved item {item}.")
    if not business:
        raise Problem("give --business, because results never mix between businesses")
    posts, rows = scored_posts(con, business), []
    for item in con.execute("SELECT * FROM library WHERE business IS NULL OR business=? ORDER BY kind, id", (business,)):
        if a.kind and item["kind"] != a.kind:
            continue
        ideas = {u["idea_id"] for u in con.execute("SELECT idea_id FROM uses WHERE item_id=?", (item["id"],))}
        mine = [p for p in posts if p["idea_id"] in ideas]
        for platform in sorted({p["platform"] for p in mine}) or [""]:
            state, fact = standing([p for p in mine if p["platform"] == platform], item["kind"],
                                   own_cutoffs([p for p in posts if p["platform"] == platform]))
            if not a.status or state == a.status:
                rows.append((item["id"], item["kind"], item["type"], item["text"][:60], platform, state, fact))
    table(["Item", "Kind", "Type", "Text", "Platform", "Status", "Proof"], rows) if rows else print("Nothing here yet.")


# ---------- the brief: small on purpose ----------

def unlearned(con, business):
    """Posts that are ready to score, or scored with no lesson, unless this run skipped them."""
    skips = {r["item"] for r in con.execute(
        "SELECT item FROM skips JOIN runs ON runs.id=run_id WHERE business=? AND finished_at IS NULL", (business,))}
    learned = {r["post_id"] for r in con.execute("SELECT post_id FROM lessons")}
    out = []
    for p in scored_posts(con, business):
        if p["views"] is None and not p["held_back"] and ready_at(p["posted_at"]) <= datetime.now():
            out.append(f"score:{p['id']}")
        elif p["views"] is not None and p["id"] not in learned:
            out.append(f"learn:{p['id']}")
    return [i for i in out if i not in skips]


def winners(con, business):
    """Posts marked keep, best skip rate first."""
    keep = {r["post_id"] for r in con.execute("SELECT post_id FROM lessons WHERE verdict='keep'")}
    found = [p for p in scored_posts(con, business) if p["id"] in keep]
    return sorted(found, key=lambda p: (p["skip_pct"] is None, p["skip_pct"] or 0))


def open_tests(con, business):
    return [r["test"] for r in con.execute(
        "SELECT DISTINCT test FROM posts WHERE business=? AND test IS NOT NULL AND NOT held_back "
        "AND id NOT IN (SELECT post_id FROM lessons) ORDER BY test", (business,))]


def goal_of(con, business):
    row = con.execute("SELECT name FROM goals WHERE business=?", (business,)).fetchone()
    return row and row["name"], con.execute(
        "SELECT * FROM goal_values WHERE business=? ORDER BY day DESC LIMIT 2", (business,)).fetchall()


def rules_of(con, business):
    return con.execute("SELECT * FROM rules WHERE business=? AND retired_at IS NULL ORDER BY id", (business,)).fetchall()


def check_rules(con, business, text):
    for rule in rules_of(con, slug(business)):
        for word in filter(None, (w.strip() for w in (rule["ban"] or "").split(","))):
            if re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.I):
                raise Problem(f"'{text}' breaks rule {rule['id']}: {rule['text']}")


def own_cutoffs(posts):
    """Good and bad skip rates. Starts at 40 and 60, then moves to this account's own best and worst third."""
    skips = [p["skip_pct"] for p in posts
             if p["skip_pct"] is not None and p["views"] >= MIN_VIEWS and not p["held_back"]]
    return tuple(statistics.quantiles(skips, n=3)) if len(skips) >= OWN_CUTOFFS else (40, 60)


def starter_types(con, business, leave_out=()):
    rows = con.execute("SELECT type FROM library WHERE kind='hook' AND type IS NOT NULL "
                       "AND (business IS NULL OR business=?) ORDER BY id", (business,))
    return [k for k in dict.fromkeys(r["type"] for r in rows) if k not in leave_out]


def short(text, size=90):
    text = " ".join(str(text).split())
    return text if len(text) <= size else text[:size - 1] + "…"


def cmd_brief(con, a):
    business = slug(a.business)
    posts, out = scored_posts(con, business), [f"# {business}"]
    goal, values = goal_of(con, business)
    if not goal:
        out.append("Goal: not set. Set it with: setup --business NAME --goal WHAT")
    else:
        now = f"{values[0]['value']:,.0f} on {values[0]['day']}" if values else "no number yet"
        out.append(f"Goal: {short(goal, 50)}, {now}"
                   + (f", was {values[1]['value']:,.0f} on {values[1]['day']}" if len(values) > 1 else ""))
    waiting, tests = unlearned(con, business), open_tests(con, business)
    out.append(f"Do first ({len(waiting)}): {short(', '.join(waiting), 120)}" if waiting else "Nothing is waiting to be scored.")
    out.append(f"Open tests, {len(tests)} of {MAX_TESTS}: {short(', '.join(tests) or 'none', 120)}")
    out += ["", "Rules"] + ([f"- {r['text']}" for r in rules_of(con, business)] or ["- none saved"])
    learned = {r["post_id"]: r for r in con.execute("SELECT * FROM lessons")}
    platforms = [k for k, _ in Counter(p["platform"] for p in posts).most_common()]
    if len(platforms) > 3:
        out.append(f"Showing the 3 busiest of {len(platforms)} platforms. For the rest: list --platform NAME")
    for platform in platforms[:3]:
        mine = [p for p in posts if p["platform"] == platform]
        cut = own_cutoffs(mine)
        done = [p for p in mine if p["views"] is not None]
        out += ["", f"{platform}: {len(done)} scored of {len(mine)}. Good is under {cut[0]:.0f}% skip, bad is {cut[1]:.0f}% or more"]
        kinds = {}
        for p in done:
            if p["hook_type"] and p["skip_pct"] is not None and p["views"] >= MIN_VIEWS and not p["held_back"]:
                kinds.setdefault(p["hook_type"], []).append(p)
        ranked = sorted(kinds.items(), key=lambda kv: statistics.median(p["skip_pct"] for p in kv[1]))
        shown = ranked if len(ranked) <= 5 else ranked[:3] + ranked[-2:]
        out += [f"- {short(k, 40)}: {' '.join(standing(v, 'hook', cut)[::-1])}" for k, v in shown]
        for verdict in ("keep", "drop"):
            last = [p for p in done if p["id"] in learned and learned[p["id"]]["verdict"] == verdict][-2:]
            out += [f"- {verdict} (post {p['id']}): {short(learned[p['id']]['why'])}" for p in last]
    text = "\n".join(out)
    print(text if len(text) <= MAX_BRIEF else text[:MAX_BRIEF - 30].rsplit("\n", 1)[0] + "\n(cut to fit)")


def cmd_setup(con, a):
    business = slug(a.business)
    if not business:
        raise Problem("give the business a name")
    with con:
        if not con.execute("SELECT 1 FROM library LIMIT 1").fetchone():
            with open(STARTER, newline="", encoding="utf-8") as f:
                con.executemany("INSERT INTO library (kind, type, text, origin, created_at) VALUES (?,?,?,'starter',?)",
                                [(r["kind"], r["type"] or None, r["text"], stamp(datetime.now())) for r in csv.DictReader(f)])
        if a.goal:
            old = con.execute("SELECT name FROM goals WHERE business=?", (business,)).fetchone()
            if old and old["name"] != a.goal:
                con.execute("DELETE FROM goal_values WHERE business=?", (business,))
            con.execute("INSERT OR REPLACE INTO goals VALUES (?,?)", (business, a.goal))
    print(f"{business} is ready. Next: brief --business {business}")


def cmd_goal(con, a):
    business, day = slug(a.business), (when(a.at) if a.at else datetime.now()).date().isoformat()
    name, _ = goal_of(con, business)
    if not name:
        raise Problem(f"set the goal first: setup --business {business} --goal WHAT")
    with con:
        con.execute("INSERT OR REPLACE INTO goal_values VALUES (?,?,?)", (business, day, number(a.value, "value")))
    print(f"Saved {name}: {a.value} on {day}.")


def cmd_rule(con, a):
    business, now = slug(a.business), stamp(datetime.now())
    live = rules_of(con, business)
    if a.step == "list":
        return table(["Rule", "Text", "Blocks"], [(r["id"], r["text"], r["ban"]) for r in live]) if live else print("No rules yet.")
    if a.step in ("replace", "drop") and a.id not in [r["id"] for r in live]:
        raise Problem(f"there's no current rule {a.id} for {business}")
    text = " ".join((a.text or "").split())
    if a.step != "drop" and not 0 < len(text) <= MAX_LINE:
        raise Problem(f"give --text, up to {MAX_LINE} characters")
    if a.step == "add" and len(live) >= MAX_RULES:
        raise Problem(f"{business} already has {MAX_RULES} rules. Replace or drop one")
    with con:
        if a.step != "add":
            con.execute("UPDATE rules SET retired_at=? WHERE id=?", (now, a.id))
        if a.step != "drop":
            ban = a.ban if a.ban is not None or a.step == "add" else next(r["ban"] for r in live if r["id"] == a.id)
            new = con.execute("INSERT INTO rules (business, text, ban, created_at) VALUES (?,?,?,?)",
                              (business, text, ban, now)).lastrowid
    print(f"Dropped rule {a.id}." if a.step == "drop" else f"Saved rule {new}.")


def tidy(con, path, business):
    """After a run: back up, then clear what no later step uses. Posts, scored numbers and lessons stay."""
    with sqlite3.connect(f"{path}.backup") as copy:
        con.backup(copy)
    copy.close()
    ideas = "(SELECT idea_id FROM posts JOIN lessons ON post_id=posts.id WHERE business=? AND idea_id IS NOT NULL)"
    with con:
        gone = con.execute(f"DELETE FROM options WHERE picked=0 AND idea_id IN {ideas}", (business,)).rowcount
        for p in con.execute("SELECT * FROM posts WHERE business=? AND id IN (SELECT post_id FROM lessons)",
                             (business,)).fetchall():
            gone += con.execute("DELETE FROM results WHERE post_id=? AND measured_at<?",
                                (p["id"], stamp(ready_at(p["posted_at"])))).rowcount
        gone += con.execute("DELETE FROM skips WHERE run_id IN (SELECT id FROM runs WHERE business=? "
                            "AND finished_at IS NOT NULL)", (business,)).rowcount
    if gone:
        print(f"Cleared {gone} leftovers. The last copy is in {path}.backup")


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--db", default=DB, help="database file (default: ~/.keepdrop/keepdrop.db)")
    sub = p.add_subparsers(dest="command", required=True, metavar="COMMAND")

    def add(name, run, scope=None):
        s = sub.add_parser(name)
        s.set_defaults(run=run)
        if scope is not None:
            s.add_argument("--business", required=scope)
            s.add_argument("--platform", required=scope)
        return s

    s = add("setup", cmd_setup)
    s.add_argument("--business", required=True)
    s.add_argument("--goal", help="the number that matters, and not views")
    s = add("brief", cmd_brief)
    s.add_argument("--business", required=True)
    s = add("goal", cmd_goal)
    s.add_argument("value")
    s.add_argument("--business", required=True)
    s.add_argument("--at", help="the day you read it (default: today)")
    s = add("rule", cmd_rule)
    s.add_argument("step", choices=["add", "replace", "drop", "list"])
    s.add_argument("id", type=int, nargs="?")
    s.add_argument("--business", required=True)
    s.add_argument("--text")
    s.add_argument("--ban", help="words that block a hook, with commas between them")
    s = add("import", cmd_import)
    s.add_argument("file")
    s.add_argument("--business", help="for a CSV with no business column, like posts-template.csv")
    s = add("run", cmd_run)
    s.add_argument("step", choices=["start", "status", "skip", "finish"])
    s.add_argument("item", nargs="?")
    s.add_argument("--business", required=True)
    s.add_argument("--plan", type=int, default=0, help="how many new posts this run should plan")
    s.add_argument("--why")
    s = add("source", cmd_source)
    s.add_argument("step", choices=["add", "read", "list"])
    s.add_argument("name", nargs="?")
    s.add_argument("path", nargs="?")
    s.add_argument("--business", required=True)
    s.add_argument("--code", help="the code at the end of the part you just read")
    s = add("lesson", cmd_lesson)
    s.add_argument("post", type=int)
    s.add_argument("verdict", choices=["keep", "change", "drop", "unclear"])
    s.add_argument("why")
    s = add("library", cmd_library)
    s.add_argument("step", choices=["add", "list"])
    s.add_argument("--business", help="leave out when adding something any business can use")
    s.add_argument("--kind", choices=KINDS)
    s.add_argument("--status", choices=["idea", "testing", "works", "mixed", "weak"])
    for flag in ("--text", "--type", "--origin"):
        s.add_argument(flag)
    s = add("plan", cmd_plan, True)
    s.add_argument("--topic", required=True)
    s.add_argument("--option", action="append", required=True, help="'hook type: hook', once per option")
    s.add_argument("--use", type=int, action="append", default=[], help="library item this post uses")
    s = add("pick", cmd_pick)
    s.add_argument("idea", type=int)
    s.add_argument("number", type=int)
    for flag in ("--final", "--why", "--test", "--version"):
        s.add_argument(flag)
    s.add_argument("--builds-on", type=int, help="the winning post this one copies")
    s.add_argument("--change", help="the one thing that's different")
    s = add("posted", cmd_posted)
    s.add_argument("post", type=int)
    s.add_argument("--at", help="when it went up (default: now)")
    s = add("result", cmd_result)
    s.add_argument("post", type=int)
    s.add_argument("--views", required=True)
    for flag in ("--skip-pct", "--hold-pct", "--avg-watch-s", "--saves", "--sends", "--comments"):
        s.add_argument(flag)
    s.add_argument("--at", help="when you read the numbers (default: now)")
    s.add_argument("--held-back", action="store_true", help="the platform limited it, so don't learn from it")
    s = add("type", cmd_type)
    s.add_argument("post", type=int)
    s.add_argument("hook_type")
    add("due", cmd_due, False)
    add("list", cmd_list, False)
    s = add("suggest", cmd_suggest, True)
    s.add_argument("--metric", choices=PRIOR, default="skip")
    s.add_argument("--slots", type=int, default=4)
    s.add_argument("--stop", action="append", default=[], help="hook type to leave out")
    s.add_argument("--also", action="append", default=[], help="untried hook type to consider")
    s.add_argument("--seed", type=int, help="repeat the same picks")
    s = add("check", cmd_check, True)
    s.add_argument("--metric", choices=PRIOR, default="skip")
    add("export", cmd_export, True).add_argument("file")
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    con = None
    try:
        con = connect(a.db)
        a.run(con, a)
    except (Problem, OSError, UnicodeDecodeError, sqlite3.Error) as err:
        print(f"Couldn't do that: {err}", file=sys.stderr)
        return 1
    finally:
        if con:
            con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
