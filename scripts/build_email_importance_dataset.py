#!/usr/bin/env python3
"""Build train/test JSONL from Ling-Spam (bare) for email importance MLOps project."""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS_DIR = ROOT / "data" / "raw" / "lingspam_public" / "bare"
OUT_DIR = ROOT / "data" / "processed" / "email-importance"

SUBJECT_RE = re.compile(r"^\s*subject\s*:\s*(.+)$", re.I | re.M)
FROM_RE = re.compile(r"from\s*:\s*([^>\n]+?)(?:\s*>|$)", re.I)

URGENT_PATTERNS = re.compile(
    r"\b(urgent|asap|immediate\s+action|action\s+required|security\s+alert|account\s+suspended)\b",
    re.I,
)
HIGH_PATTERNS = re.compile(
    r"\b(deadline|due\s+today|legal|invoice\s+due|final\s+notice|time\s+sensitive|ceo|board\s+meeting)\b",
    re.I,
)

IMPORTANCE_LABELS = {0: "low", 1: "normal", 2: "high", 3: "urgent"}
BODY_MAX_CHARS = 8000


@dataclass(frozen=True)
class ParsedEmail:
    subject: str
    body_text: str
    from_addr: str


def is_spam(path: Path) -> bool:
    return path.name.lower().startswith("spmsg")


def stable_id(part: str, path: Path) -> str:
    return f"lingspam-bare-{part}-{path.stem}"


def synthetic_from(path: Path, spam: bool, raw: str) -> str:
    match = FROM_RE.search(raw[:2000])
    if match:
        addr = match.group(1).strip()
        addr = re.sub(r"\s+", "", addr)
        if "@" in addr:
            return addr.lower()[:120]
    digest = hashlib.sha256(str(path).encode()).hexdigest()[:10]
    if spam:
        return f"promo-{digest}@bulk-mail.example"
    return f"user-{digest}@example.org"


def synthetic_received_at(path: Path) -> str:
    digest = hashlib.sha256(path.name.encode()).hexdigest()
    day = int(digest[:6], 16) % (28 * 9 * 12)
    base = datetime(1999, 1, 1, 8, 0, tzinfo=timezone.utc)
    dt = base.replace(month=1 + (day // 28) % 12, day=1 + day % 28, hour=8 + (day % 10))
    return dt.isoformat().replace("+00:00", "Z")


def parse_message(text: str, path: Path, spam: bool) -> ParsedEmail:
    subject = ""
    m = SUBJECT_RE.search(text)
    if m:
        subject = m.group(1).strip()
        body = text[m.end() :].strip()
    else:
        lines = text.strip().splitlines()
        if lines and lines[0].lower().startswith("subject:"):
            subject = lines[0].split(":", 1)[1].strip()
            body = "\n".join(lines[1:]).strip()
        else:
            body = text.strip()
            subject = "(no subject)"

    if len(body) > BODY_MAX_CHARS:
        body = body[: BODY_MAX_CHARS - 3] + "..."

    return ParsedEmail(
        subject=subject or "(no subject)",
        body_text=body,
        from_addr=synthetic_from(path, spam, text),
    )


def importance_for(spam: bool, subject: str, body: str) -> tuple[int, str, bool]:
    if spam:
        return 0, IMPORTANCE_LABELS[0], False
    combined = f"{subject}\n{body}"
    if URGENT_PATTERNS.search(combined):
        return 3, IMPORTANCE_LABELS[3], True
    if HIGH_PATTERNS.search(combined):
        return 2, IMPORTANCE_LABELS[2], True
    return 1, IMPORTANCE_LABELS[1], False


def record(part: str, path: Path, split: str) -> dict:
    spam = is_spam(path)
    raw = path.read_text(encoding="latin-1")
    parsed = parse_message(raw, path, spam)
    importance, label, serious = importance_for(spam, parsed.subject, parsed.body_text)
    return {
        "id": stable_id(part, path),
        "from": parsed.from_addr,
        "subject": parsed.subject,
        "body_text": parsed.body_text,
        "has_attachment": False,
        "received_at": synthetic_received_at(path),
        "importance": importance,
        "importance_label": label,
        "is_serious": serious,
        "source": "lingspam_bare",
        "split": split,
        "is_spam_corpus": spam,
    }


def collect_split(part_names: list[str], split: str) -> list[dict]:
    rows: list[dict] = []
    for part in part_names:
        part_dir = CORPUS_DIR / part
        if not part_dir.is_dir():
            raise FileNotFoundError(f"Missing corpus partition: {part_dir}")
        for path in sorted(part_dir.glob("*.txt")):
            rows.append(record(part, path, split))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_gz_copy(src: Path) -> Path:
    gz_path = src.with_suffix(src.suffix + ".gz")
    with src.open("rb") as f_in, gzip.open(gz_path, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)
    return gz_path


def main() -> None:
    if not CORPUS_DIR.is_dir():
        raise SystemExit(
            f"Ling-Spam not found at {CORPUS_DIR}. "
            "Download lingspam_public.tar.gz into data/raw/ and extract."
        )

    train_parts = [f"part{i}" for i in range(1, 10)]
    test_parts = ["part10"]

    train_rows = collect_split(train_parts, "train")
    test_rows = collect_split(test_parts, "test")

    train_path = OUT_DIR / "email_importance_train.jsonl"
    test_path = OUT_DIR / "email_importance_test.jsonl"
    write_jsonl(train_path, train_rows)
    write_jsonl(test_path, test_rows)
    train_gz = write_gz_copy(train_path)
    test_gz = write_gz_copy(test_path)

    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "corpus": "Ling-Spam bare (Androutsopoulos et al., ECML 2000)",
        "split_policy": "Official 10-fold: part1-9 train, part10 test",
        "api_fields_for_post": ["from", "subject", "body_text", "has_attachment", "received_at"],
        "label_fields_do_not_post": [
            "importance",
            "importance_label",
            "is_serious",
            "source",
            "split",
            "is_spam_corpus",
            "id",
        ],
        "train_count": len(train_rows),
        "test_count": len(test_rows),
        "files": {
            "train_jsonl": str(train_path.relative_to(ROOT)),
            "test_jsonl": str(test_path.relative_to(ROOT)),
            "train_gz": str(train_gz.relative_to(ROOT)),
            "test_gz": str(test_gz.relative_to(ROOT)),
        },
    }
    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()