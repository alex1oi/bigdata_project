# Kubernetes manifests (Helm charts used for gold)

Copied from the course labs (modules 09 Polaris and 10 Trino). They contain no secret: credentials are read from Kubernetes secrets
(`polaris-s3`, `trino-polaris-oauth`) that you create in your own namespace with the course commands.

```bash
helm dependency update ./k8s/polaris && helm upgrade --install polaris ./k8s/polaris --wait
helm dependency update ./k8s/trino   && helm upgrade --install trino ./k8s/trino --wait
```
Quota is small (8 pods, 4 CPU): uninstall Trino (`helm uninstall trino`) when you are done.
See `docs/lauris-setup.md` for the order of the steps.
