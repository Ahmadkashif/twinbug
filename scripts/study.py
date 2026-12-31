"""The final score. Meant to run once, after study/frozen.sha256 was written."""
import json
import random
import sys
from pathlib import Path

import pool
from twinbug.rank import chance, points, weights

W = weights()
RULES = {"twinbug": lambda c: points(c, W), "words_and_date": lambda c: c["near_top"] - 0.1 * c["days"], "words": lambda c: c["score"], "titles": lambda c: c["title"]}
SAY = 0.5


def place(q, rule):
    for k, h in enumerate(sorted(q["hits"], key=lambda h: -rule(h[1]))):
        if h[0] in q["want"]:
            return k
    return 999


def tell(every):
    Q = [q for q in every if q["want"]]
    at = {n: [place(q, r) for q in Q] for n, r in RULES.items()}
    pct = lambda v, k: round(100 * sum(x < k for x in v) / len(v), 1)
    out = {"reports": len(every), "with_older_twin": len(Q), "in_the_60_candidates": pct(at["twinbug"], 999),
           "found": {n: {"first": pct(v, 1), "top5": pct(v, 5), "top10": pct(v, 10)} for n, v in at.items()}}
    rnd, lead = random.Random(0), {1: [], 5: []}
    for _ in range(1000):
        i = rnd.choices(range(len(Q)), k=len(Q))
        for k in lead:
            lead[k].append(100 * sum((at["twinbug"][j] < k) - (at["words_and_date"][j] < k) for j in i) / len(Q))
    out["lead_over_words_and_date"] = {f"top{k}": [round(sorted(v)[n], 1) for n in (25, 974)] for k, v in lead.items()}
    said = []
    for q in every:
        if q["hits"]:
            z = sorted(((points(h[1], W), h[0]) for h in q["hits"]), reverse=True)
            said.append((chance(z[0][0], z[1][0] if len(z) > 1 else z[0][0] - 6, W), z[0][1] in q["want"]))
    sure = [ok for p, ok in said if p >= SAY]
    out["likely"] = {"reports": len(sure), "right": round(100 * sum(sure) / len(sure), 1) if sure else None, "of_all_twins": round(100 * sum(sure) / len(Q), 1)}
    out["bands"] = [[lo, hi, len(b), round(100 * sum(b) / len(b), 1)] for lo, hi in ((0, .05), (.05, .1), (.1, .2), (.2, .3), (.3, .5), (.5, 1)) if (b := [ok for p, ok in said if lo <= p < hi])]
    return out


r = {"firefox": tell(pool.pool("ff", "every")), "spark": tell(pool.pool("spark", "every")), "thunderbird_2023_on": tell(pool.pool("tb", "every-late"))}
Path(__file__).parent.parent.joinpath("src/twinbug/data/result.json").write_text(json.dumps(r, indent=1) + "\n")
json.dump(r, sys.stdout, indent=1)
