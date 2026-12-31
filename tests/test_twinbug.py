import json
import re
from datetime import datetime
from pathlib import Path

import pytest

from twinbug.cli import BadFile, load, main, stream
from twinbug.rank import find
from twinbug.search import Index, Report
from twinbug.words import words

ROOT = Path(__file__).parent.parent
MADE_UP = json.loads((ROOT / "src/twinbug/data/made-up.json").read_text())


def reports(key):
    return [Report(r["id"], r["title"], r["body"], datetime.fromisoformat(r["created"])) for r in MADE_UP[key]]


# C1: reading
def test_csv_json_and_json_lines_give_the_same_reports(tmp_path):
    row = {"Issue id": "7", "Summary": "It breaks", "Description": "a, \"b\"\nc", "Created": "2026-01-02 03:04:05+02:00"}
    (tmp_path / "a.json").write_text(json.dumps([row]))
    (tmp_path / "a.jsonl").write_text(json.dumps(row) + "\n\n")
    (tmp_path / "a.csv").write_text('Issue id,Summary,Description,Created\n7,It breaks,"a, ""b""\nc",2026-01-02 03:04:05+02:00\n')
    a, b, c = (load(tmp_path / f"a.{x}")[0] for x in ("json", "jsonl", "csv"))
    assert a == b == c == Report("7", "It breaks", 'a, "b"\nc', datetime(2026, 1, 2, 1, 4, 5))


def test_bad_files_are_named(tmp_path, capsys):
    (tmp_path / "a.json").write_text('[{"x": 1}]')
    with pytest.raises(BadFile, match="no title column"):
        load(tmp_path / "a.json")
    (tmp_path / "b.jsonl").write_text("not json")
    assert main([str(tmp_path / "b.jsonl"), "--title", "x"]) == 2
    assert main([str(tmp_path / "gone.csv"), "--title", "x"]) == 2


def test_names_from_code_are_kept_whole_and_split():
    w = words("tabs.onMoved crashes in openTab()")
    assert "=tabs.onmoved" in w and "=opentab" in w and "crash" in w and "tab" in w


# C2: only older reports, and new ones join the pile
def test_a_report_is_never_matched_with_a_later_one_or_itself():
    seen = []
    for r, matches, _ in stream(reports("older"), reports("new"), 20):
        assert all(m.report.when < r.when and m.report.id != r.id for m in matches)
        seen.append({m.report.id for m in matches})
    assert {"160", "161", "162"} & (seen[1] | seen[2] | seen[3])


# C3: ranking
def test_made_up_twins_are_found():
    for r, matches, _ in stream(reports("older"), reports("new"), 3):
        if (t := MADE_UP["twins"].get(r.id)):
            assert t in [m.report.id for m in matches], r.title


# Hard case: the older report shares the exact name of the failing function and nothing else of note.
def test_a_shared_code_name_beats_everyday_words():
    ix = Index()
    d = datetime(2026, 1, 1)
    for n in range(40):
        ix.add(Report(f"x{n}", f"The page is slow when I open the list number {n}", "It is very slow every time I open it.", d))
    ix.add(Report("true", "Exception on save", "TypeError in mergeDraftStates", d))
    m, _ = find(ix, Report("new", "The page is broken when I open the list", "console: TypeError mergeDraftStates", datetime(2026, 1, 9)), 5)
    assert m[0].report.id == "true"


def test_nothing_in_common_gives_nothing():
    ix = Index()
    assert find(ix, Report("1", "anything")) == ([], 0.0)
    ix.add(Report("1", "Green parrots"))
    assert find(ix, Report("2", "Quarterly invoice"))[0] == []


# C4: strong or weak, and a reason
def test_strength_and_reasons():
    for _, matches, p in stream(reports("older"), reports("new"), 3):
        assert 0 <= p <= 1
        assert matches[0].why and matches[0].shared


def test_no_percentage_is_shown(tmp_path, capsys):
    f = tmp_path / "old.json"
    f.write_text(json.dumps(MADE_UP["older"]))
    assert main([str(f), "--title", "Shopping list has every item twice after sync"]) == 0
    out = capsys.readouterr().out
    assert re.search("STRONG MATCH|weak match", out) and "%" not in out


def test_command_line_json(tmp_path, capsys):
    f = tmp_path / "old.json"
    f.write_text(json.dumps(MADE_UP["older"]))
    assert main([str(f), "--title", "Shopping list has every item twice after sync", "--json", "--count", "2"]) == 0
    d = json.loads(capsys.readouterr().out)
    assert d[0]["matches"][0]["id"] == "118" and len(d[0]["matches"]) == 2


# C5 and C6
def test_demo_page_stands_alone(tmp_path):
    assert main(["demo", "--out", str(tmp_path / "p.html")]) == 0
    page = (tmp_path / "p.html").read_text()
    assert "Made-up reports" in page and not re.search(r'(?:src|href)="|https?://|@import', page)


def test_readme_numbers_match_the_recorded_result():
    readme = (ROOT / "README.md").read_text()
    d = json.loads((ROOT / "src/twinbug/data/result.json").read_text())
    for way in ("twinbug", "words_and_date", "words", "titles"):
        row = " | ".join(f"{d[p]['found'][way][k]}%" for p in ("firefox", "spark", "thunderbird_2023_on") for k in ("first", "top5"))
        assert row in readme, way
    for p in ("firefox", "spark", "thunderbird_2023_on"):
        assert f"{d[p]['likely']['right']}%" in readme
