"""Send the operator program over SSH. Standard input carries only the payload."""
import os
from pathlib import Path
import shlex
import subprocess
import sys


def run(*args, payload=None):
    source = Path(__file__).with_name("release.py").read_text()
    command = shlex.join(["python3", "-c", source, *args])
    subprocess.run(["ssh", "-oBatchMode=yes", "-oConnectTimeout=10", "--",
                    os.environ["MAINELAN_HOST"], command], input=payload, check=True)


if __name__ == "__main__":
    run(*sys.argv[1:])
