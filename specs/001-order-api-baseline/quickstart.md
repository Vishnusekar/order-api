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

For a manual SIGTERM qualification, first prove the server has accepted and begun
processing a held request. Do not use a request-rate limiter alone, because it can
also throttle the upload. With a request confirmed in flight, terminate the Pod and observe:

- normal Service traffic stops routing to the terminating Pod,
- no preStop hook is configured,
- the application receives SIGTERM,
- accepted work finishes within 30 seconds,
- no accepted request is interrupted,
- Kubernetes records normal Pod termination.

Record the in-flight request evidence, Pod/Service state, `kubectl` events, and
application shutdown logs together. The current repository does not claim T035
complete until that in-flight acceptance is demonstrated.
