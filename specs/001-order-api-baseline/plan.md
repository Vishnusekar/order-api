# Implementation Plan: Order API Baseline

**Branch**: `001-order-api-baseline` | **Date**: 2026-11-28 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-order-api-baseline/spec.md`

## Summary

Complete the existing minimal FastAPI service so it strictly validates order input, returns HTTP 201, and provides the approved health contract. Add declarative Kubernetes deployment assets with non-root security, resource limits, liveness/readiness probes, a Service, and reproducible validation. Preserve the existing process model and in-memory, ephemeral orders.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: FastAPI 0.165.0, Pydantic 2.14.4, Uvicorn 0.54.0, PyYAML 6.0.4

**Storage**: None; orders are ephemeral and not stored

**Testing**: Python 3 `unittest` tests; live HTTP integration checks with the pinned Uvicorn and standard-library `urllib`/`curl`; `kubectl apply --dry-run=client` and a repository-owned Python manifest-policy check using pinned PyYAML

**Target Platform**: Linux containers on Kubernetes

**Project Type**: Minimal REST web service

**Performance Goals**: Demonstration-scale throughput; no numeric throughput target is specified

**Constraints**: Non-root container, no privilege escalation, no added Linux capabilities, CPU/memory requests and limits, graceful SIGTERM drain, no dependency changes beyond the existing pinned `requirements.txt`

**Scale/Scope**: Two existing API endpoints, one container Deployment, one Kubernetes Service

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- Specification source and feature baseline: PASS
- Minimal FastAPI/Python architecture: PASS
- Automated tests: PASS as planned
- Container security: PASS as planned
- Resource requests and limits: PASS as planned
- Graceful shutdown: PASS as planned
- Kubernetes probes and traffic removal: PASS as planned
- Reproducible deployment: PASS as planned
- Observability: PASS as planned; structured output will avoid sensitive data
- API additive-only contract: PASS

## Project Structure

### Documentation (this feature)

```text
specs/001-order-api-baseline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── openapi.yaml
└── tasks.md
```

### Source Code (repository root)

```text
app/
└── main.py

tests/
├── unit/
├── integration/
└── contract/

k8s/
├── deployment.yaml
└── service.yaml

policies/
└── validate_manifests.py

scripts/
├── validate.sh
└── runtime-validation.sh

Dockerfile
requirements.txt
```

**Structure Decision**: Retain the existing single-module FastAPI layout. Add focused test directories and declarative Kubernetes assets. Use Python `unittest` and standard-library HTTP clients so no test framework or HTTP client package is introduced. Use a small repository-owned Python manifest checker backed by pinned PyYAML plus `kubectl apply --dry-run=client`; do not add OPA/Rego or a separate policy dependency unless the project later requires capabilities beyond these checks.

## Validation Tooling and Commands

All commands use the existing pinned dependency set. Install and test locally with:

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -p 'test_*.py'
```

Build and validate the container and manifests with tools already present in the environment:

```bash
docker build --tag order-api:local .
kubectl apply --dry-run=client -f k8s/
python3 policies/validate_manifests.py k8s/
```

Deploy and verify runtime behavior with:

```bash
kubectl apply -f k8s/
kubectl rollout status deployment/order-api --timeout=120s
./scripts/runtime-validation.sh
```

The runtime script will use `curl` to verify `GET /health` and `POST /orders`. It will confirm HTTP 200 and `{"status":"healthy"}`, or HTTP 201 with a valid UUID, normalized product, submitted quantity, and `created` status. No persistent order lookup is required.

OPA/Rego is not assumed or planned. The manifest checker will assert the scoped security and resource requirements in this feature, and `kubectl` will perform client-side syntax validation. A separate policy engine would be necessary only if the repository adopts policy rules requiring it; that is a decision requiring approval.

## Post-Design Constitution Re-check

- Specification-Driven Delivery: PASS; all design artifacts trace to the approved feature specification.
- Automated Testing and Validation: PASS; unit, integration, contract, manifest, policy, and runtime validation are included.
- Security by Default: PASS; non-root, no privilege escalation, dropped capabilities, and resources are required.
- Reliability and Graceful Shutdown: PASS; Uvicorn SIGTERM handling, 30-second termination grace, and existing health semantics are retained.
- Observability: PASS; diagnostic logging is scoped to startup, shutdown, request outcomes, and failures without secret or body logging.
- Reproducible Deployments: PASS; the plan requires pinned dependencies, Docker/Kubernetes assets, configurable image tagging, and clean validation.
- Minimal dependencies and additive contracts: PASS.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | The proposed design conforms to the constitution and specification | Not applicable |
