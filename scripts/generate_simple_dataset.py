"""Create tiny train/test JSONL for learning (no Ling-Spam). Re-run anytime."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

# importance: 0 = low/spam, 1 = normal, 2 = important/urgent
TRAIN_ROWS = [
    ("Free lottery winner click now", "You won millions. Send wire transfer today.", 0),
    ("Claim your prize", "Click here for free gift card. Limited offer.", 0),
    ("UNSUBSCRIBE newsletter", "Weekly deals on shoes and coupons.", 0),
    ("Make money fast", "Work from home earn $5000 per week guaranteed.", 0),
    ("Team lunch Friday", "We are ordering pizza at noon. Reply with your choice.", 1),
    ("Standup notes", "Yesterday I fixed the login bug. Today I will review PRs.", 1),
    ("FYI: doc updated", "The onboarding doc in Confluence has a new section.", 1),
    ("Coffee chat", "Are you free at 3pm for a quick intro?", 1),
    ("Project status", "No blockers this week. Tests are green on main.", 1),
    ("URGENT action required", "Verify your account within 24 hours.", 2),
    ("Board meeting deadline Friday", "Please confirm you can deliver integration tests by end of week.", 2),
    ("Invoice due today", "Payment must arrive by 5pm or service will pause.", 2),
    ("Security alert", "Immediate action required: reset your password now.", 2),
    ("CEO review tomorrow", "Send the final deck tonight. This is time sensitive.", 2),
    ("Legal notice deadline", "Respond to the contract review before Thursday.", 2),
    ("Spam sale", "Buy cheap meds online no prescription needed.", 0),
    ("Holiday party", "Save the date for December party at the office.", 1),
    ("Deploy tonight", "Production release at 10pm. Please be on call.", 2),
    ("Phishing attempt", "Your bank account suspended click link verify.", 0),
    ("Parking reminder", "Visitor parking is lot B this week only.", 1),
]

TEST_ROWS = [
    ("Free lottery winner click now", "You won millions send money wire transfer.", 0),
    ("URGENT action required", "Verify your account within 24 hours.", 2),
    ("Board meeting deadline Friday", "Please confirm you can deliver the integration tests by end of week.", 2),
    ("Team sync", "Agenda for Monday: roadmap and hiring.", 1),
    ("Winner selected", "You are our lucky customer claim reward now.", 0),
    ("Payroll question", "Can you approve my timesheet by EOD?", 1),
    ("Server outage", "Production is down. Join war room now.", 2),
]


def to_record(i: int, subject: str, body: str, importance: int, split: str) -> dict:
    labels = {0: "low", 1: "normal", 2: "important"}
    return {
        "id": f"{split}-{i}",
        "subject": subject,
        "body_text": body,
        "importance": importance,
        "importance_label": labels[importance],
        "split": split,
    }


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    train = [to_record(i, s, b, y, "train") for i, (s, b, y) in enumerate(TRAIN_ROWS, 1)]
    test = [to_record(i, s, b, y, "test") for i, (s, b, y) in enumerate(TEST_ROWS, 1)]
    write_jsonl(DATA / "train.jsonl", train)
    write_jsonl(DATA / "test.jsonl", test)
    print(f"Wrote {len(train)} train + {len(test)} test rows under {DATA}")


if __name__ == "__main__":
    main()