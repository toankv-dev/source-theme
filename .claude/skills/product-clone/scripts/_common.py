"""Shared helpers: exit codes, JSON output, job folders and their state."""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import urlparse

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO = SKILL_DIR.parents[2]  # .claude/skills/product-clone → repo root

# Exit codes (SKILL.md lists them too)
OK, USAGE, BOT_CHECK, CONFLICT, NOT_LOGGED_IN, SERVER_REFUSED, GUARD_BLOCKED = 0, 1, 2, 3, 4, 5, 6


def jobs_dir() -> Path:
    return Path(os.environ.get("PRODUCT_CLONE_JOBS") or REPO / "downloads" / "product-clone")


def die(msg: str, code: int = USAGE) -> NoReturn:
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def emit(obj: Any) -> None:
    """The one JSON summary a command prints (kept short: Claude reads it)."""
    print(json.dumps(obj, ensure_ascii=False, indent=1))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slugify(text: str, max_len: int = 48) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].rstrip("-") or "page"


def job_name(url: str, day: date | None = None) -> str:
    """<yyyymmdd>-<host>-<last path part>, e.g. 20261128-daisybras-com-home."""
    parts = urlparse(url)
    host = (parts.hostname or "site").removeprefix("www.")
    handle = [p for p in parts.path.split("/") if p][-1:] or ["home"]
    stamp = (day or date.today()).strftime("%Y%m%d")
    return f"{stamp}-{slugify(host)}-{slugify(handle[0], 40)}"


def job_dir(job: str, create: bool = False) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,100}", job):
        die(f"Bad job name '{job}': lower-case letters, digits and dashes only.")
    path = jobs_dir() / job
    if create:
        path.mkdir(parents=True, exist_ok=True)
    elif not path.is_dir():
        die(f"No job '{job}' in {jobs_dir()}. Start with fetch_product.py <url>.")
    return path


def load_state(job: Path) -> dict[str, Any]:
    path = job / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def save_state(job: Path, state: dict[str, Any]) -> None:
    """Write state.json atomically: a crash never leaves half a file."""
    state["updatedAt"] = now_iso()
    tmp = job / "state.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(job / "state.json")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
