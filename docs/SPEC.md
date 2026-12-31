# twinbug: what it must do

**User:** someone who sorts new bug reports for a project with thousands of older ones.

1. It reads reports from CSV, JSON or JSON lines, with the column names that common trackers use, and names a file it can't read.
2. It searches only reports that are older than the new one, and new reports join the pile as they come.
3. It puts the older report about the same bug near the top, better than a plain word search does.
4. For each new report it says whether the first match is strong or weak, and why each one was picked. It doesn't present this as a probability.
5. `twinbug demo` runs offline in under a minute on made-up reports and writes one page with no outside parts.
6. It is scored once on projects and years that it was not fitted on, next to simple ways, and the README shows the numbers.

**Out of scope:** closing reports by itself, reading screenshots, logging in to a bug tracker, languages other than English.
