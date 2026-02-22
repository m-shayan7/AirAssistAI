from __future__ import annotations

import csv
import threading
from pathlib import Path
from typing import Dict, Iterable, List

_CSV_LOCK = threading.RLock()


def ensure_csv(path: Path, headers: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    with _CSV_LOCK:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with _CSV_LOCK:
        with path.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            return [dict(row) for row in reader]


def write_csv(path: Path, headers: list[str], rows: Iterable[Dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with _CSV_LOCK:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)


def append_csv(path: Path, headers: list[str], row: Dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    needs_header = not path.exists() or path.stat().st_size == 0
    with _CSV_LOCK:
        with path.open("a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            if needs_header:
                writer.writeheader()
            writer.writerow(row)
