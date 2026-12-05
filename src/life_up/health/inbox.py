"""The sync folder: drop health files in, Life Up imports them and moves them to `imported/`.

Default: "Life Up" in iCloud Drive, so files saved on the iPhone (by Health Auto
Export or a Shortcut) appear on the Mac by themselves.
"""

import os
import shutil
from datetime import date, datetime
from pathlib import Path

from life_up.health.apple_export import read_export
from life_up.health.json_feed import read_json
from life_up.health.records import HealthBatch

ICLOUD = Path.home() / "Library" / "Mobile Documents" / "com~apple~CloudDocs"


def inbox_folder() -> Path:
    """LIFE_UP_INBOX overrides; otherwise iCloud Drive/Life Up (or ~/Life Up Inbox without iCloud)."""
    custom = os.environ.get("LIFE_UP_INBOX")
    if custom:
        return Path(custom)
    return ICLOUD / "Life Up" if ICLOUD.exists() else Path.home() / "Life Up Inbox"


def read_any(path: Path, since: date | None = None) -> HealthBatch:
    if path.suffix.lower() == ".json":
        return read_json(path)
    return read_export(path, since)


def pending_files(folder: Path) -> list[Path]:
    if not folder.exists():
        return []
    files = [
        p
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in (".json", ".zip", ".xml") and not p.name.startswith(".")
    ]
    return sorted(files, key=lambda p: p.stat().st_mtime)


def mark_imported(path: Path) -> None:
    done = path.parent / "imported"
    done.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.move(str(path), done / f"{stamp}-{path.name}")
