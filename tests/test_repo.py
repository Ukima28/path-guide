"""Step 17: the public repo never names the private source folder (only `.gitignore` may)."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = "in" + "box"  # split so that this file does not name it either


def test_no_tracked_file_names_the_private_source_folder():
    files = (
        subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True)
        .stdout.decode()
        .split("\0")
    )
    hits = []
    for f in filter(None, files):
        path = ROOT / f
        if f == ".gitignore" or not path.is_file():
            continue
        if FOLDER.encode() in path.read_bytes():
            hits.append(f)
    assert hits == []
