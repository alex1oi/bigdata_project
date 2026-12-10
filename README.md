# Big Data project - International football results (group 13)

## Authors
- OUILLON Alexandre
- PEPIN-D'ALBIERES Lauris

## Prerequisites
- Onyxia `vscode-pyspark` service (image `py3.13.15-spark4.1.1`), limits 2 CPU / 2000 Mi, quota 4 CPU / 8 pods.
- Valid S3 profile `default` (Onyxia, Data storage, S3 Profile Details), valid for about 12 h; `aws`, `kubectl`, `helm`.
- Network access to GitHub and Maven Central.

## Dataset
- Name: International football results 1872-2026 (`results.csv`, `shootouts.csv`).
- URL: https://github.com/martj42/international_results - License: CC0 1.0.
- Downloaded: 2026-12-09 - Size: 3.6 MiB + 30 KiB (3.8 MB): 50 093 matches, 734 shootouts. Silver keeps 2000 onward.

## Problem statement
Has the home advantage in international football decreased since 2000? Which national teams are the strongest (Elo rating) and which win the most penalty shootouts? The answer is built by a bronze, silver and gold pipeline (Spark, Iceberg, Polaris, Trino) and checked independently with DuckDB and pandas.

## S3 paths
- Raw: `s3://user-a-ouillon-ece/project/bronze/{results/results.csv,shootouts/shootouts.csv}`
- Silver (Iceberg, Hadoop catalog): `s3://user-a-ouillon-ece/project/warehouse/silver/{results,shootouts,dq_report}`
- Silver copy and gold (Iceberg, Polaris catalog `user-l-pepindalbieres-ece`): `s3://user-l-pepindalbieres-ece/warehouse/` (schemas `silver` and `gold`: `home_advantage_by_decade`, `elo_ranking`, `shootout_winners`)

## Reproduction
```bash
git clone https://github.com/alex1oi/bigdata_project.git && cd bigdata_project
bash src/00_download_upload.sh            # bronze: CSV -> S3 (about 10 s)
python3 src/01_silver.py                  # silver: Spark + Iceberg (about 70 s; optional: SPARK_DRIVER_MEM=450m if the pod is short on memory)
bash k8s/setup-namespace.sh               # secrets and ConfigMap for the charts
helm dependency update ./k8s/polaris && helm upgrade --install polaris ./k8s/polaris --wait
bash k8s/polaris-credentials.sh           # Polaris dev credential -> Secret (nothing printed)
helm dependency update ./k8s/trino && helm upgrade --install trino ./k8s/trino --wait
python3 src/01b_silver_to_polaris.py      # silver copied to Polaris (needs PySpark 4.1 in a venv, see report notes)
python3 src/02_gold.py                    # gold tables with Trino + Elo
aws s3 cp s3://$KUBERNETES_NAMESPACE/project/bronze/results/results.csv .
python3 src/03_verify_duckdb.py results.csv    # independent check: prints VERIFICATION PASSED
```
Restart: scripts are idempotent (`createOrReplace`, `CREATE OR REPLACE TABLE`). After 12 h refresh the S3 profile and rerun `k8s/setup-namespace.sh`. Free quota with `helm uninstall trino`.
More: `docs/data-quality.md` (row counts), `docs/report-notes.md` (measurements), `docs/team-plan.md` (split).
Evidence (namespace and date visible): `01`-`03` Alexandre (`user-a-ouillon-ece`), `10`, `12`, `15` Lauris (`user-l-pepindalbieres-ece`).
