"""Finding the git-ignored data root.

Agent worktrees live inside the main checkout (`.claude/worktrees/<id>`), and
`data/` exists only in the main checkout, so the default search walks upwards,
matching `tests/conftest.py::data_dir`.
"""

from __future__ import annotations

import os
from pathlib import Path

DATA_DIR_ENV = "MASKED_ASR_DATA_DIR"


def data_root(explicit: str | os.PathLike[str] | None = None) -> Path:
    """Return the data root (the folder that holds `raw/`, `interim/`, ...).

    Order: `explicit`, then `$MASKED_ASR_DATA_DIR`, then the first ancestor of
    this file that contains `data/raw`. Raises FileNotFoundError if none exists.
    """
    if explicit is not None:
        p = Path(explicit)
        if not p.is_dir():
            raise FileNotFoundError(f"data root does not exist: {p}")
        return p.resolve()
    env = os.environ.get(DATA_DIR_ENV)
    if env:
        p = Path(env)
        if not p.is_dir():
            raise FileNotFoundError(f"{DATA_DIR_ENV} does not exist: {p}")
        return p.resolve()
    for base in Path(__file__).resolve().parents:
        if (base / "data" / "raw").is_dir():
            return (base / "data").resolve()
    raise FileNotFoundError(f"no data/raw found above {Path(__file__).resolve()}; set {DATA_DIR_ENV}")


def relative_to_root(path: Path, root: Path) -> str:
    """POSIX path of `path` relative to the data root (manifests store these)."""
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
