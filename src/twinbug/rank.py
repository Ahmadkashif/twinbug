"""Put the candidates in order with a few fitted weights, and say how likely the first one is a true twin."""
import json
import math
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files

from .search import Entry, Index, Report

KEEP = 60       # candidates taken from the plain word search
SAY = {"near_top": "shares the most words", "score": "shares many words", "text_has_title": "its title words appear in the new report",
       "title_in_text": "it contains the new title's words", "letters": "the titles are spelled alike", "text": "the descriptions are alike",
       "rarest": "shares a rare word", "days": "reported close in time"}


@cache
def weights():
    return json.loads(files("twinbug").joinpath("data/weights.json").read_text())


@dataclass
class Match:
    report: Report
    points: float
    why: list[str]
    shared: list[str] = field(default_factory=list)


def points(clues, w):
    return w["start"] + sum(k * (clues[c] - m) / s for c, m, s, k in w["clues"])


def chance(first, second, w):
    a, b, c = w["chance"]
    return 1 / (1 + math.exp(-(a + b * first + c * min(first - second, 6))))


def find(index: Index, new: Report | Entry, count=5, w=None):
    """The most likely older reports, best first, and the chance that the first one is about the same bug."""
    w = w or weights()
    e = new if isinstance(new, Entry) else Entry(new)
    hits = index.first_pass(e, KEEP)
    ranked = []
    for place, (s, n) in enumerate(hits):
        clues = index.compare(e, n, s, place, hits[0][0])
        ranked.append((points(clues, w), -n, clues))
    ranked.sort(key=lambda x: x[:2], reverse=True)
    out = []
    for p, n, clues in ranked[:count]:
        o = index.entries[-n]
        gains = sorted(((k * (clues[c] - m) / s, c) for c, m, s, k in w["clues"] if c in SAY), reverse=True)
        both = sorted(((e.title.keys() | e.body.keys()) & (o.title.keys() | o.body.keys())), key=index.rarity, reverse=True)
        out.append(Match(o.report, p, [SAY[c] for g, c in gains[:2] if g > 0.15], [x.lstrip("=") for x in both[:6]]))
    if not ranked:
        return [], 0.0
    return out, chance(ranked[0][0], ranked[1][0] if len(ranked) > 1 else ranked[0][0] - 6, w)
