"""Fit the weights on Thunderbird reports from before 2023. Nothing else is read."""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from pool import pool
from twinbug.rank import chance

CLUES = ["near_top", "score", "other_size", "text_has_title", "title_in_text", "letters", "text", "rarest", "days"]
every = sorted((q for q in pool("tb", "every-early") if q["hits"]), key=lambda q: q["id"])
known = [q for q in every if q["want"]]
row = lambda q: [[h[1][c] for c in CLUES] for h in q["hits"]]


def fit(Q):
    X = np.array([r for q in Q for r in row(q)])
    y = np.array([h[0] in q["want"] for q in Q for h in q["hits"]])
    s = StandardScaler().fit(X)
    m = LogisticRegression(max_iter=1000).fit(s.transform(X), y)
    return s, m, lambda q: m.decision_function(s.transform(np.array(row(q))))


# The chance is fitted on points from weights that never saw the report.
fold = {id(q): n % 5 for n, q in enumerate(known)}
parts = [fit([q for q in known if fold[id(q)] != f])[2] for f in range(5)]
A, ok = [], []
for q in every:
    z = parts[fold.get(id(q), 0)](q)
    o = np.argsort(-z)
    first = z[o[0]]
    second = z[o[1]] if len(o) > 1 else first - 6
    A.append((first, min(first - second, 6)))
    ok.append(q["hits"][o[0]][0] in q["want"])
c = LogisticRegression(max_iter=1000).fit(np.array(A), ok)
s, m, _ = fit(known)
w = {"start": float(m.intercept_[0]), "clues": [[n, float(a), float(b), float(k)] for n, a, b, k in zip(CLUES, s.mean_, s.scale_, m.coef_[0])],
     "chance": [float(c.intercept_[0]), *map(float, c.coef_[0])]}
Path(__file__).parent.parent.joinpath("src/twinbug/data/weights.json").write_text(json.dumps(w, indent=1) + "\n")
p = np.array([chance(a, a - b, w) for a, b in A])
ok = np.array(ok)
for cut in (0.3, 0.4, 0.5, 0.6):
    print(f"chance over {cut}: {(p >= cut).sum()} of {len(p)} reports, {ok[p >= cut].mean():.3f} right", file=sys.stderr)
print({n: round(k, 2) for n, _, _, k in w["clues"]}, w["chance"], file=sys.stderr)
