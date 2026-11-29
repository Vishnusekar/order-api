# Order API

Order API is a minimal FastAPI demonstration for specification-driven
development, AI-assisted engineering, Kubernetes deployment, and
SRE/DevOps guardrails. The implementation exposes a health endpoint and an
order-creation contract while keeping data in memory and out of scope for
persistence, authentication, payments, and external integrations.

The repository's authoritative requirements are
[specs/order-api.md](specs/order-api.md). The baseline design and its API
contract are also documented under
[specs/001-order-api-baseline/](specs/001-order-api-baseline/).

## Project structure

```text
app/
  main.py                  FastAPI application, request models, routes, and lifespan
tests/
  unit/                    Direct application and manifest-policy behavior
  integration/             HTTP behavior against a running Uvicorn process
  contract/                API contract examples
specs/
  order-api.md             Authoritative functional and non-functional requirements
  001-order-api-baseline/  Baseline specification, plan, tasks, data model, and OpenAPI contract
k8s/
  deployment.yaml          Non-root Deployment, probes, resources, and termination settings
  service.yaml             ClusterIP Service from port 80 to container port 8000
policies/
  validate_manifests.py    Declarative Kubernetes manifest policy validator
scripts/
  validate.sh              Test, Kubernetes dry-run, and policy validation entry point
  runtime-validation.sh    Deployed HTTP health and order contract checks
  termination-drain-validation.sh
                           Isolated SIGTERM in-flight request validation
.github/skills/            Specification-Driven Development skill definitions
Dockerfile                 Python 3.12 container running as UID/GID 10001
kustomization.yaml         Configures the order-api image name and local tag
```

## Architectural flow

```mermaid
flowchart TD
    Spec["specs/order-api.md<br/>requirements"] --> Skills[".github/skills + Copilot instructions<br/>SDD workflow and guardrails"]
    Skills --> App["app/main.py<br/>FastAPI routes and validation"]
    App --> Tests["tests/<br/>unit, integration, and contract"]
    K8s["k8s/<br/>Deployment and Service"] --> Policy["policies/validate_manifests.py<br/>manifest rules"]
    Tests --> Validate["scripts/validate.sh"]
    Policy --> Validate
    Validate --> DryRun["kubectl client dry-run"]
    App --> Image["Dockerfile<br/>non-root container"]
    Image --> Deployment["Kubernetes Deployment<br/>probes, resources, security"]
    Deployment --> Service["Kubernetes Service<br/>port 80 to 8000"]
    Service --> Runtime["scripts/runtime-validation.sh<br/>live API checks"]
    Deployment --> Drain["scripts/termination-drain-validation.sh<br/>SIGTERM drain check"]
```

In the diagram, specification and skill files guide implementation; automated
tests and manifest policy checks gate validation; and the Docker image is
deployed behind a Kubernetes Service and verified at runtime. The drain test
checks termination behavior separately from ordinary request validation.

1. **Specify:** [specs/order-api.md](specs/order-api.md) defines the API,
   validation, security, resource, health, deployment, and shutdown
   requirements.
2. **Implement:** [app/main.py](app/main.py) creates a FastAPI application
   with strict Pydantic request validation. `/health` returns the service
   health, while `/orders` trims and validates `product`, validates positive
   integer `quantity`, and generates a UUID for each accepted order.
3. **Test:** Unit, integration, contract, and manifest-policy tests verify
   normalization, HTTP status codes, UUID creation, Kubernetes rules, and
   failure cases.
4. **Validate:** [scripts/validate.sh](scripts/validate.sh) runs Python tests,
   `kubectl apply --dry-run=client`, and the manifest policy validator.
5. **Package:** [Dockerfile](Dockerfile) installs dependencies, copies the
   application, and starts Uvicorn as a non-root user.
6. **Deploy:** [k8s/deployment.yaml](k8s/deployment.yaml) runs one replica
   with `/health` liveness/readiness probes, resource requests and limits,
   dropped capabilities, disabled privilege escalation, and a 30-second
   termination grace period. [k8s/service.yaml](k8s/service.yaml) exposes port
   80 and targets container port 8000.
7. **Runtime-check:** [scripts/runtime-validation.sh](scripts/runtime-validation.sh)
   verifies a live deployment's health and order responses.
8. **Drain-check:** [scripts/termination-drain-validation.sh](scripts/termination-drain-validation.sh)
   verifies that in-flight work completes and new traffic stops reaching a
   terminating Pod.

The application has no database or persistent order store. Each valid
`POST /orders` creates an in-memory response only and returns it immediately.

## Skills and skill structure

The repository includes repository-level Copilot instructions and
Spec Kit workflow skills under [.github/](.github/). Copilot instructions
keep changes tied to the specification and enforce security, reliability,
testing, and incremental-review practices.

Each skill is an individual directory with a `SKILL.md` file:

```text
.github/skills/
  speckit-constitution/SKILL.md
  speckit-specify/SKILL.md
  speckit-clarify/SKILL.md
  speckit-plan/SKILL.md
  speckit-tasks/SKILL.md
  speckit-implement/SKILL.md
  speckit-checklist/SKILL.md
  speckit-analyze/SKILL.md
  speckit-converge/SKILL.md
```

A skill file starts with YAML metadata (`name`, `description`, `compatibility`,
and optional metadata), followed by workflow instructions. The skills cover
the baseline lifecycle from project constitution and feature specification,
through clarification, planning, task generation, implementation,
checklists, cross-artifact analysis, and convergence with the existing
codebase. Repository instructions remain the higher-level source of
engineering rules for this project.

## Reproduce the approach

Use this repository as a small example of carrying a requirement from
specification through implementation, validation, and deployment. To apply
the same approach to another service:

1. **Write the behavior first.** Define the API contract, invalid-input
   behavior, operational requirements, and explicit out-of-scope items in a
   spec. Keep the spec authoritative.
2. **Plan before coding.** Capture design decisions, data shapes, and
   implementation tasks alongside the spec. The artifacts in
   [specs/001-order-api-baseline/](specs/001-order-api-baseline/) show one
   example.
3. **Implement and test the contract.** Keep request validation close to the
   API model and add focused unit, integration, and contract tests for valid
   and invalid behavior.
4. **Turn operational requirements into checks.** Encode manifest policies
   and add deployment probes, resources, security context, and termination
   behavior. Test both a passing manifest and representative failures.
5. **Package and verify the running service.** Build a non-root image, deploy
   declaratively, then verify HTTP behavior and shutdown behavior against the
   deployed workload.

### Try it in this repository

Prerequisites: Python 3.11+, Docker, and `kubectl` (plus access to a
Kubernetes cluster for deployment steps).

```bash
# 1. Create an isolated Python environment and install pinned dependencies.
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# 2. Run tests, client-side Kubernetes dry-run, and manifest policy checks.
PATH="$PWD/.venv/bin:$PATH" bash scripts/validate.sh

# 3. Start the API locally; use another terminal for the curl examples below.
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bash
curl http://127.0.0.1:8000/health
curl -i -X POST http://127.0.0.1:8000/orders \
  -H 'Content-Type: application/json' \
  -d '{"product":"  Widget  ","quantity":2}'
```

Then build and deploy. Make sure the cluster can access the image. For
Minikube, load the local image before applying the manifests:

```bash
docker build --tag order-api:local .
```

```bash
# Minikube only:
minikube image load order-api:local

# Deploy to the current Kubernetes context:
kubectl apply -k .
kubectl rollout status deployment/order-api --timeout=120s
kubectl port-forward service/order-api 18080:80
```

In another terminal, run the live checks:

```bash
ORDER_API_URL=http://127.0.0.1:18080 ./scripts/runtime-validation.sh
./scripts/termination-drain-validation.sh
```

The termination validation creates temporary test resources in the current
namespace. Review the script before running it in a shared cluster.

## Live examples

The following examples were generated from a local Uvicorn process.
The UUID is unique on every successful request.

### Health

```http
GET /health
HTTP/1.1 200 OK
Content-Type: application/json

{"status":"healthy"}
```

### Valid order

```http
POST /orders
Content-Type: application/json

{"product":"  Widget  ","quantity":2}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json

{"order_id":"f7bf78a6-13ea-4e12-9800-4fd0cbfd5292","product":"Widget","quantity":2,"status":"created"}
```

### Invalid order

```http
POST /orders
Content-Type: application/json

{"product":"   ","quantity":0}
```

```http
HTTP/1.1 422 Unprocessable Entity
Content-Type: application/json

{"detail":[{"type":"value_error","loc":["body","product"],"msg":"Value error, product must not be empty"},{"type":"greater_than","loc":["body","quantity"],"msg":"Input should be greater than 0"}]}
```

## Validation examples

Create a local virtual environment and restore the pinned dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Run the repository validation entry point:

```bash
PATH="$PWD/.venv/bin:$PATH" bash scripts/validate.sh
```

Live output from a passing run:

```text
Ran 21 tests in 4.958s

OK
deployment.apps/order-api configured (dry run)
service/order-api unchanged (dry run)
Manifest policy validation passed: 2 document(s)
```

### Policy failure and correction

The manifest policy validator catches a Deployment that fails a security
requirement. This reproducible example removes the container's required
capability drop. The test suite also covers this condition in
`test_capabilities_must_drop_all`.

With the invalid setting:

```yaml
securityContext:
  capabilities:
    drop: []
```

Validation fails:

```text
Manifest policy validation failed:
- Deployment/order-api/container/order-api: capabilities must drop ALL
```

Restore the required setting in
[k8s/deployment.yaml](k8s/deployment.yaml):

```yaml
securityContext:
  capabilities:
    drop:
      - ALL
```

Then re-run the policy check:

```bash
python3 policies/validate_manifests.py k8s/deployment.yaml
```

```text
Manifest policy validation passed: 1 document(s)
```

This failure was reproduced by mutating a temporary copy of the manifest;
the checked-in Deployment remains valid. It demonstrates the same fail-then-fix
cycle enforced by the policy unit test.

Run the API locally:

```bash
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Then in another terminal:

```bash
curl http://127.0.0.1:8000/health
curl -i -X POST http://127.0.0.1:8000/orders \
  -H 'Content-Type: application/json' \
  -d '{"product":"  Widget  ","quantity":2}'
```

## Container and Kubernetes examples

```bash
docker build --tag order-api:local .
kubectl apply --dry-run=client -f k8s/
kubectl apply --dry-run=client -k .
kubectl apply -k .
kubectl rollout status deployment/order-api --timeout=120s
```

For a local cluster where the image must be loaded explicitly:

```bash
minikube image load order-api:local
kubectl apply -k .
```

To verify a deployed service:

```bash
kubectl port-forward service/order-api 18080:80
ORDER_API_URL=http://127.0.0.1:18080 ./scripts/runtime-validation.sh
```