import hashlib
import io
import json
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ops"))
import bbs_files as files


def web(url):
    if "/pipelines?" in url:
        return json.dumps([{"id": 7, "sha": "abc", "created_at": "2026-12-30T15:58:36.526Z"}]).encode()
    if "/jobs?" in url:
        return json.dumps([{"id": n, "name": job[0]} for n, job in enumerate(files.BUILDS, 40)]).encode()
    if url == files.SIGNED:
        return json.dumps({"tag_name": "n1", "published_at": "2026-12-15T03:12:11Z", "assets": [
            {"name": "S.dmg.sha256", "size": 1}, {"name": "S.dmg", "size": 5, "digest": "sha256:ff", "browser_download_url": "https://x/S.dmg"}]}).encode()
    names = ("sbbs320b.zip", "ssrc320b.tgz", "srun320b.tgz", "sbbs321e.zip", "ssrc321e.tgz", "srun321e.tgz", "sbbs322a.zip", "sbbs_dev.zip")
    return "".join(f"-rw-r--r--   1 1000     1000     {n + 100} Mar 18  2026 {name}\n" for n, name in enumerate(names)).encode()


class FileTests(unittest.TestCase):
    def items(self):
        return files.syncterm(web) + files.signed(web) + files.synchronet(web) + files.running("c" * 40, "2026-12-29")

    def test_names_and_descriptions_fit(self):
        items = self.items()
        shown = [(i.name.rsplit(".")[0][:8].lower(), i.name[-3:]) for i in items]
        self.assertEqual(len(set(shown)), len(items))  # The BBS's list shows 8 letters and the ending.
        self.assertEqual(len({i.key for i in items}), len(items))
        for item in items:
            self.assertLessEqual(len(item.desc), 58)
            self.assertTrue((item.desc + item.about).isascii())
            self.assertLess(max(map(len, item.about.splitlines())), 160)

    def test_takes_the_newest_complete_release(self):
        found = files.synchronet(web)  # 3.22a has no Linux files yet.
        self.assertEqual([i.name for i in found], ["sbbs321e.zip", "ssrc321e.tgz", "srun321e.tgz"])
        self.assertEqual(found[0].desc, "Synchronet 3.21e for Windows")
        self.assertEqual(found[0].size, 103)

    def test_sends_only_what_changed_and_keeps_going(self):
        sent = []

        def send(item):
            if item.name == "ST-Mac.zip":
                raise ValueError("damaged")
            sent.append(item.name)

        def down():
            raise OSError("down")

        state = {"ST-Win64.zip": {"version": "abc"}, "sbbs": {"version": "320b"}}
        added, wrong = files.update(state, [("SyncTERM", lambda: files.syncterm(web)), ("Mac", down), ("Synchronet", lambda: files.synchronet(web))], send)
        self.assertNotIn("ST-Win64.zip", sent)
        self.assertIn("sbbs321e.zip", sent)
        self.assertEqual(len(added), len(sent))
        self.assertEqual(len(wrong), 2)

    def test_checks_before_replacing(self):
        item = files.syncterm(web)[0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("syncterm.exe", b"..SyncTERM 2.0..")
            files.check(path, item)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("other.exe", b"something else")
            for size, data in ((0, path.read_bytes()), (0, b"<html>not found"), (99999, path.read_bytes())):
                path.write_bytes(data)
                item.size = size
                with self.assertRaises((ValueError, zipfile.BadZipFile)):
                    files.check(path, item)
            source = Path(folder) / "a.tgz"
            with tarfile.open(source, "w:gz") as archive:
                archive.addfile(tarfile.TarInfo("one"), io.BytesIO())
            with self.assertRaises(ValueError):
                files.check(source, files.syncterm(web)[-1])
            disk = Path(folder) / "a.dmg"
            disk.write_bytes(b"12345")
            signed = files.signed(web)[0]
            with self.assertRaises(ValueError):
                files.check(disk, signed)
            signed.sha256 = hashlib.sha256(b"12345").hexdigest()
            files.check(disk, signed)

    def test_the_program_for_the_bbs_compiles(self):
        compile(files.REMOTE, "remote", "exec")


if __name__ == "__main__":
    unittest.main()
