"""Compare what each network serves with the committed text. Run after ./deploy.sh --all."""
import io
import json
import os
import subprocess
import sys
import tarfile
from concurrent.futures import ThreadPoolExecutor

from bundle import bundle

HOST = "mainelan.net"


def normal(data):
    """Ignore line endings, trailing space and the lone dot that ends a Gopher menu."""
    lines = [line.rstrip() for line in data.decode("utf-8").splitlines()]
    while lines and lines[-1] in ("", "."):
        lines.pop()
    return lines


def menu(lines):
    """Gophernicus sends each plain gophermap line as an information item."""
    return [line.split("\t")[0].removeprefix("i") if "\t" not in line or line.startswith("i") else line
            for line in lines]


def fetch(key):
    edition, name = key.split("/", 1)
    if edition == "gemini":
        path = "" if name == "index.gmi" else name
        result = subprocess.run(["openssl", "s_client", "-quiet", "-connect", f"gemini.{HOST}:1965",
                                 "-servername", f"gemini.{HOST}", "-ignore_unexpected_eof"],
                                input=f"gemini://gemini.{HOST}/{path}\r\n".encode(),
                                capture_output=True, timeout=20, check=True)
        header, _, body = result.stdout.partition(b"\r\n")
        return body if header.startswith(b"20") else header
    if edition == "gopher":
        url = f"gopher://gopher.{HOST}/" + ("" if name == "gophermap" else "0/" + name)
        command = ["curl", "-fsS", "--max-time", "15", url]
    else:
        command = ["curl", "--noproxy", "", "-x", os.environ["MAINELAN_I2P_PROXY"], "-fsS",
                   "--max-time", "45", f"http://{os.environ['MAINELAN_EEPSITE']}/{name}"]
    return subprocess.run(command, capture_output=True, timeout=60, check=True).stdout


def served(key):
    """Try twice. An idle I2P tunnel often drops its first request."""
    try:
        return fetch(key)
    except subprocess.SubprocessError:
        return fetch(key)


def matches(key, expected, data):
    want, got = normal(expected.encode()), normal(data)
    if key == "gopher/gophermap":
        want, got = menu(want), menu(got)
    if key in ("gopher/gophermap", "gemini/index.gmi"):
        # The release appends a link to that network's own directory.
        return got[:len(want)] == want
    return got == want


def editions(revision):
    stream = io.BytesIO()
    bundle(revision, stream)
    stream.seek(0)
    with tarfile.open(fileobj=stream) as tar:
        files = json.load(tar.extractfile(".editions.json"))
    # Status pages change every five minutes. The mirror is not served.
    return {k: v for k, v in files.items() if "/" in k and "/status." not in k}


def compare(item):
    key, expected = item
    try:
        return "ok" if matches(key, expected, served(key)) else "DIFFERENT"
    except KeyError as missing:
        return f"NOT CHECKED, set {missing.args[0]}"
    except (subprocess.SubprocessError, OSError, UnicodeDecodeError) as error:
        return "FAILED " + type(error).__name__


def main(revision):
    bad = 0
    files = sorted(editions(revision).items())
    with ThreadPoolExecutor(8) as pool:
        for (key, _), result in zip(files, pool.map(compare, files)):
            bad += result != "ok"
            print(result, key, flush=True)
    if bad:
        sys.exit(f"{bad} files need attention. ./deploy.sh --undo-all {revision} restores the previous release.")


if __name__ == "__main__":
    main(sys.argv[1])
