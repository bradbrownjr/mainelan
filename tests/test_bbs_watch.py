import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
from bbs_watch import decide, problems, updates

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


if __name__ == "__main__":
    unittest.main()
