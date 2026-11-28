# Quickstart Validation

## Prerequisites

- Python 3.11 or newer
- Docker for container build and runtime validation
- Kubernetes client and cluster access for deployed validation
- A manifest lint/policy tool configured for this repository

## Install dependencies

```bash
python -m pip install -r requirements.txt
python -m pip install pytest httpx
```

## Run automated tests

```bash
pytest -q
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
docker build -t order-api:<approved-tag> .
kubectl apply -f k8s/
kubectl rollout status deployment/order-api
./scripts/runtime-validation.sh
```

The runtime validation script should verify `/health` and submit a valid order through the Kubernetes Service. It should confirm HTTP 201 and the complete successful response contract.

## Termination evidence

With a request in flight, terminate the Pod and observe:

- normal Service traffic stops routing to the terminating Pod,
- no preStop hook is configured,
- the application receives SIGTERM,
- accepted work finishes within 30 seconds,
- no accepted request is interrupted,
- Kubernetes records normal Pod termination.
