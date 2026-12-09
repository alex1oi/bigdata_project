# Big Data project - International football results

## Authors
- OUILLON Alexandre
- PEPIN-D'ALBIERES Lauris (group 13)

## Prerequisites
- Onyxia account with the `vscode-pyspark` service (Spark 4.1.1, image `py3.13.15-spark4.1.1`), 2 CPU / 2000 Mi limits.
- Valid S3 profile `default` (Onyxia, Data storage, S3 Profile Details), `aws` CLI, internet access to GitHub and Maven Central.
- For gold: Polaris and Trino deployed with the manifests of `k8s/` (course modules 09 and 10).

## Dataset
- Name: International football results from 1872 to 2026 (`results.csv`, `shootouts.csv`).
- URL: https://github.com/martj42/international_results
- License: CC0 1.0 (public domain).
- Downloaded: 2026-12-09. Size: 3.6 MiB + 30 KiB (3.8 MB), 50 093 matches and 734 shootouts. Only 2000 onward is kept in silver.

## Problem statement
Has the home advantage in international football decreased since 2000? Which national teams are the strongest (Elo rating) and which win the most penalty shootouts? Results are computed in the gold layer and checked independently with DuckDB and pandas.

## S3 paths (bucket `user-a-ouillon-ece`)
- Raw: `s3://user-a-ouillon-ece/project/bronze/results/results.csv`, `.../bronze/shootouts/shootouts.csv`
- Processed (Iceberg): `s3://user-a-ouillon-ece/project/warehouse/silver/{results,shootouts,dq_report}`
- Gold (Trino/Polaris): `s3://<bucket>/project/warehouse/gold/` (see `docs/team-plan.md`)

## Reproduction
```bash
git clone https://github.com/alex1oi/bigdata_project.git && cd bigdata_project
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"        # S3 profile must be fresh (about 12 h)
bash src/00_download_upload.sh                         # bronze: CSV -> S3
python3 src/01_silver.py                               # silver: Spark + Iceberg (about 2 min)
# gold and checks: see docs/team-plan.md and docs/lauris-setup.md
python3 src/elo_check.py data/raw/results.csv          # independent pandas check
```
Restart: all scripts are idempotent (`createOrReplace`, `aws s3 cp`). If Spark dies with a connection error, memory is too low: stop other processes.
Data quality counts: `docs/data-quality.md`. Evidence screenshots: `evidence/`.
