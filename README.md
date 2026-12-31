# twinbug

People often report a bug that someone has already reported. Before someone reads a new bug report, twinbug lists the older reports most likely to be about the same bug.

![New made-up reports, each next to the older reports that look most like it](demo/screenshot.png)

## Quick start

```sh
uv run twinbug demo                                   # made-up reports, writes demo/index.html
uv run twinbug reports.csv --title "Crash when I open a tab"
uv run twinbug reports.csv --new todays.json --json
```

Reports can be CSV, a JSON list or JSON lines. It looks for the usual column names, such as `title` or `summary`, `body` or `description`, and `created`.

## How it works

1. **Search.** A word search (BM25) picks 60 older reports. Words in a title count three times.
2. **Compare.** Nine clues are worked out for each one, such as how well the titles cover each other, whether they share a rare word (often a name from the code), and how many days lie between them.
3. **Order.** A few fitted weights turn the clues into one order. The words that both reports share are shown as the reason.

No language model. The weights are in the package and it runs without any other package.

## Measured results

The weights were fitted on Thunderbird reports from before 2023. The code was then frozen (`study/frozen.sha256`) and scored once on Firefox, Spark and later Thunderbird reports. Each report could only be matched with reports that were older at the time. The numbers show how often a true twin came first, or among the first five.

| Way | Firefox, first | Firefox, first five | Spark, first | Spark, first five | Thunderbird from 2023, first | Thunderbird from 2023, first five |
|---|---|---|---|---|---|---|
| twinbug | 42.1% | 62.5% | 53.1% | 73.7% | 49.4% | 70.6% |
| Word search, newer first | 39.5% | 59.6% | 47.3% | 70.2% | 43.9% | 69.0% |
| Word search (BM25) | 34.9% | 56.3% | 43.5% | 63.0% | 36.0% | 58.1% |
| Titles only | 28.4% | 49.2% | 37.0% | 56.9% | 25.4% | 47.1% |

There were 2,976 reports with an older twin for Firefox, 262 for Spark and 1,240 for Thunderbird.

- Much of the gain comes from one simple idea: prefer newer reports. Over a word search that does the same, twinbug leads by 2.6 points on Firefox for the first place (95% range 1.4 to 3.7), 5.8 on Spark (1.9 to 9.5) and 5.5 on Thunderbird (3.5 to 7.4).
- For the first five on Thunderbird the lead is 1.6 points, and it may be nothing (-0.1 to 3.1).

**A strong match is not proof.** The first match was a true twin in 30.4% of the strong matches on Firefox, 46.0% on Thunderbird and 2.5% on Spark, where only 262 of 20,275 reports have a marked twin. An earlier version showed this strength as a percentage. The final score showed that the percentage was far too high on other projects, so it now says only "strong" or "weak". The order of the reports, and so the table, did not change.

## Limits

- It always shows its best guesses, also for the many reports that have no twin. Someone has to look.
- In 16 to 18 of 100 cases the true twin was not among the 60 reports from the first search, so it could not be found.
- Only marked twins count as right. Some "wrong" answers may be twins that nobody marked.
- Two reports that describe the same bug in different words are hard for it.
- Tested on English reports from three software projects.

## Data

GitBugs, CC BY 4.0. The text was written by the projects' users, so no report is in this repository. The demo uses made-up ones. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Repeat the study

Download the Thunderbird, Firefox and Spark reports and their duplicate lists from [GitBugs](https://huggingface.co/datasets/av9ash/GitBugs) into `data/` as `tb.csv`, `tb-pairs.csv`, `ff.csv`, `ff-pairs.csv`, `spark.csv` and `spark-pairs.csv`. Then:

```sh
uv run --group study python scripts/study.py      # about half an hour
```

`scripts/fit.py` makes the weights again.

MIT licence for the code.
