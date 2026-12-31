"""First-pass candidates and clues for every report that has an older twin. Results are kept in data/."""
import pickle
import sys
from array import array
from concurrent.futures import ProcessPoolExecutor

from data import CUT, DATA, groups, reports, twins
from twinbug.search import Entry, Index, Report

KEEP, SHARDS = 60, 4
NAMES = ["score", "place", "near_top", "size", "other_size", "title", "title_covered", "covers_title", "title_in_text", "text_has_title", "text", "whole", "pairs", "letters", "rarest", "names", "days"]
AT = {n: k for k, n in enumerate(NAMES)}


class Clues:
    """The clues of one candidate in a small array, because there are millions."""
    __slots__ = ("v",)

    def __init__(self, clues):
        self.v = array("d", (clues[n] for n in NAMES))

    def __getitem__(self, name):
        return self.v[AT[name]]


def part(job):
    project, which, shard = job
    rows = reports(project)
    want = twins(rows, groups(project, {r[1] for r in rows}))
    ix, out, k = Index(), [], 0
    for t, i, title, body in rows:
        late = str(t.year) >= CUT
        if "early" in which and late:
            break
        e = Entry(Report(i, title, body, t))
        ask = i in want if not which.startswith("every") else True
        if ask and not ("late" in which and not late):
            k += 1
            if k % SHARDS == shard:
                hits = ix.first_pass(e, KEEP)
                out.append({"id": i, "want": want.get(i, set()), "hits": [(ix.entries[n].report.id, Clues(ix.compare(e, n, s, p, hits[0][0]))) for p, (s, n) in enumerate(hits)]})
        ix.add(e)
    return out


def pool(project, which):
    path = DATA / f"pool-{project}-{which}.pkl"
    if not path.exists():
        with ProcessPoolExecutor(SHARDS) as p:
            path.write_bytes(pickle.dumps([q for s in p.map(part, [(project, which, i) for i in range(SHARDS)]) for q in s]))
    return pickle.loads(path.read_bytes())


if __name__ == "__main__":
    import pool as me       # so that the saved objects name this file, not __main__
    me.pool(*sys.argv[1:])
