import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
from prune import old


def name(day, hour=4):
    return f"bbs-202612{day:02}T{hour:02}3000Z.tar.gz.age"


class PruneTests(unittest.TestCase):
    def test_keeps_two_weeks(self):
        self.assertEqual(old(map(name, range(1, 15))), [])
        self.assertEqual(old(map(name, range(1, 17))), [name(2), name(1)])

    def test_a_busy_day_keeps_the_older_days(self):
        busy = [name(20, hour) for hour in range(20)]
        self.assertEqual(old([name(18), name(19), *busy]), [name(20, hour) for hour in range(5, -1, -1)])

    def test_leaves_other_files_alone(self):
        others = ["mainelan-20261201T000000Z.tar.gz.age", "bbs-20261201T000000Z.tar.gz.age.part", "notes.txt"]
        self.assertEqual(old([*others, *map(name, range(1, 16))]), [name(1)])


if __name__ == "__main__":
    unittest.main()
