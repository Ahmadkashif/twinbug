# Data sources and licences

## GitBugs

- Source: https://huggingface.co/datasets/av9ash/GitBugs (also https://github.com/av9ash/gitbugs). Used: the Thunderbird, SeaMonkey, Firefox and Spark reports and their lists of known duplicates.
- Licence, quoted from that page: "This project is released under the **Creative Commons Attribution 4.0 International (CC BY 4.0)** license."
- Fetched: 2026-12-31, one download of each file with curl.
- In this repository: **no report**. The text was written by the projects' users. Only fitted weights (`src/twinbug/data/weights.json`) and total scores (`src/twinbug/data/result.json`) are here.

## Made-up reports

`src/twinbug/data/made-up.json` was written for the demo. The recipe app and its bugs don't exist.
