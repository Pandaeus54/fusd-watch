"""Snapshot storage: append-only JSON lines history."""

import json
import os

__all__ = ["history_path", "load_history", "save_snapshot"]


def history_path(data_dir):
    """Path of the history file inside a data directory."""
    return os.path.join(data_dir, "history.jsonl")


def load_history(data_dir):
    """Load stored snapshots, oldest first. Returns [] if none exist."""
    path = history_path(data_dir)
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    rows.append(json.loads(line))
    return rows


def save_snapshot(data_dir, snap):
    """Append one snapshot dict to the history file."""
    os.makedirs(data_dir, exist_ok=True)
    with open(history_path(data_dir), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(snap, sort_keys=True) + "\n")
