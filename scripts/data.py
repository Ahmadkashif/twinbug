"""Read the bug lists and the known duplicate pairs."""
import csv
import sys
from datetime import datetime
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
csv.field_size_limit(sys.maxsize)
CUT = "2023"       # Thunderbird reports from this year on are part of the final score


def when(s):
    for f in ("%Y-%m-%d %H:%M:%S%z", "%d/%b/%y %H:%M"):
        try:
            return datetime.strptime(s, f).replace(tzinfo=None)
        except ValueError:
            pass


def reports(p):
    out = {}
    with open(DATA / f"{p}.csv", newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            t = when(r["Created"] or "")
            if t and r["Summary"]:
                out.setdefault(r["Issue id"].strip(), (t, r["Issue id"].strip(), r["Summary"], r["Description"] or ""))
    return sorted(out.values(), key=lambda r: (r[0], len(r[1]), r[1]))


def groups(p, known):
    """Reports about the same bug, joined through chains of duplicate links, also through reports that are not in the file."""
    up = {}

    def find(x):
        while up.setdefault(x, x) != x:
            up[x] = up[up[x]]
            x = up[x]
        return x

    with open(DATA / f"{p}-pairs.csv", newline="") as f:
        for r in csv.DictReader(f):
            a, b = (r[k].strip().removesuffix(".0") for k in ("Issue id", "Duplicate id"))
            if a and b:
                up[find(a)] = find(b)
    return {x: find(x) for x in list(up) if x in known}


def twins(rows, group):
    """For each report, the earlier reports about the same bug."""
    seen, out = {}, {}
    for _, i, *_ in rows:
        g = group.get(i)
        if g is not None:
            if seen.get(g):
                out[i] = set(seen[g])
            seen.setdefault(g, []).append(i)
    return out


