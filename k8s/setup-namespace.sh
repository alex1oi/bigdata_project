#!/usr/bin/env bash
# Prepare the secrets and the ConfigMap read by the Polaris and Trino charts, in YOUR namespace.
# Nothing is printed and nothing is committed: values come from the Onyxia session environment.
set -euo pipefail
NS="${KUBERNETES_NAMESPACE:?run this inside your Onyxia service}"

# S3 keys of the Onyxia session (temporary, refresh this script when they expire).
kubectl create secret generic polaris-s3 \
  --from-literal=AWS_ACCESS_KEY_ID="$AWS_ACCESS_KEY_ID" \
  --from-literal=AWS_SECRET_ACCESS_KEY="$AWS_SECRET_ACCESS_KEY" \
  --from-literal=AWS_SESSION_TOKEN="${AWS_SESSION_TOKEN:-}" \
  --dry-run=client -o yaml | kubectl apply -f - > /dev/null

# Polaris root secret: generated once, then kept.
kubectl get secret polaris-credential > /dev/null 2>&1 || kubectl create secret generic polaris-credential \
  --from-literal=POLARIS_ROOT_SECRET="$(head -c 24 /dev/urandom | base64 | tr -d '/+=')" > /dev/null

# Catalog name = namespace name, warehouse = s3://<namespace>/warehouse/.
kubectl create configmap polaris-config \
  --from-literal=POLARIS_CATALOG="$NS" \
  --from-literal=POLARIS_BASE_LOCATION="s3://$NS/warehouse/" \
  --from-literal=POLARIS_CLIENT_ID=root \
  --from-literal=POLARIS_REALM=POLARIS \
  --from-literal=POLARIS_URI=http://polaris:8181 \
  --from-literal=POLARIS_MGMT_URI=http://polaris-mgmt:8182 \
  --from-literal=S3_ENDPOINT="https://${AWS_S3_ENDPOINT}/" \
  --dry-run=client -o yaml | kubectl apply -f - > /dev/null
echo "namespace $NS ready: polaris-s3, polaris-credential, polaris-config"
