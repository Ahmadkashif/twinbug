"""twinbug: list the older reports most likely to be about the same bug."""
import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from .rank import find
from .search import Index, Report
from .words import words

STRONG = 0.5      # on the fitted scale. Not a probability: see the README for how often a strong match is right
FIELDS = {"id": ("id", "number", "issue id", "bug id", "key", "issue key"), "title": ("title", "summary", "subject"),
          "body": ("body", "description", "text"), "when": ("created", "createdat", "created_at", "opened", "date", "creation_time")}


class BadFile(ValueError):
    pass


def day(s):
    if not s:
        return None
    try:
        t = datetime.fromisoformat(str(s).strip())
    except ValueError:
        return None
    return t.astimezone(timezone.utc).replace(tzinfo=None) if t.tzinfo else t


def load(path):
    """Reports from a CSV, a JSON list or JSON lines. Column names are matched without regard to case."""
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    try:
        if str(path).lower().endswith(".csv"):
            csv.field_size_limit(1 << 30)
            rows = list(csv.DictReader(text.splitlines(keepends=True)))
        elif text.lstrip()[:1] == "[":
            rows = json.loads(text)
        else:
            rows = [json.loads(l) for l in text.splitlines() if l.strip()]
    except (json.JSONDecodeError, csv.Error) as e:
        raise BadFile(f"{path}: {e}") from None
    return [r for n, row in enumerate(rows, 1) if (r := report(row, n, path))]


def report(row, n, path):
    if not isinstance(row, dict):
        raise BadFile(f"{path}: row {n} is not a report")
    low = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
    get = lambda f: next((low[k] for k in FIELDS[f] if low.get(k) not in (None, "")), "")
    if not any(k in low for k in FIELDS["title"]):
        raise BadFile(f"{path}: no title column. Looked for {', '.join(FIELDS['title'])}")
    return Report(str(get("id") or n), str(get("title")), str(get("body")), day(get("when"))) if get("title") or get("body") else None


def stream(older, new, count):
    """For each new report, the closest reports among everything older. New reports join the pile as they come."""
    ix = Index()
    known = {r.id for r in older}
    late = datetime.max
    for r in sorted(older, key=lambda r: r.when or datetime.min):
        ix.add(r)
    for r in sorted(new, key=lambda r: r.when or late):
        if r.id in known and older is not new:
            continue
        yield r, *find(ix, r, count)
        ix.add(r)


def spelled(shared, r):
    """The shared words as the new report spells them, not as stems."""
    seen = {}
    for w in re.findall(r"[A-Za-z_][\w.:/-]*|\d[\d.]*", f"{r.title} {r.body}"):
        for s in words(w):
            seen.setdefault(s.lstrip("="), w.rstrip(".:/-"))
    out = []
    for s in shared:
        if (w := seen.get(s, s)).lower() not in map(str.lower, out):
            out.append(w)
    return out


def show(r, matches, p):
    head = f"{r.id}  {r.title}" if r.id else r.title
    if not matches:
        return f"{head}\n  no older report shares a telling word with it"
    out = [head, f"  {'STRONG MATCH' if p >= STRONG else 'weak match'}, check it yourself"]
    for k, m in enumerate(matches, 1):
        out.append(f"  {k}. {m.report.id}  {m.report.title[:100]}")
        out.append(f"       {'; '.join(m.why) or 'few words in common'} ({', '.join(spelled(m.shared, r)[:5])})")
    return "\n".join(out)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["demo"]:
        from .page import demo
        return demo(argv[1:])
    ap = argparse.ArgumentParser(prog="twinbug", description=__doc__, epilog="'twinbug demo' runs on made-up reports.")
    ap.add_argument("older", metavar="REPORTS", help="the reports you already have: .csv, .json or .jsonl")
    ap.add_argument("--new", metavar="FILE", help="a file of new reports to check")
    ap.add_argument("--title", help="or type one new report")
    ap.add_argument("--body", default="")
    ap.add_argument("--count", type=int, default=5, help="how many older reports to show")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if bool(a.new) == bool(a.title):
        ap.error("give either --new FILE or --title TEXT")
    if a.count < 1:
        ap.error("--count must be 1 or more")
    try:
        older = load(a.older)
        new = load(a.new) if a.new else [Report("", a.title, a.body, datetime.now(timezone.utc).replace(tzinfo=None))]
    except (OSError, BadFile) as e:
        print(e, file=sys.stderr)
        return 2
    rows = []
    for r, matches, p in stream(older, new, a.count):
        if a.json:
            rows.append({"id": r.id, "title": r.title, "strong": p >= STRONG, "strength": round(p, 3), "matches": [{"id": m.report.id, "title": m.report.title, "why": m.why, "shared": spelled(m.shared, r)} for m in matches]})
        else:
            print(show(r, matches, p) + "\n")
    if a.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
