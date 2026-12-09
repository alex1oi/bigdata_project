#!/usr/bin/env bash
# Bronze layer: download the raw CSV files (CC0, martj42/international_results) and upload them unchanged to S3.
set -euo pipefail
BUCKET="${LAB_BUCKET_NAME:-$KUBERNETES_NAMESPACE}"
BASE="https://raw.githubusercontent.com/martj42/international_results/master"
mkdir -p data/raw
for f in results shootouts; do
  curl -fsSL -o "data/raw/$f.csv" "$BASE/$f.csv"
done
echo "download date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
ls -l data/raw
wc -l data/raw/*.csv
aws s3 --profile default cp data/raw/results.csv "s3://$BUCKET/project/bronze/results/results.csv"
aws s3 --profile default cp data/raw/shootouts.csv "s3://$BUCKET/project/bronze/shootouts/shootouts.csv"
aws s3 --profile default ls "s3://$BUCKET/project/" --recursive --human-readable
