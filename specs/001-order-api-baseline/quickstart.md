# Quickstart Validation

## Prerequisites

- Python 3.11 or newer
- Docker for container build and runtime validation
- Kubernetes client and cluster access for deployed validation
- Kubectl support for declarative apply and Kustomize

## Install dependencies

```bash
python3 -m pip install -r requirements.txt
```

## Run automated tests

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 policies/validate_manifests.py k8s/
kubectl apply --dry-run=client -f k8s/
```

The repository validation entry point runs the unittest suite, Kubernetes dry-run,
and manifest policy check:

```bash
./scripts/validate.sh
```

Expected outcome:

- Valid health and order requests pass.
- Invalid representations, whitespace-only products, and unexpected fields return 422.
- Repeated valid order requests produce distinct UUID values.
- Manifest lint and policy checks pass.

## Run locally

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
curl http://127.0.0.1:8000/health
curl -i -X POST http://127.0.0.1:8000/orders \
  -H 'Content-Type: application/json' \
  -d '{"product":"  Widget  ","quantity":2}'
```

Expected:

- `/health` returns 200 with `{"status":"healthy"}`.
- `/orders` returns 201 and a response with `order_id`, normalized `product="Widget"`, `quantity=2`, and `status="created"`.

## Build and deploy

```bash
docker build --tag order-api:local .
kubectl apply -k .
kubectl rollout status deployment/order-api --timeout=120s
```

For a local image on a Docker-based minikube cluster, load the image before applying:

```bash
minikube image load order-api:local
kubectl apply -k .
```

After deployment, set the runtime target and run the curl-based contract check:

```bash
kubectl port-forward service/order-api 18080:80
ORDER_API_URL=http://127.0.0.1:18080 ./scripts/runtime-validation.sh
```

The runtime validation script verifies `/health` returns HTTP 200 with
`{"status":"healthy"}` and `/orders` returns HTTP 201 with `order_id`,
normalized `product`, submitted `quantity`, and `status="created"`.
Use `kubectl apply --dry-run=client -f k8s/` or `kubectl apply --dry-run=client -k .`
for manifest validation when a cluster is not needed.

## Termination evidence

Run the reproducible, isolated SIGTERM demonstration against the deployed image:

```bash
./scripts/termination-drain-validation.sh
```

The script creates a temporary two-replica test Deployment and Service in the
current namespace. Test-only middleware, mounted from a ConfigMap, holds a fully
uploaded `/orders` request for 18 seconds and logs when processing starts and
completes. A separate client Pod keeps the request connection alive while the
target Pod is deleted. The script verifies that the target is no longer a ready
EndpointSlice endpoint, makes eight new requests through the temporary Service
to confirm they reach only the surviving Pod, and checks that the original
request receives HTTP 201 within the 30-second grace period.

The EndpointSlice and Service checks cover new traffic only; the held request
uses a direct Pod connection, and its separate HTTP 201 response is the evidence
that accepted work drained. This isolates Uvicorn's active-request shutdown
behavior and does not model every application workload or external proxy.

The production Deployment, API routes, and `GET /health` contract are not
modified. No `preStop` hook is used. Kubernetes events, EndpointSlice state,
Pod details, client response/failure, application logs, and timing records are
written to the printed evidence directory (under `${TMPDIR:-/tmp}` by default).
Set `ORDER_API_IMAGE` to select an image explicitly or `DRAIN_EVIDENCE_DIR` to
choose an evidence location.
