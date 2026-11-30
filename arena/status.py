"""A's per-day run status (counts only), committed age-encrypted next to the ledger.

    <data_root>/<phase>/status.jsonl.age      one JSON line per day: day, decided, failed, retries, gave_up, nonce
    <data_root>/<phase>/status.jsonl.sha256   SHA-256 of the plaintext (each line carries a random nonce, so the
                                              hash cannot be reversed by trying every small count combination)

Counts stay encrypted until the final report: a failed day (section 10) means A holds cash on every stock, so
a plaintext count would show a current position (section 11). The public log and job summary only say
whether the day needs attention."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
from pathlib import Path
from typing import List

from .crypto import decrypt_bytes, encrypt_bytes

NAME = "status.jsonl"
ALERT = "ALERT: at least one stock failed or status missing — details in encrypted status"
OK = "OK: no stock failed"


def paths(data: Path):
    return data / f"{NAME}.age", data / f"{NAME}.sha256"


def read_rows(data: Path, secret: str) -> List[dict]:
    """All rows; [] if no file yet. Raises if the file does not decrypt or does not match its SHA-256."""
    age, side = paths(data)
    if not age.exists():
        return []
    body = decrypt_bytes(age.read_bytes(), secret)
    if hashlib.sha256(body).hexdigest() != side.read_text(encoding="utf-8").split()[0]:
        raise ValueError(f"{age.name} does not match {side.name}")
    return [json.loads(x) for x in body.decode("utf-8").splitlines() if x.strip()]


def append_row(data: Path, row: dict, secret: str, recipient: str) -> None:
    """Append one day; never rewrites history it could not read (read_rows raises first)."""
    body = b"".join(json.dumps(r, sort_keys=True).encode() + b"\n" for r in read_rows(data, secret))
    body += json.dumps({**row, "nonce": secrets.token_hex(16)}, sort_keys=True).encode() + b"\n"
    age, side = paths(data)
    data.mkdir(parents=True, exist_ok=True)
    tmp = age.with_name(age.name + ".tmp")
    tmp.write_bytes(encrypt_bytes(body, recipient))
    os.replace(tmp, age)
    side.write_text(f"{hashlib.sha256(body).hexdigest()}  {NAME}\n", encoding="utf-8")


def needs_alert(data: Path, day: str, secret: str) -> bool:
    """True if A failed any stock on `day`, or the day was run but its status is missing or unreadable."""
    ran = (data / "decisions" / f"{day}.json.sha256").exists()
    try:
        row = next((r for r in reversed(read_rows(data, secret)) if r.get("day") == day), None)
    except Exception:
        return True
    if row is None:
        return ran
    return row["failed"] >= 1
