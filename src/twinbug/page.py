"""The demo: one page with made-up reports, and the recorded score on real ones."""
import argparse
import json
import re
from html import escape
from importlib.resources import files
from pathlib import Path

from .cli import STRONG, report, show, spelled, stream
from .words import words

CSS = """
:root{--ink:#1d1b2e;--dim:#63607a;--bg:#fbfaf6;--card:#fff;--rule:#dedbd0;--y:#ffe27a;--p:#4a3aa7}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Georgia,"Noto Serif",serif}
main{max-width:1000px;margin:auto;padding:40px 20px 70px}h1{font-size:46px;margin:0;letter-spacing:-.02em}h2{font-size:25px;margin:52px 0 8px}
.lead{font-size:20px;max-width:640px;margin:8px 0 30px}p{max-width:700px}.dim{color:var(--dim);font-size:15px}
.case{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:0 46px;margin:0 0 34px;padding-top:22px;border-top:1px solid var(--rule)}
.new{align-self:start;background:var(--ink);color:#fff;padding:16px 18px;border-radius:3px}.new b,.old b{display:block;font-size:18px;line-height:1.3}.new p{margin:8px 0 0;font-size:15px;color:#d9d7e6}
.no{font:600 13px system-ui,sans-serif;opacity:.75}ol{list-style:none;margin:0;padding:0;border-left:3px solid var(--p)}
.old{position:relative;margin:0 0 12px 24px;padding:11px 14px;background:var(--card);border:1px solid var(--rule);border-radius:3px}
.old:before{content:"";position:absolute;left:-25px;top:24px;width:24px;border-top:3px solid var(--p)}.old+.old:before{border-top-width:1px}
.old.twin{border:2px solid var(--p)}.old p{margin:4px 0 0;font-size:15px}mark{background:var(--y);color:inherit;padding:0 1px}.tag{font:600 13px system-ui,sans-serif;color:var(--p)}
.bars{display:grid;grid-template-columns:max-content 1fr;gap:4px 14px;align-items:center;max-width:760px;font:15px system-ui,sans-serif;margin:8px 0 22px}
.bars i{display:block;height:20px;background:#c9c5dd;border-radius:0 2px 2px 0}.bars .me i{background:var(--p)}.bars .me{font-weight:600}.bars div{display:flex;align-items:center;gap:8px;min-width:0}
h3{margin:22px 0 4px;font-size:18px}@media(max-width:700px){.case{grid-template-columns:minmax(0,1fr);gap:14px}h1{font-size:38px}.bars{font-size:14px}}
"""
NAMES = {"twinbug": "twinbug", "words_and_date": "word search, newer first", "words": "word search (BM25)", "titles": "titles only"}


def glow(text, shared):
    """Mark the words that both reports share."""
    keep = {s for w in shared for s in words(w)}
    return "".join(f"<mark>{escape(t)}</mark>" if keep & set(words(t)) else escape(t) for t in re.split(r"(\w+)", text))


def case(r, matches, p, truth):
    old = ""
    for m in matches:
        twin = m.report.id == truth
        old += (f'<li class="old{" twin" if twin else ""}"><span class="no">Report {escape(m.report.id)}</span>{" <span class=tag>the true twin</span>" if twin else ""}'
                f'<b>{glow(m.report.title, m.shared)}</b><p>{glow(m.report.body, m.shared)}</p></li>')
    note = ("Strong match." if p >= STRONG else "Weak match.") + ("" if truth else " In fact, it has no twin.")
    return (f'<section class="case"><div><div class="new"><span class="no">New report {escape(r.id)}</span><b>{escape(r.title)}</b><p>{escape(r.body)}</p></div>'
            f'<p class="dim">{note}</p></div><ol>{old}</ol></section>')


def bars(name, d):
    out = "".join(f'<span class="{"me" if k == "twinbug" else ""}">{NAMES[k]}</span><div class="{"me" if k == "twinbug" else ""}"><i style="width:{0.8 * v["top5"]:.1f}%"></i>{v["top5"]}%</div>' for k, v in d["found"].items())
    return f'<h3>{name}</h3><p class="dim">{d["with_older_twin"]:,} reports with an older twin</p><div class="bars">{out}</div>'


def build(cases, r):
    ff = r["firefox"]
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>twinbug</title><style>{CSS}</style></head><body><main>
<h1>twinbug</h1><p class="lead">Before someone reads a new bug report, this lists the older reports most likely to be about the same bug.</p>
<p class="dim">Made-up reports about a made-up recipe app. The words both reports share are marked. The real reports it was measured on are not shown, because people wrote them.</p>
{"".join(cases)}
<h2>How often is the twin in the first five?</h2>
<p>Measured on reports it was not fitted on, searching only reports that were older at the time. Firefox and Spark are projects it had never seen.</p>
{bars("Firefox", ff)}{bars("Spark", r["spark"])}{bars("Thunderbird, 2023 and later", r["thunderbird_2023_on"])}
<h2>It suggests. You decide.</h2>
<p>Most new reports have no twin, and it always shows its best guesses. Even a "strong match" was the true twin only {ff["likely"]["right"]}% of the time on Firefox and {r["spark"]["likely"]["right"]}% on Spark, where few reports have a marked twin. So use the short list, and don't close reports by machine.</p>
<p class="dim">Some of its "wrong" answers may be twins that nobody marked. No language model is used.</p>
</main></body></html>"""


def demo(argv=()):
    ap = argparse.ArgumentParser(prog="twinbug demo")
    ap.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    data = files("twinbug").joinpath("data")
    d = json.loads(data.joinpath("made-up.json").read_text())
    r = json.loads(data.joinpath("result.json").read_text())
    older, new = ([report(x, 0, "made-up") for x in d[k]] for k in ("older", "new"))
    print(f"{len(older)} older and {len(new)} new made-up reports\n")
    cases = []
    for rep, matches, p in stream(older, new, 3):
        print(show(rep, matches, p) + "\n")
        cases.append(case(rep, matches, p, d["twins"].get(rep.id)))
    ff = r["firefox"]["found"]
    print("Recorded on real Firefox reports it was not fitted on, twin among the first five:")
    for k in NAMES:
        print(f"  {NAMES[k]:<26}{ff[k]['top5']}%")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(cases, r))
    print(f"\nPage: {out}")
    return 0
