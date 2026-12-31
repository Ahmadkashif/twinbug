"""Turn a report into words."""
import re

RAW = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:[.:/-]+[A-Za-z0-9_]+)*|\d+(?:\.\d+)*")
PART = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")
STOP = set("""a an and are as at be been but by can could did do does for from had has have how i if in into is it its just like me my no not of on or so
some such than that the their them then there these they this to up use used using was we were what when where which while who why will with would you your
actual expected results result steps reproduce happened should also after before bug issue mozilla firefox thunderbird seamonkey gecko user agent http https www com org""".split())
# Lines every form or browser adds. They say nothing about the bug.
FORM = re.compile(r"^\s*(user agent|build id|build identifier|steps to reproduce|actual results|expected results|reproducible)\s*:.*$", re.I | re.M)


def stem(w):
    for end, new, least in (("ies", "y", 5), ("sses", "ss", 6), ("ing", "", 6), ("ed", "", 5), ("es", "e", 5), ("s", "", 4)):
        if len(w) >= least and w.endswith(end) and not w.endswith("ss"):
            w = w[:-len(end)] + new
            if end in ("ing", "ed") and len(w) > 3 and w[-1] == w[-2] and w[-1] not in "ls":
                w = w[:-1]
            break
    return w[:-1] if len(w) > 4 and w.endswith("e") else w


def words(text, limit=400):
    """Lower-case word stems. Names such as openTab or tabs.onMoved are kept whole and also split."""
    out = []
    for raw in RAW.findall(FORM.sub(" ", text)[:20000]):
        parts = PART.findall(raw)
        if len(parts) > 1 and len(raw) <= 60:
            out.append("=" + raw.lower())
        out += [stem(p.lower()) for p in parts if len(p) > 1 and p.lower() not in STOP]
        if len(out) >= limit:
            break
    return out[:limit]
