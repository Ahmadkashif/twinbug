"""A search index that grows report by report, and clues that compare two reports."""
import math
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

from .words import words

K, B, TITLE = 1.2, 0.6, 3.0      # word repetition, length correction, weight of a title word


@dataclass
class Report:
    id: str
    title: str
    body: str = ""
    when: datetime | None = None


class Entry:
    __slots__ = ("report", "title", "body", "size", "pairs", "three")

    def __init__(self, r):
        self.report = r
        t = words(r.title)
        self.title, self.body = Counter(t), Counter(words(r.body))
        self.size = TITLE * len(t) + sum(self.body.values())
        plain = [w for w in t if w[0] != "="]
        self.pairs = set(zip(plain, plain[1:]))
        s = " " + " ".join(plain) + " "
        self.three = {s[i:i + 3] for i in range(len(s) - 2)}


class Index:
    def __init__(self):
        self.entries, self.post, self.total = [], defaultdict(list), 0.0

    def add(self, report):
        e = report if isinstance(report, Entry) else Entry(report)
        n = len(self.entries)
        for w in e.title.keys() | e.body.keys():
            self.post[w].append((n, TITLE * e.title.get(w, 0) + e.body.get(w, 0)))
        self.entries.append(e)
        self.total += e.size

    def rarity(self, w):
        d = len(self.post.get(w, ()))
        return math.log(1 + (len(self.entries) - d + 0.5) / (d + 0.5))

    def first_pass(self, e, keep):
        """Plain word search (BM25). A title word of the new report counts more than one in its text."""
        if not self.entries:
            return []
        mean = self.total / len(self.entries) or 1
        got = defaultdict(float)
        for w in e.title.keys() | e.body.keys():
            hits = self.post.get(w)
            if not hits or len(hits) > 0.2 * len(self.entries) + 50:
                continue
            q = TITLE * e.title.get(w, 0) + e.body.get(w, 0)
            weight = self.rarity(w) * q / (q + 2)
            for n, f in hits:
                got[n] += weight * f / (f + K * (1 - B + B * self.entries[n].size / mean))
        return sorted(((s, n) for n, s in got.items()), key=lambda x: (-x[0], x[1]))[:keep]

    def compare(self, e, n, score, place, top):
        """Clues about how alike the new report and entry n are."""
        o, r = self.entries[n], self.rarity

        def cover(a, b):
            whole = sum(map(r, a))
            return sum(r(w) for w in a if w in b) / whole if whole else 0.0

        def cosine(a, b):
            va, vb = ({w: (1 + math.log(f)) * r(w) for w, f in x.items()} for x in (a, b))
            dot = sum(v * vb[w] for w, v in va.items() if w in vb)
            return dot / math.sqrt(sum(v * v for v in va.values()) * sum(v * v for v in vb.values())) if dot else 0.0

        qa, oa = e.title | e.body, o.title | o.body
        both = [r(w) for w in qa if w in oa]
        names = [r(w) for w in qa if w[0] == "=" and w in oa]
        days = (e.report.when - o.report.when).total_seconds() / 86400 if e.report.when and o.report.when else 365.0
        return {
            "score": score, "place": 1 / (1 + place), "near_top": score / top, "size": math.log1p(e.size), "other_size": math.log1p(o.size),
            "title": cosine(e.title, o.title), "title_covered": cover(e.title, o.title), "covers_title": cover(o.title, e.title),
            "title_in_text": cover(e.title, oa), "text_has_title": cover(o.title, qa), "text": cosine(e.body, o.body), "whole": cosine(qa, oa),
            "pairs": len(e.pairs & o.pairs) / (min(len(e.pairs), len(o.pairs)) or 1),
            "letters": len(e.three & o.three) / (len(e.three | o.three) or 1),
            "rarest": max(both, default=0.0), "names": min(sum(sorted(names)[-3:]), 40.0), "days": math.log1p(max(days, 0.0)),
        }
