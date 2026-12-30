from datetime import datetime
import json
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
from bbs_watch import SYNCHRONET, decide, holidays, problems, synchronet, trade_wars, updates

UP = "active\n0.0.0.0:2222\n0.0.0.0:80\n[::]:1123\n127.0.0.1:23\n"


class WatchTests(unittest.TestCase):
    def test_finds_what_is_down(self):
        self.assertEqual(problems(UP), [])
        self.assertEqual(problems(UP.replace("0.0.0.0:2222\n", "")), ["Nobody can reach SSH."])
        self.assertEqual(problems(UP.replace("active", "reloading")), [])
        self.assertEqual(problems("inactive\n"), ["The BBS isn't running."])

    def test_tells_once_and_only_after_two_checks(self):
        state = {}
        seen = [len(decide(state, wrong, None)) for wrong in (["x"], [], ["x"], ["x"], ["x"], [], [])]
        self.assertEqual(seen, [0, 0, 0, 1, 0, 1, 0])

    def test_counts_only_what_is_new(self):
        state, news = {}, {"member": 9, "boards": {"general": 4}, "members": 5, "posts": 4}
        self.assertEqual(decide(state, [], news), [])  # The first look sets the starting point.
        self.assertEqual(state["member"], 9)
        self.assertEqual(decide(state, [], {**news, "members": 0, "posts": 0}), [])
        (_, text, _), = decide(state, [], {**news, "members": 1, "posts": 2})
        self.assertTrue(text.startswith("1 new member and 2 new posts."))

    def test_tells_about_shared_files_once(self):
        state, news = {}, {"member": 9, "boards": {}, "members": 0, "posts": 0, "waiting": 1, "shared": 100}
        (_, text, _), = decide(state, [], news)
        self.assertTrue(text.startswith("1 shared file is waiting"))
        self.assertEqual(decide(state, [], news), [])
        (_, text, _), = decide(state, [], {**news, "waiting": 2, "shared": 200})
        self.assertTrue(text.startswith("2 shared files are waiting"))
        self.assertEqual(decide(state, [], {**news, "waiting": 0, "shared": 0}), [])

    def test_tells_about_new_versions(self):
        state = {}
        programs = [["a/golf", "v1"], ["b/node", "v24.1", "v24."], ["c/gone", "v1"], ["d/bbs", "cc68fc5", "daily"],
                    ["dosemu2", "2", "2"]]

        def message(day, golf, count):
            def newest(repo, line):
                if repo == "c/gone":
                    raise OSError("404")
                return golf if repo == "a/golf" else line + "1"
            found = updates(state, programs, day * 86400, newest, lambda *_: count)
            return [line.split(" ", 2)[:2] for _, text, _ in found for line in text.splitlines()]

        self.assertEqual(message(1, "v1", 0), [])
        self.assertEqual(message(1.5, "v2", 9), [])  # Already looked that day.
        self.assertEqual(message(2, "v2", 9), [["golf", "v2"], ["bbs", "has"]])
        self.assertEqual(message(3, "v2", 12), [])
        self.assertEqual(message(4, "v3", 12), [["golf", "v3"]])
        self.assertEqual(message(33, "v3", 30), [["bbs", "has"]])
        programs[-1][2] = "3"
        self.assertEqual(message(34, "v3", 31), [["dosemu2", "has"]])

    def test_lists_synchronet_changes_once(self):
        state, bases = {}, []

        def message(day, running, found):
            def arrived(repo, base, branch):
                bases.append(base)
                return found
            return synchronet(state, [[SYNCHRONET, running, "daily"]], day * 86400, arrived)

        found = [("b1", "Fix a crash (CID 1)"), ("b2", "FidoNet nodelist change"), ("b3", "Better mail")]
        (subject, text, _), = message(1, "a1", found)
        self.assertEqual(subject, "Synchronet: 3 new changes")
        self.assertEqual(text.splitlines()[:2], ["- Better mail", "- Fix a crash"])
        self.assertIn("1 more for parts we don't use.", text)
        self.assertEqual(message(1.5, "a1", found), [])  # Already looked that day.
        self.assertEqual(message(2, "a1", []), [])
        (_, text, _), = message(3, "a1", [(f"c{n}", "x" * 200) for n in range(90)])
        self.assertLess(len(text.encode()), 4096)
        self.assertIn(" others.", text)
        message(4, "b9", found)
        self.assertEqual(bases, ["a1", "b3", "b3", "b9"])  # An upgrade starts the list again.

    def test_tells_when_the_trade_wars_plans_change(self):
        state = {}

        def message(day, page):
            def read(url):
                if page is None:
                    raise OSError("down")
                return page
            return len(trade_wars(state, day * 86400, read))

        page = '<p>Games {}</p><h2 id="my-plans-for-x">My Plans</h2><p>Soon{}</p>'
        pages = [page.format(1, ""), page.format(2, ""), None, page.format(2, " &amp; more"), page.format(2, " &amp; more"),
                 "<p>Gone</p>", "<p>Gone</p>"]
        self.assertEqual([message(day, text) for day, text in enumerate(pages, 1)], [0, 0, 0, 1, 0, 1, 0])

    def test_reminds_before_holiday_dates_run_out(self):
        calendar = json.dumps({"2027-5-20": ["vesak"], "2029-5-27": ["vesak", "easter"], "2046-4-1": ["easter"]})
        state = {}

        def message(*day, calendar=calendar):
            return holidays(state, calendar, datetime(*day).timestamp())

        self.assertEqual(message(2027, 11, 1), [])
        (_, text, _), = message(2027, 12, 15)
        self.assertIn("vesak (last date 2029-05-27).", text)
        self.assertNotIn("easter", text)
        self.assertEqual(message(2027, 12, 20), [])  # Once a month
        self.assertEqual(len(message(2028, 1, 20)), 1)
        self.assertIn("easter", message(2045, 12, 1)[0][1])
        self.assertEqual(holidays({}, None, 1e9), [])  # The BBS didn't answer.
        self.assertIn("no readable", holidays({}, "\n", 1e9)[0][1])


if __name__ == "__main__":
    unittest.main()
