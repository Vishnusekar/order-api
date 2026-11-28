#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}"

python3 -m unittest discover -s tests -p 'test_*.py'
kubectl apply --dry-run=client -f k8s/
python3 policies/validate_manifests.py k8s/
