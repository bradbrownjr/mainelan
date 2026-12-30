"""Build one release tar stream from a clean Git archive of the public sources."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


def bundle(revision, output):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "source"
        root.mkdir()
        with (root / "input.tar").open("wb") as stream:
            subprocess.run(["git", "archive", revision, "website", "identity", "publications.py",
                            "eepsite", "gopher", "gemini", "bbs/holidays.py", "bbs/holidays.toml"], stdout=stream, check=True)
        subprocess.run(["tar", "-xf", "input.tar"], cwd=root, check=True)
        files = {}
        for edition in ("eepsite", "gemini", "gopher"):
            folder = Path(td) / ("rendered-" + edition)
            subprocess.run([sys.executable, "-B", f"{edition}/build.py", str(folder)], cwd=root, check=True)
            for path in folder.iterdir():
                if path.suffix in (".jpg", ".svg") or path.name == "directory.html":
                    continue
                files[edition + "/" + path.name] = path.read_text()
        files["mirror"] = (Path(td) / "rendered-gopher.json").read_text()
        payload = json.dumps(files).encode()
        with tarfile.open(fileobj=output, mode="w|") as tar:
            tar.add(root / "website", arcname=".")
            entry = tarfile.TarInfo(".editions.json")
            entry.size = len(payload)
            tar.addfile(entry, io.BytesIO(payload))


if __name__ == "__main__":
    bundle(sys.argv[1], sys.stdout.buffer)
