# Status

**State:** done.

**Tests:** `uv run pytest` from a clean copy: `12 passed in 0.15s`.

**Demo:** `uv run twinbug demo`, offline, about a second, writes `demo/index.html`.

| Criterion | Evidence |
|---|---|
| 1. Reads CSV, JSON, JSON lines; names bad files | `test_csv_json_and_json_lines_give_the_same_reports`, `test_bad_files_are_named` |
| 2. Searches only older reports | `test_a_report_is_never_matched_with_a_later_one_or_itself` |
| 3. Puts the twin near the top | `test_made_up_twins_are_found`, and the final score |
| 4. Strong or weak, with reasons | `test_strength_and_reasons`, `test_no_percentage_is_shown` |
| 5. Offline demo | `test_demo_page_stands_alone`, page viewed at 1100 and 500 pixels wide |
| 6. One score on projects and years set aside | `src/twinbug/data/result.json`, `study/frozen.sha256`, `test_readme_numbers_match_the_recorded_result` |

Hard case: `test_a_shared_code_name_beats_everyday_words`.

**Known gaps**

- A "strong match" is often wrong: right 30.4% of the time on Firefox and 2.5% on Spark.
- After the final score, the percentage that was shown to users was replaced by "strong" or "weak". The order of the reports did not change, and nothing was scored again.
- The lead over a word search that prefers newer reports is small: 2.6 to 5.8 points for the first place.
- In 16 to 18 of 100 cases the twin is not among the 60 candidates.
