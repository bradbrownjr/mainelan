"""Write the compact MaineLAN welcome screen for an ANSI BBS."""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def banner():
    mark = (HERE / "mark.txt").read_text().splitlines()
    rows = ["\033[0m"]
    for n, row in enumerate(mark):
        if n < 6:
            row = "\033[1;32m" + row[:12] + "\033[1;31m" + row[12:]
        else:
            row = "\033[1;36m" + row
        rows.append(row)
    rows += ["", "\033[1;37m        MaineLAN", "\033[0;36m Built in Maine, open to everyone.", "\033[0m"]
    return "\r\n".join(rows).encode("ascii")


if __name__ == "__main__":
    (HERE / "welcome.ans").write_bytes(banner())
