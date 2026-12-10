# Lauris: set up and start working

Everything below is done in your own Onyxia service `vscode-pyspark` (your namespace `user-...`).
Read `docs/team-plan.md` first: it gives the split, the evidence numbers and the commit plan.

## 1. Git identity and clone
```bash
git config --global user.name "Lauris Pepin-D'albieres"
git config --global user.email "<your school email>"
cd ~/work
git clone https://github.com/alex1oi/bigdata_project.git
cd bigdata_project
```
Push with **your own** GitHub account (`lauris92150`, you are a collaborator). When the first `git push` asks for authentication,
sign in to GitHub from VS Code (Accounts icon, bottom left, then "Sign in with GitHub") with your account and validate the device code in your browser.

## 2. Environment
Onyxia, tab "Data storage", "S3 Profile Details": copy the script and run it in the terminal (the keys are temporary, about 12 h; redo it if you get `ExpiredToken`/`InvalidAccessKeyId`).
Then:
```bash
export LAB_BUCKET_NAME="$KUBERNETES_NAMESPACE"
aws s3 --profile default ls "s3://$LAB_BUCKET_NAME/"
```

## 3. Reproduce bronze and silver in your namespace
You need the data in your own bucket to work on gold. Alexandre's scripts do it in a few minutes:
```bash
bash src/00_download_upload.sh      # raw CSV -> s3://$LAB_BUCKET_NAME/project/bronze/
spark-submit src/01_silver.py       # bronze -> Iceberg tables silver.results, silver.shootouts
```
Check with `aws s3 --profile default ls "s3://$LAB_BUCKET_NAME/project/" --recursive`, then take screenshot `10_s3_bucket.png`.

## 4. Deploy Polaris and Trino (needed for gold)
Manifests are in `k8s/polaris/` and `k8s/trino/` (from course modules 09 and 10). Follow the course labs
`09.polaris/lab-1-deployment.md` and `10.trino/lab-1-deployment.md`.
Your quota is small (4 CPU, 8 pods): deploy only what you need and uninstall Trino when you are done.

## 5. Your tasks
1. `src/02_gold.sql` (run from `src/02_gold.py` with the Trino Python client):
   - `gold.home_advantage_by_decade`: for non-neutral matches since 2000, home win / draw / away win rate per decade.
   - `gold.elo_ranking`: Elo (start 1500, K = 30, home advantage 100 points on non-neutral ground).
   - `gold.shootout_winners`: shootouts won / played per team, with at least 5 shootouts.
2. `src/03_verify_duckdb.py`: recompute the same numbers with DuckDB, and compare with `src/elo_check.py` (pandas). Same numbers = verified result. Screenshot `15_verification.png`.
3. Report material in `docs/report-notes.md`: workflow diagram, alternatives considered with **your own measurements**
   (for example Trino vs DuckDB query time, CSV vs Parquet size), and what would change with a dataset 100 times larger.

## 6. Commit often
```bash
git pull --rebase
git add src/02_gold.sql src/02_gold.py
git commit -m "feat(gold): home advantage by decade with Trino"
git push
```
Never commit `data/`, keys or tokens. Screenshots go to `evidence/` named `10_...`, `11_...` and must show the namespace and the date/time.

## 7. If something is blocked
- Onyxia slow or down: wait, retry, then tell Alexandre.
- Quota error ("exceeded quota"): delete unused pods or uninstall Polaris/Trino when not needed.
- Parquet/Iceberg question: ask Alexandre, he built the silver layer.
