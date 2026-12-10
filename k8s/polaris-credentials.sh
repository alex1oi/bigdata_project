#!/usr/bin/env bash
# Read the 'dev' principal credentials printed once by the polaris-bootstrap job and store them
# in the trino-polaris-oauth Secret (POLARIS_DEV_CREDENTIAL=id:secret). Nothing is printed.
set -euo pipefail
CRED=$(kubectl logs job/polaris-bootstrap | python3 -c '
import sys, json
for l in sys.stdin:
    l = l.strip()
    if l.startswith("{") and "\"principal\":\"dev\"" in l:
        c = json.loads(l)["credentials"]
        print(c["clientId"] + ":" + c["clientSecret"]); break
')
[ -n "$CRED" ] || { echo "dev credentials not found in the job log" >&2; exit 1; }
kubectl create secret generic trino-polaris-oauth --from-literal=POLARIS_DEV_CREDENTIAL="$CRED" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
umask 077; printf '%s' "$CRED" > ~/work/.polaris_dev_cred
echo "trino-polaris-oauth updated"
