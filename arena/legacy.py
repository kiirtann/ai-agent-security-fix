"""Loads the original v0.3 assistant out of git history.

The first commit of this repository is the unfixed assistant. We read it with
`git archive` and import it under the name assistant_v03, so it can run next
to the fixed assistant in the same Python process. Nothing is written inside
the repository: the copy lives in a temporary folder.
"""

from __future__ import annotations

import importlib
import io
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_loaded = None


class V03Unavailable(RuntimeError):
    """The original v0.3 could not be read from git history."""


NEEDS_HISTORY = (
    "The Arena loads the original v0.3 from this repository's first commit, but could not read it. "
    "Run it from inside a full clone of the repository (not a shallow clone, and with git installed)."
)


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout


def load_v03():
    """Return the original v0.3 assistant package (imported as assistant_v03)."""
    global _loaded
    if _loaded is not None:
        return _loaded
    try:
        # In a shallow clone the "first commit" is only where the history was cut,
        # and it could be the fixed code. Refuse, rather than label it v0.3.
        if _git("rev-parse", "--is-shallow-repository").strip() == b"true":
            raise V03Unavailable(NEEDS_HISTORY)
        first_commit = _git("rev-list", "--max-parents=0", "HEAD").decode().split()[-1]
        archive = _git("archive", first_commit, "assistant")
        folder = Path(tempfile.mkdtemp(prefix="arena_v03_"))
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            for member in tar.getmembers():
                if member.isfile() and member.name.endswith(".py"):
                    target = folder / member.name.replace("assistant/", "assistant_v03/", 1)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(tar.extractfile(member).read())
    except (subprocess.CalledProcessError, FileNotFoundError, IndexError, tarfile.TarError) as problem:
        raise V03Unavailable(NEEDS_HISTORY) from problem
    if "v0.3:" not in (folder / "assistant_v03" / "tools.py").read_text():
        raise V03Unavailable("The first commit is not the original v0.3, so the Arena cannot show it.")
    sys.path.insert(0, str(folder))
    _loaded = importlib.import_module("assistant_v03")
    return _loaded
