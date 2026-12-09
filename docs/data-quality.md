# Data quality (silver layer, run of 2026-12-09)

Source of the numbers: table `silver.dq_report`, produced by `src/01_silver.py` (output in `evidence/`).

| Check | Rows | Processing |
| ----- | ---: | ---------- |
| `results.csv` rows (all years) | 50 093 | Raw, 1872-2026 |
| Rows kept since 2000-01-01 | 26 049 | Filter on `match_date`: the question is about the modern period |
| Rows without score | 0 | Would be removed (none since 2000) |
| Duplicated key (date, home, away) | 0 | Deduplicated if any. The full file has 1 duplicated key before 2000 |
| Scores above 15 goals | 28 | Kept and flagged: real but extreme results (weak teams); reviewed in the gold layer |
| Home team equal to away team | 0 | - |
| Blank team names | 0 | Names are trimmed |
| Shootouts since 2000 | 455 | Filter on date |
| Shootouts without `first_shooter` | 243 (53 %) | Empty string converted to NULL, column not used by the gold layer |
| Shootouts whose winner is not one of the two teams | 0 | - |
| Shootouts without a matching row in `results` | 1 | Kept in silver, excluded by any join with results |
| Shootouts matching a match that was **not** a draw | 11 | Kept and flagged: needs a manual look (the score field may not follow the same rule for every tournament) |

## Types and conversions
- `date` (string) -> `match_date` (DATE); `home_score` and `away_score` (string) -> INT; `neutral` (TRUE/FALSE text) -> BOOLEAN.
- Added columns: `year`, `result` (home / away / draw).

## Known limits
- Team names are used as given: a nation that changed name over time would appear as two teams. Since 2000 this matters little but it is not checked.
- Elo ratings start at 1500 for every team in 2000: the first years are not reliable.
