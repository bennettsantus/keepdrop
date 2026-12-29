import contextlib
import csv
import io
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills/keepdrop/scripts"))
import keepdrop  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.db = self.dir / "t.db"

    def run_cmd(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = keepdrop.main(["--db", str(self.db), *map(str, args)])
        return code, out.getvalue() + err.getvalue()

    def write(self, *rows):
        path = self.dir / "in.csv"
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, keepdrop.COLUMNS)
            w.writeheader()
            w.writerows({"business": "B", "platform": "Instagram", "posted_at": "2026-01-01 12:00",
                         "hook": "Hook", **r} for r in rows)
        return path

    def posts(self, **scope):
        con = keepdrop.connect(self.db)
        self.addCleanup(con.close)
        return keepdrop.scored_posts(con, **scope)


class Storage(Base):
    def test_import_twice_adds_nothing_and_blank_keeps_old_value(self):
        self.run_cmd("import", self.write({"hook_type": "Quote", "look": "pixel"}))
        code, out = self.run_cmd("import", self.write({"look": ""}))
        self.assertEqual((code, len(self.posts())), (0, 1))
        self.assertIn("0 posts added, 1 updated", out)
        self.assertEqual((self.posts()[0]["look"], self.posts()[0]["hook_type"]), ("pixel", "quote"))

    def test_bad_line_imports_nothing(self):
        code, out = self.run_cmd("import", self.write(
            {"hook": "Good"}, {"hook": "Bad", "views": 100, "skip_pct": 140, "measured_at": "2026-01-03 12:00"}))
        self.assertEqual((code, self.posts()), (1, []))
        self.assertIn("line 3", out)

    def test_hold_becomes_skip(self):
        self.run_cmd("import", self.write({"views": 90, "hold_pct": "62%", "measured_at": "2026-01-03 12:00"}))
        self.assertEqual(self.posts()[0]["skip_pct"], 38)

    def test_uses_first_numbers_from_48_hours(self):
        for at, views in (("2026-01-02 12:00", 10), ("2026-01-03 12:00", 100), ("2026-01-20 12:00", 900)):
            self.run_cmd("import", self.write({"views": views, "measured_at": at}))
        self.assertEqual(self.posts()[0]["views"], 100)

    def test_date_only_post_counts_two_days_later(self):
        self.run_cmd("import", self.write({"posted_at": "2026-01-01", "views": 80, "measured_at": "2026-01-03"}))
        self.assertEqual(self.posts()[0]["views"], 80)

    def test_date_only_numbers_can_be_read_that_same_morning(self):
        self.run_cmd("import", self.write({"posted_at": "2026-01-01", "views": 80, "measured_at": "2026-01-03 09:00"}))
        self.assertEqual(self.posts()[0]["views"], 80)

    def test_date_only_result_is_not_called_early(self):
        self.run_cmd("import", self.write({"posted_at": "2026-01-01"}))
        self.assertNotIn("early", self.run_cmd("result", 1, "--views", 80, "--at", "2026-01-03 09:00")[1])

    def test_businesses_and_platforms_stay_apart(self):
        self.run_cmd("import", self.write({}, {"business": "C"}, {"platform": "TikTok"}))
        self.assertEqual(len(self.posts(business="b", platform="instagram")), 1)

    def test_plan_pick_post_score(self):
        self.run_cmd("plan", "--business", "B", "--platform", "TikTok", "--topic", "salt",
                     "--option", "quote: I never salt", "--option", "something happened: You forgot: the salt")
        self.run_cmd("pick", 1, 2, "--final", "You forgot the salt", "--why", "shorter")
        self.assertEqual(self.run_cmd("result", 1, "--views", 5)[0], 1)
        self.run_cmd("posted", 1, "--at", "2026-01-01 12:00")
        self.assertIn("READY", self.run_cmd("due")[1])
        self.assertIn("early look", self.run_cmd("result", 1, "--views", 5, "--at", "2026-01-02 12:00")[1])
        self.run_cmd("result", 1, "--views", 70, "--skip-pct", 44, "--at", "2026-01-03 12:00")
        post = self.posts()[0]
        self.assertEqual((post["hook"], post["hook_type"], post["views"]), ("You forgot the salt", "something-happened", 70))
        con = keepdrop.connect(self.db)
        self.addCleanup(con.close)
        self.assertEqual([r["hook"] for r in con.execute("SELECT hook FROM options ORDER BY n")],
                         ["I never salt", "You forgot: the salt"])
        self.assertEqual(self.run_cmd("pick", 1, 1)[0], 1)


class Model(Base):
    def test_ignores_small_held_back_and_untyped_posts(self):
        base = {"hook_type": "a", "views": 100, "skip_pct": 40, "held_back": 0}
        posts = [base, {**base, "views": 49}, {**base, "held_back": 1}, {**base, "hook_type": None},
                 {**base, "skip_pct": None}]
        self.assertEqual(keepdrop.usable(posts, "skip"), [("a", 40)])

    def test_one_lucky_post_is_pulled_to_the_middle(self):
        pairs = [("lucky", 20)] + [("steady", 50), ("steady", 48), ("steady", 52)] * 3
        estimates, _ = keepdrop.fit(pairs, "skip")
        self.assertGreater(estimates["lucky"][0], 25)
        self.assertGreater(estimates["lucky"][1], estimates["steady"][1])

    def test_finds_a_real_gap_and_stays_unsure_without_one(self):
        rng = random.Random(1)
        real = [(k, rng.gauss(m, 12)) for _ in range(15) for k, m in (("good", 40), ("bad", 65))]
        self.assertGreater(keepdrop.chances(keepdrop.fit(real, "skip")[0])["good"], 0.95)
        same = [("a", 50), ("b", 52), ("a", 60), ("b", 57), ("a", 45), ("b", 47)]
        self.assertLess(max(keepdrop.chances(keepdrop.fit(same, "skip")[0]).values()), 0.75)

    def test_more_views_is_better(self):
        pairs = keepdrop.usable([{"hook_type": k, "views": v, "skip_pct": None, "held_back": 0}
                             for k, v in [("a", 1000), ("b", 90)] * 5], "views")
        self.assertGreater(keepdrop.chances(keepdrop.fit(pairs, "views")[0])["a"], 0.9)

    def test_picking_beats_choosing_at_random(self):
        """Simulated account: 4 types, real spread between posts, 40 posts, 60 runs."""
        truth = {"a": 45, "b": 55, "c": 60, "d": 65}
        picked = []
        for seed in range(60):
            rng = random.Random(seed)
            pairs = [(k, rng.gauss(m, 13)) for k, m in truth.items()]
            for _ in range(36):
                estimates, _new = keepdrop.fit(pairs, "skip")
                kind = min(sorted(estimates), key=lambda k: rng.gauss(*estimates[k]))
                pairs.append((kind, rng.gauss(truth[kind], 13)))
                picked.append(truth[kind])
        self.assertLess(sum(picked) / len(picked), 53)  # random would average 56.25

    def test_check_never_sees_the_future(self):
        pairs = [("a", 50), ("a", 50), ("a", 50), ("a", 50), ("a", 90)]
        miss, n = keepdrop.walk_forward(pairs, "skip")
        self.assertEqual(n, 2)
        self.assertAlmostEqual(miss["hook type median"], 20)


class Run(Base):
    B = ("--business", "B")

    def seed(self):
        self.notes = self.dir / "board.md"
        self.notes.write_text("# Build on\n" + "line of notes\n" * 1000 + "# Stop\nLAST LINE\n")
        self.run_cmd("source", "add", "board", self.notes, *self.B)

    def read_all(self):
        seen, args = "", []
        for _ in range(20):
            out = self.run_cmd("source", "read", "board", *self.B, *args)[1]
            seen += out
            if "--code" not in out:
                return seen
            args = ["--code", out.rsplit("--code ", 1)[1].split("]")[0]]
        self.fail("never finished reading")

    def test_cannot_finish_with_gaps(self):
        self.seed()
        self.run_cmd("import", self.write({"hook_type": "quote"}))
        self.assertIn("2 left", self.run_cmd("run", "start", *self.B)[1])
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 1)
        self.assertIn("LAST LINE", self.read_all())
        self.run_cmd("result", 1, "--views", 90, "--skip-pct", 70)
        self.assertIn("learn:1", self.run_cmd("run", "status", *self.B)[1])
        self.run_cmd("lesson", 1, "drop", "quote hook")
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 0)

    def test_partial_or_guessed_read_does_not_count(self):
        self.seed()
        self.run_cmd("source", "read", "board", *self.B)
        self.assertEqual(self.run_cmd("source", "read", "board", *self.B, "--code", "abc123")[0], 1)
        self.assertIn("read:board", self.run_cmd("run", "start", *self.B)[1])

    def test_second_read_shows_only_changes(self):
        self.seed()
        self.read_all()
        self.assertIn("Nothing to read", self.run_cmd("source", "read", "board", *self.B)[1])
        self.notes.write_text(self.notes.read_text().replace("LAST LINE", "NEW RULE"))
        out = self.read_all()
        self.assertIn("+ now: NEW RULE", out)
        self.assertIn("# Stop", out)
        self.assertNotIn("line of notes", out)

    def test_change_halfway_starts_again(self):
        self.seed()
        out = self.run_cmd("source", "read", "board", *self.B)[1]
        code = out.rsplit("--code ", 1)[1].split("]")[0]
        self.notes.write_text("# Fresh\nshort\n")
        out = self.run_cmd("source", "read", "board", *self.B, "--code", code)[1]
        self.assertIn("starts again", out)
        self.assertIn("part 1 of 1", out)

    def test_missing_file_is_a_gap_not_a_pass(self):
        self.seed()
        self.read_all()
        self.notes.unlink()
        self.assertIn("read:board", self.run_cmd("run", "start", *self.B)[1])
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 1)

    def test_missing_hook_type_can_be_set(self):
        self.run_cmd("import", self.write({"posted_at": "2099-01-01"}))
        self.assertIn("type:1", self.run_cmd("run", "start", *self.B)[1])
        self.run_cmd("type", 1, "Wrong belief")
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 0)

    def test_skip_needs_a_reason_and_comes_back(self):
        self.seed()
        self.run_cmd("run", "start", *self.B)
        self.assertEqual(self.run_cmd("run", "skip", "read:board", *self.B)[0], 1)
        self.run_cmd("run", "skip", "read:board", *self.B, "--why", "offline")
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 0)
        self.assertIn("read:board", self.run_cmd("run", "start", *self.B)[1])

    def test_planning_target_and_loose_ends(self):
        self.run_cmd("run", "start", *self.B, "--plan", 1)
        self.assertIn("0 of 1", self.run_cmd("run", "status", *self.B)[1])
        self.run_cmd("plan", *self.B, "--platform", "x", "--topic", "t", "--option", "a: one", "--option", "b: two")
        self.assertIn("pick:1", self.run_cmd("run", "status", *self.B)[1])
        self.run_cmd("pick", 1, 1)
        self.assertIn("live:1", self.run_cmd("run", "status", *self.B)[1])

    def test_small_posts_get_no_verdict(self):
        self.run_cmd("import", self.write({"views": 20, "skip_pct": 10, "measured_at": "2026-01-03 12:00"}))
        self.assertEqual(self.run_cmd("lesson", 1, "keep", "great")[0], 1)
        self.assertEqual(self.run_cmd("lesson", 1, "unclear", "20 views")[0], 0)


class Library(Base):
    def test_near_copies_are_refused(self):
        self.run_cmd("library", "add", "--kind", "hook", "--text", "You stopped ___. Here's what changed.")
        self.assertEqual(self.run_cmd("library", "add", "--kind", "hook", "--text", "You stopped ____. Here's what changed")[0], 1)

    def test_four_good_posts_make_it_work(self):
        self.run_cmd("library", "add", "--kind", "hook", "--text", "You stopped ___.")
        for i in range(1, 5):
            self.run_cmd("plan", "--business", "B", "--platform", "ig", "--topic", "t", "--use", 1,
                         "--option", f"a: hook {i}", "--option", "b: other")
            self.run_cmd("pick", i, 1)
            self.run_cmd("posted", i, "--at", f"2026-01-0{i} 12:00")
            self.run_cmd("result", i, "--views", 100, "--skip-pct", 30 + i, "--at", f"2026-01-0{i + 2} 12:00")
            self.run_cmd("lesson", i, "keep", "held")
            out = self.run_cmd("library", "list", "--business", "B")[1]
            self.assertIn("works" if i == 4 else "testing", out)
        self.assertIn("idea", self.run_cmd("library", "list", "--business", "other")[1])


class Memory(Base):
    B = ("--business", "B")

    def won(self):
        self.run_cmd("import", self.write({"hook_type": "a", "views": 100, "skip_pct": 30, "measured_at": "2026-01-03 12:00"}))
        self.run_cmd("lesson", 1, "keep", "moving first frame")

    def plan(self, hook="one"):
        return self.run_cmd("plan", *self.B, "--platform", "instagram", "--topic", "t",
                            "--option", f"a: {hook}", "--option", "b: two")

    def test_brief_stays_small_with_a_thousand_posts(self):
        self.run_cmd("setup", *self.B, "--goal", "orders")
        for i in range(12):
            self.run_cmd("rule", "add", *self.B, "--text", "r" * 140)
        self.run_cmd("import", self.write(*({
            "hook": f"Hook {i}", "platform": f"p{i % 6}", "hook_type": f"type {i % 40}", "test": f"test {i}", "views": 100,
            "skip_pct": i % 100, "measured_at": "2026-01-03 12:00"} for i in range(1000))))
        for i in range(1, 60):
            self.run_cmd("lesson", i, "keep" if i % 2 else "drop", "w" * 140)
        code, out = self.run_cmd("brief", *self.B)
        self.assertEqual(code, 0)
        self.assertLessEqual(len(out), keepdrop.MAX_BRIEF + 1)
        self.assertIn("Do first", out)

    def test_new_business_gets_a_starting_point(self):
        self.run_cmd("setup", *self.B)
        self.run_cmd("setup", "--business", "C")
        code, out = self.run_cmd("suggest", *self.B, "--platform", "instagram")
        self.assertEqual(code, 0)
        self.assertIn("something-happened", out)
        con = keepdrop.connect(self.db)
        self.addCleanup(con.close)
        with open(keepdrop.STARTER, newline="") as f:
            self.assertEqual(con.execute("SELECT count(*) FROM library").fetchone()[0], len(list(csv.DictReader(f))))

    def test_cutoffs_become_the_accounts_own(self):
        post = {"views": 100, "held_back": 0}
        self.assertEqual(keepdrop.own_cutoffs([{**post, "skip_pct": 70}] * 11), (40, 60))
        good, bad = keepdrop.own_cutoffs([{**post, "skip_pct": 60 + i} for i in range(12)])
        self.assertTrue(60 < good < bad < 72)

    def test_no_new_plans_until_old_posts_are_learned_from(self):
        self.run_cmd("import", self.write({"hook_type": "a"}))
        self.assertIn("score:1", self.plan()[1])
        self.run_cmd("result", 1, "--views", 100, "--skip-pct", 30)
        self.assertIn("learn:1", self.plan()[1])
        self.run_cmd("lesson", 1, "keep", "moving first frame")
        self.assertEqual(self.plan()[0], 0)

    def test_half_the_new_posts_must_build_on_a_winner(self):
        self.won()
        self.assertIn("0 of 1", self.run_cmd("run", "start", *self.B, "--plan", 2)[1])
        self.plan()
        self.assertEqual(self.run_cmd("pick", 1, 1, "--builds-on", 1)[0], 1)
        self.assertEqual(self.run_cmd("pick", 1, 1, "--builds-on", 9, "--change", "topic")[0], 1)
        self.assertEqual(self.run_cmd("pick", 1, 1, "--builds-on", 1, "--change", "topic")[0], 0)
        self.assertNotIn("build on a winner", self.run_cmd("run", "status", *self.B)[1])

    def test_a_fourth_test_is_refused(self):
        for i in range(1, 5):
            self.plan(f"hook {i}")
            code = self.run_cmd("pick", i, 1, "--test", f"T{i}", "--change", "hook")[0]
            self.assertEqual(code, int(i == 4))
        self.assertEqual(self.run_cmd("pick", 4, 1, "--test", "T1", "--change", "hook")[0], 0)

    def test_rules_block_hooks_and_old_ones_disappear(self):
        self.run_cmd("rule", "add", *self.B, "--text", "Say cheap", "--ban", "cheap, free")
        self.assertIn("breaks rule 1", self.plan("A CHEAP loaf")[1])
        self.assertEqual(self.plan("Freedom loaf")[0], 0)
        self.assertEqual(self.run_cmd("pick", 1, 1, "--final", "It's free")[0], 1)
        self.run_cmd("rule", "replace", 1, *self.B, "--text", "Never say cheap")
        out = self.run_cmd("brief", *self.B)[1]
        self.assertIn("Never say cheap", out)
        self.assertNotIn("- Say cheap", out)
        self.assertEqual(self.plan("cheap again")[0], 1)

    def test_goal_is_asked_for_once_a_week(self):
        self.run_cmd("setup", *self.B, "--goal", "orders")
        self.assertIn("goal", self.run_cmd("run", "start", *self.B)[1])
        self.run_cmd("goal", 13, *self.B, "--at", "2026-01-01")
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 1)
        self.run_cmd("goal", 5, *self.B)
        self.assertEqual(self.run_cmd("run", "finish", *self.B)[0], 0)
        self.assertIn("was 13", self.run_cmd("brief", *self.B)[1])

    def test_finishing_clears_leftovers_and_keeps_what_was_learned(self):
        self.plan()
        self.run_cmd("pick", 1, 1)
        self.run_cmd("posted", 1, "--at", "2026-01-01 12:00")
        self.run_cmd("result", 1, "--views", 5, "--at", "2026-01-02 12:00")
        self.run_cmd("result", 1, "--views", 100, "--skip-pct", 30, "--at", "2026-01-03 12:00")
        self.run_cmd("lesson", 1, "keep", "why")
        self.run_cmd("run", "start", *self.B)
        code, out = self.run_cmd("run", "finish", *self.B)
        self.assertEqual(code, 0, out)
        self.assertIn("Cleared 2", out)
        self.assertEqual((self.posts()[0]["views"], self.posts()[0]["hook"]), (100, "one"))
        con = keepdrop.connect(f"{self.db}.backup")
        self.addCleanup(con.close)
        self.assertEqual(con.execute("SELECT count(*) FROM options").fetchone()[0], 2)

    def test_a_huge_playbook_is_refused(self):
        path = self.dir / "big.md"
        path.write_text("x" * 250000)
        self.assertIn("250,000", self.run_cmd("source", "add", "big", path, *self.B)[1])


class Template(Base):
    def test_reads_the_template(self):
        path = self.dir / "t.csv"
        path.write_text("date,platform,post,hook_text,hook_type,voice,hours_live,views,skip_pct\n"
                        "2026-01-05,instagram,Example,You killed your starter,something happened,yes,48,420,34\n")
        self.assertEqual(self.run_cmd("import", path)[0], 1)
        self.assertEqual(self.run_cmd("import", path, "--business", "B")[0], 0)
        post = self.posts()[0]
        self.assertEqual((post["views"], post["hook_type"], post["extra"]), (420, "something-happened", '{"voice": "yes"}'))


class Example(Base):
    def test_example_runs_end_to_end(self):
        scope = ("--business", "Example Bakery", "--platform", "Instagram")
        self.assertIn("8 posts added", self.run_cmd("import", ROOT / "tests/history.csv")[1])
        code, out = self.run_cmd("suggest", *scope, "--stop", "quote", "--also", "twist", "--seed", 1)
        self.assertEqual(code, 0, out)
        self.assertNotIn("quote", out)
        self.assertIn("twist", out)
        self.assertIn("Too early", self.run_cmd("check", *scope)[1])
        self.assertEqual(self.run_cmd("export", *scope, self.dir / "o.csv")[0], 0)


if __name__ == "__main__":
    unittest.main()
