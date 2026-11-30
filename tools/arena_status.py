"""Owner only: decrypt A's per-day status and print it as a table.

    ARENA_AGE_KEY=... uv run python -m tools.arena_status [--phase scored] [--key-file PATH]

The key is read from ARENA_AGE_KEY or from --key-file (a file holding only the AGE-SECRET-KEY-1... line);
it is never printed. Prints counts only. Writes nothing."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from arena.memory import secret_from_env  # noqa: E402
from arena.status import read_rows  # noqa: E402

COLS = ("day", "decided", "failed", "retries", "gave_up", "usd")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="arena_status")
    ap.add_argument("--repo-root", default=str(ROOT))
    ap.add_argument("--phase", default=None, help="default: config 'phase'")
    ap.add_argument("--key-file")
    a = ap.parse_args(argv)
    env = dict(os.environ)
    if a.key_file:
        env["ARENA_AGE_KEY"] = Path(a.key_file).expanduser().read_text(encoding="utf-8").strip()
    secret = secret_from_env(env)
    root = Path(a.repo_root).resolve()
    cfg = json.loads((root / "arena" / "config.json").read_text(encoding="utf-8"))
    rows = read_rows(root / cfg["data_root"] / (a.phase or cfg["phase"]), secret)
    print("  ".join(f"{c:>10}" for c in COLS))
    for r in rows:
        print("  ".join(f"{r.get(c, ''):>10}" for c in COLS))
    if rows:
        fd = sum(r["failed"] >= 3 for r in rows)
        print(f"\n{len(rows)} days; failed days (A failed >= 3 stocks): {fd}; "
              f"single-stock failures on other days: {sum(r['failed'] for r in rows if r['failed'] < 3)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
