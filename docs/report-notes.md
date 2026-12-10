# Report notes: gold layer, Polaris/Trino, verification (Lauris)

Everything below was run in the namespace `user-l-pepindalbieres-ece` on the Onyxia (Adaltas) cluster on 9-10 Dec 2026.
Figures marked **measured** come from a command run in that namespace; figures marked **estimate** are reasoning only.

## 1. Workflow

```mermaid
flowchart LR
  A[results.csv + shootouts.csv<br/>martj42, CC0] -->|aws s3 cp| B[(S3 bronze<br/>CSV)]
  B -->|Spark + Iceberg<br/>src/01_silver.py| C[(S3 silver<br/>Iceberg, Hadoop catalog)]
  C -->|CTAS, Spark<br/>src/01b_silver_to_polaris.py| D[(Polaris REST catalog<br/>silver tables)]
  D -->|Trino SQL + Python<br/>src/02_gold.sql, 02_gold.py| E[(Polaris gold<br/>home_advantage_by_decade<br/>elo_ranking, shootout_winners)]
  B -->|DuckDB, no Spark/Trino<br/>src/03_verify_duckdb.py| F{same numbers?<br/>elo_check.py + Trino gold}
  E --> F
```

Why the extra step bronze-silver-to-Polaris: Trino only reaches Iceberg through the Polaris REST catalog, and the silver
tables were written in a Hadoop-type catalog that the REST catalog cannot see. They are rewritten (CTAS) into Polaris.

## 2. Results (measured)

| Table | Rows |
|---|---|
| silver.results (since 2000-01-01) | 26,049 |
| silver.shootouts | 455 |
| gold.home_advantage_by_decade | 3 (2000s, 2010s, 2020s) |
| gold.elo_ranking | 322 teams |
| gold.shootout_winners (teams with >= 5 shootouts) | 77 |

Home win rate on non-neutral matches: 0.5093 (2000s, 7,116 matches), 0.5054 (2010s, 6,947), 0.5099 (2020s, 4,501).
Elo top 3 after the full run: Spain 2061, Argentina 2037, England 1975.
The independent check (`src/03_verify_duckdb.py`, DuckDB straight on the bronze CSV) gives the same rates, the same Elo top 10
(within 1 point) as `src/elo_check.py` (pandas), and identical values to the Trino gold tables: **VERIFICATION PASSED**.

## 3. Alternatives and own measurements

### Trino vs DuckDB (measured)
Same query (home-advantage rates, non-neutral matches since 2000), 5 runs each:
- Trino (coordinator only, 1 GiB limit, Polaris REST + S3): 1.69 s median (1.11 to 2.03 s).
- DuckDB reading the 3.6 MB CSV directly, including CSV parsing: 0.164 s median.

At this size DuckDB is about 10 times faster and needs no cluster. Trino pays for the catalog round trips and the query
planning, but gives what DuckDB on a file does not: a shared catalog with roles (Polaris RBAC), table versions
(Iceberg) and SQL for several users at once. That is why DuckDB is used as the independent check and Trino as the serving layer.

### CSV vs Iceberg/Parquet (measured, not like for like)
- Bronze `results.csv`: 3,776,581 bytes (50,093 rows, all years).
- Silver `results` Iceberg table: 683,789 bytes in 13 objects (26,049 rows since 2000, data + metadata).
The silver table holds only about half of the rows, so the real compression ratio is lower than the apparent 5.5x. The
whole Polaris warehouse (silver copy + 3 gold tables + metadata) is 1,189,479 bytes in 167 objects: many small files.

### Elo in SQL vs Python
The rating of a match depends on the ratings after the previous one, which is sequential. A recursive CTE over 26k rows would
hit Trino's recursion depth limit and gives no parallelism, so the matches are read in date order from Trino, the ratings are
computed in Python (same formula as `elo_check.py`), and the table is written back through Trino. Ties on the same date are
ordered by team names in Trino, by file order in the reference: the check shows this changes nothing within 1 point on the top 10.

## 4. What happens at 100x (estimate)

About 2.6 million matches, a CSV of roughly 380 MB and a silver table of about 70 MB (if the 5.5x ratio holds).
- DuckDB on one machine would still work (it handles files of several GB), no change needed.
- Trino as deployed (coordinator only, 400 MB query memory) would need real workers and more memory; the group-by queries
  are fine, the Python Elo loop is linear and would still run on one core.
- Small files (167 objects for 1.2 MB) would become a real cost: compaction of the Iceberg tables would be needed.
- The Spark job would need a real cluster instead of `local[2]` with 550 MB of driver memory.

## 5. Problems met and what they taught (measured events)

- Namespace quota (4 CPU limit, 4 GiB memory limit, 8 pods): half-started services from earlier launches blocked new ones. Fixed
  by deleting them; Spark, code-server, Polaris, PostgreSQL and Trino together need the limits to be shared carefully.
- The pod was killed (OOMKilled) while Spark ran; the memory limit had to be raised, then lowered again to fit Trino.
- Spark 4.3 in the pod cannot load the Iceberg runtime built for Spark 4.1: a separate virtualenv with PySpark 4.1 was used.
- The first Trino gold had home/draw/away rates of 0.5 / 0.2 / 0.3: `avg` over decimal values keeps one digit. Only the
  independent DuckDB check caught it. Fixed with double values.
- Polaris refused `DROP TABLE` for the Trino user; `CREATE OR REPLACE TABLE` works and makes the gold script re-runnable.
- Kubernetes injects a `TRINO_PORT` variable (`tcp://...`), which broke the first script version; our own variable names are prefixed.
- The Onyxia S3 keys and `~/.aws` are lost when the pod restarts: the profile is recreated from the session environment each time.

## 6. Limits to state in the report

- The Polaris credentials and S3 keys are session secrets: none is committed (`k8s/setup-namespace.sh` reads them from the environment).
- Silver was copied to Polaris once; a change in the Hadoop-catalog silver needs `src/01b_silver_to_polaris.py` to be run again.
- Gold is a snapshot rebuilt by `src/02_gold.py`, not an incremental pipeline.
