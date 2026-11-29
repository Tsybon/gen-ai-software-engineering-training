"""Generate deterministic sample ticket files into demo/ and tests/fixtures/.

Run: .venv/bin/python scripts/gen_samples.py
"""
import csv
import json
import random
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = [
    ("Can't access my account", "I can't access my account after the password reset, login keeps failing."),
    ("2FA code not arriving", "The two-factor code never arrives by SMS so I cannot sign in. Important for my work."),
    ("Locked out after update", "I am locked out of the account since yesterday, authentication fails every time."),
    ("App crashes on startup", "The desktop app crashes with an error right after the splash screen. Blocking our team."),
    ("Dashboard timeout", "The reports dashboard is very slow and ends with a timeout error most of the time."),
    ("Production down", "Our production down since 10:00, API returns 500 error for every request. Critical!"),
    ("Refund request", "I was charged twice for the March subscription, please refund the duplicate payment."),
    ("Invoice missing VAT", "The invoice for last month has no VAT number, please send a corrected invoice ASAP."),
    ("Pricing question", "What is the price difference between plans? Need a receipt for each billing period."),
    ("Dark mode suggestion", "Suggestion: it would be great to have a dark mode. Would be nice for night shifts."),
    ("Export to Excel", "Feature request: please add support for exporting reports to Excel format."),
    ("Bulk edit enhancement", "An enhancement idea: improve the bulk edit screen so we can change many records."),
    ("Bug: totals wrong", "Bug in totals. Steps to reproduce: open cart, add 3 items. Expected 30, actual 27."),
    ("Regression in search", "Regression since v2.3: search returns nothing. Steps to reproduce: type any name."),
    ("Cosmetic typo on page", "Minor cosmetic issue: there is a typo in the footer text on the about page."),
    ("Security concern", "I noticed a security problem: the password is visible in the URL after login."),
    ("General feedback", "Thank you for the quick help last week, your team was very friendly and kind."),
    ("Question about office hours", "When is your support team available on weekends and public holidays?"),
]
NAMES = ["Olena Koval", "Ivan Petrenko", "Maria Shevchenko", "John Smith", "Anna Lee",
         "Taras Bondar", "Sofia Melnyk", "David Brown", "Iryna Tkachenko", "Mark Davis"]
SOURCES = ["web_form", "email", "api", "chat", "phone"]
DEVICES = ["desktop", "mobile", "tablet"]
BROWSERS = ["Chrome 131", "Firefox 133", "Safari 18", "Edge 131"]
STATUSES = ["new", "new", "in_progress", "waiting_customer", "resolved"]


def make_tickets(count: int, seed: int) -> list[dict]:
    rnd = random.Random(seed)
    tickets = []
    for i in range(count):
        subject, description = TEMPLATES[i % len(TEMPLATES)]
        name = rnd.choice(NAMES)
        tickets.append({
            "customer_id": f"CUST-{seed}{i:03d}",
            "customer_email": f"{name.split()[0].lower()}.{i}@example.com",
            "customer_name": name,
            "subject": subject,
            "description": description,
            "status": rnd.choice(STATUSES),
            "assigned_to": rnd.choice(["", "agent.anna", "agent.bohdan"]),
            "tags": rnd.sample(["vip", "new-customer", "eu", "mobile-app", "web"], k=rnd.randint(0, 2)),
            "metadata": {
                "source": rnd.choice(SOURCES),
                "browser": rnd.choice(BROWSERS),
                "device_type": rnd.choice(DEVICES),
            },
        })
    return tickets


def write_csv(path: Path, tickets: list[dict]) -> None:
    fields = ["customer_id", "customer_email", "customer_name", "subject", "description", "status",
              "assigned_to", "tags", "metadata_source", "metadata_browser", "metadata_device_type"]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for t in tickets:
            row = {k: t[k] for k in fields[:7]}
            row["tags"] = ";".join(t["tags"])
            row.update({f"metadata_{k}": v for k, v in t["metadata"].items()})
            w.writerow(row)


def write_json(path: Path, tickets: list[dict]) -> None:
    clean = [{k: v for k, v in t.items() if v != ""} for t in tickets]
    path.write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_xml(path: Path, tickets: list[dict]) -> None:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', "<tickets>"]
    for t in tickets:
        lines.append("  <ticket>")
        for k, v in t.items():
            if k == "tags":
                lines.append("    <tags>" + "".join(f"<tag>{escape(x)}</tag>" for x in v) + "</tags>")
            elif k == "metadata":
                inner = "".join(f"<{mk}>{escape(mv)}</{mk}>" for mk, mv in v.items())
                lines.append(f"    <metadata>{inner}</metadata>")
            elif v != "":
                lines.append(f"    <{k}>{escape(str(v))}</{k}>")
        lines.append("  </ticket>")
    lines.append("</tickets>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def invalid_records() -> list[dict]:
    good = make_tickets(1, 9)[0]
    return [
        good,
        good | {"customer_email": "not-an-email"},
        good | {"description": "too short"},
        good | {"subject": "x" * 201},
        good | {"priority": "super-urgent"},
        good | {"category": "unknown_category"},
    ]


def main() -> None:
    demo, fixtures = ROOT / "demo", ROOT / "tests" / "fixtures"
    for d in (demo, fixtures):
        d.mkdir(parents=True, exist_ok=True)
        write_csv(d / "sample_tickets.csv", make_tickets(50, 1))
        write_json(d / "sample_tickets.json", make_tickets(20, 2))
        write_xml(d / "sample_tickets.xml", make_tickets(30, 3))
        bad = invalid_records()
        write_csv(d / "invalid_tickets.csv", bad)
        write_json(d / "invalid_tickets.json", bad)
        write_xml(d / "invalid_tickets.xml", bad)
        (d / "malformed.json").write_text('[{"customer_id": "C1", "subject": "broken"', encoding="utf-8")
        (d / "malformed.xml").write_text("<tickets><ticket><subject>open</ticket>", encoding="utf-8")
        (d / "malformed.csv").write_text('customer_id,customer_email\n"C1,"a@b.com\n', encoding="utf-8")
    print("samples written to demo/ and tests/fixtures/")


if __name__ == "__main__":
    main()
