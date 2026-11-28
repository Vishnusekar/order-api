#!/usr/bin/env bash
set -euo pipefail

base_url="${ORDER_API_URL:-http://127.0.0.1:8000}"
health_body="$(mktemp)"
order_body="$(mktemp)"
trap 'rm -f "${health_body}" "${order_body}"' EXIT

python3 - <<'PY'
from pathlib import Path

import yaml

deployment_path = Path("k8s/deployment.yaml")
with deployment_path.open("r", encoding="utf-8") as stream:
    deployment = yaml.safe_load(stream)

pod_spec = deployment["spec"]["template"]["spec"]
if pod_spec.get("terminationGracePeriodSeconds") != 30:
    raise SystemExit("Deployed probe assertion failed: termination grace period is not 30")
if pod_spec.get("containers") is None:
    raise SystemExit("Deployed probe assertion failed: no containers configured")
for container in pod_spec["containers"]:
    lifecycle = container.get("lifecycle") or {}
    if "preStop" in lifecycle:
        raise SystemExit("Deployed probe assertion failed: preStop hook is configured")
    for probe_name in ("livenessProbe", "readinessProbe"):
        http_get = container.get(probe_name, {}).get("httpGet", {})
        if http_get.get("path") != "/health" or http_get.get("port") != 8000:
            raise SystemExit(
                f"Deployed probe assertion failed: {probe_name} does not use GET /health"
            )
PY

health_status="$(curl --silent --show-error \
  --output "${health_body}" \
  --write-out '%{http_code}' \
  "${base_url}/health")"

if [[ "${health_status}" != "200" ]]; then
  printf 'Health check failed: HTTP %s\n' "${health_status}" >&2
  exit 1
fi

python3 - "${health_body}" <<'PY'
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as response:
    payload = json.load(response)

if payload != {"status": "healthy"}:
    raise SystemExit(
        f'Unexpected /health response: expected {{"status": "healthy"}}, got {payload}'
    )
PY

order_status="$(curl --silent --show-error \
  --header 'Content-Type: application/json' \
  --request POST \
  --data '{"product":"  Widget  ","quantity":2}' \
  --output "${order_body}" \
  --write-out '%{http_code}' \
  "${base_url}/orders")"

if [[ "${order_status}" != "201" ]]; then
  printf 'Order check failed: HTTP %s\n' "${order_status}" >&2
  exit 1
fi

python3 - "${order_body}" <<'PY'
import json
import sys
import uuid

with open(sys.argv[1], "r", encoding="utf-8") as response:
    payload = json.load(response)

if not isinstance(payload, dict):
    raise SystemExit(f"Unexpected /orders response: expected an object, got {payload}")

expected_fields = {"order_id", "product", "quantity", "status"}
if set(payload) != expected_fields:
    raise SystemExit(
        f"Unexpected /orders fields: expected {sorted(expected_fields)}, got {sorted(payload)}"
    )

try:
    uuid.UUID(payload["order_id"])
except (KeyError, TypeError, ValueError, AttributeError):
    raise SystemExit("Unexpected /orders order_id: expected a valid UUID")

if payload["product"] != "Widget":
    raise SystemExit(
        f'Unexpected /orders product: expected "Widget", got {payload["product"]!r}'
    )
if payload["quantity"] != 2:
    raise SystemExit(
        f"Unexpected /orders quantity: expected 2, got {payload['quantity']!r}"
    )
if payload["status"] != "created":
    raise SystemExit(
        f'Unexpected /orders status: expected "created", got {payload["status"]!r}'
    )
PY

printf 'Runtime validation passed: /health HTTP 200 and /orders HTTP 201\n'
