# Team plan (group 13)

Authors: OUILLON Alexandre (GitHub `alex1oi`), PEPIN-D'ALBIERES Lauris (GitHub `lauris92150`).
Deadline: **Friday 11 December 2026** (-1 point per day of delay). Report (PDF, 4 pages max) sent by email.

## Project in one paragraph
International football results (CC0, `martj42/international_results`, files `results.csv` + `shootouts.csv`, 3.8 MB).
Question: *has the home advantage decreased since 2000, and which national teams are the strongest (Elo) and the best in penalty shootouts?*
Pipeline: bronze (raw CSV on S3) -> silver (Spark + Iceberg, cleaned, matches since 2000) -> gold (Trino on Polaris, aggregates) -> independent check (DuckDB / pandas).

## Split of the work

| Stage | Owner | Files | Evidence |
| ----- | ----- | ----- | -------- |
| Repo skeleton, README, bronze upload to S3 | Alexandre | `README.md`, `src/00_download_upload.sh` | `01_`..`03_` |
| Silver layer (Spark + Iceberg), data quality counts | Alexandre | `src/01_silver.py`, `docs/data-quality.md` | `04_`..`07_` |
| Polaris + Trino deployment manifests (copied from labs, no secret) | Alexandre | `k8s/polaris/`, `k8s/trino/` | `08_` |
| Gold layer (Trino SQL: home advantage by decade, Elo, shootouts) | Lauris | `src/02_gold.sql`, `src/02_gold.py` | `10_`..`14_` |
| Independent verification (DuckDB + pandas) | Lauris | `src/03_verify_duckdb.py`, `src/elo_check.py` | `15_`..`16_` |
| Report: workflow diagram, alternatives measured, 100x scaling | Lauris | `docs/report-notes.md` | - |
| Report: dataset, data quality, results, limits, final PDF + email | Alexandre | `docs/report-notes.md` | - |

Each person runs their part **in their own Onyxia namespace**, so every screenshot shows its owner's namespace and a date.
Evidence numbers are fixed per owner (01-09 Alexandre, 10-19 Lauris) to avoid collisions.

## Commit plan (at least 10, real dates, both authors)
Commit as soon as a step works, with your own git identity. No rewriting of history.

| # | Day | Author | Message |
| - | --- | ------ | ------- |
| 1 | Dec 9 | Alexandre | `chore: add repo skeleton and project plan` |
| 2 | Dec 9 | Alexandre | `feat(bronze): download dataset and upload raw files to S3` |
| 3 | Dec 9 | Alexandre | `docs: add README draft with dataset and S3 paths` |
| 4 | Dec 10 | Alexandre | `feat(silver): clean results and shootouts with Spark and Iceberg` |
| 5 | Dec 10 | Alexandre | `docs: record data quality issues with row counts` |
| 6 | Dec 10 | Lauris | `feat(k8s): adapt Polaris and Trino manifests to own namespace` |
| 7 | Dec 10 | Lauris | `feat(gold): home advantage by decade with Trino` |
| 8 | Dec 10 | Lauris | `feat(gold): Elo ranking and penalty shootout table` |
| 9 | Dec 10 | Lauris | `feat(verify): independent check with DuckDB` |
| 10 | Dec 11 | Lauris | `docs: report notes (workflow, alternatives, 100x)` |
| 11 | Dec 11 | Alexandre | `docs: add evidence screenshots` |
| 12 | Dec 11 | Alexandre | `docs: final README` |

## Rules
- One branch only: `main`. Always `git pull --rebase` before `git push`.
- Never commit secrets (AWS keys, Polaris credentials, `.env`), nor the `data/` folders.
- Screenshots must show the namespace (`user-...`) and the date/time. Without them they are not counted.
- Raw data must stay between 1 MB and 5 MB. We only keep `results.csv` and `shootouts.csv` (3.8 MB).
