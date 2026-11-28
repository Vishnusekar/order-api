# Tasks: Order API Baseline

**Input**: Design documents from `/specs/001-order-api-baseline/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: Automated tests are required by NFR-015 and the constitution.

**Organization**: Tasks are grouped by user story to preserve independent implementation and validation.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Establish the minimal test and validation structure described by the implementation plan.

- [x] T001 Create the test directories `tests/unit/`, `tests/integration/`, and `tests/contract/` in the repository root.
- [x] T002 [P] Add a standard-library `unittest` test entry point without changing pinned dependencies in `requirements.txt`.
- [x] T003 [P] Create `scripts/validate.sh` to run repository tests and manifest validation with no new test dependencies.
- [x] T004 [P] Create `scripts/runtime-validation.sh` using `curl` and standard tools to validate deployed `/health` and `/orders`.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Create shared implementation and validation infrastructure required before story work.

**CRITICAL**: Complete this phase before any user story implementation begins.

- [x] T005 Update `app/main.py` with strict Pydantic request-model configuration for the shared API foundation.
- [x] T006 [P] Create `policies/validate_manifests.py` using Python and pinned PyYAML to validate Kubernetes security and resource requirements.
- [x] T007 [P] Create `Dockerfile` for a numeric non-root runtime that uses the pinned `requirements.txt`.
- [x] T008 [P] Create `k8s/deployment.yaml` with configurable image tag, probes, resources, security context, and termination grace period.
- [x] T009 [P] Create `k8s/service.yaml` for access to the Order API.

**Checkpoint**: Shared application, container, manifest, and validation foundations are ready.

---

## Phase 3: User Story 1 - Check Service Health (Priority: P1)

**Goal**: Preserve `GET /health` as the healthy, liveness, and readiness contract.

**Independent Test**: Run the health route and Kubernetes probe configuration, verify HTTP 200 and `{"status":"healthy"}`, and confirm no separate health endpoint or shutdown-specific 503 exists.

### Tests for User Story 1

- [x] T010 [P] [US1] Add unit and integration health coverage in separate files: `tests/unit/test_health.py` and `tests/integration/test_health.py`.
- [x] T011 [P] [US1] Add deployed health and probe assertions to `scripts/runtime-validation.sh`.

### Implementation for User Story 1

- [x] T012 [US1] Implement or preserve `GET /health` in `app/main.py` using the canonical `HealthState` response from `data-model.md`.
- [x] T013 [US1] Configure both Kubernetes readiness and liveness probes for `GET /health` in `k8s/deployment.yaml`.
- [x] T014 [US1] Configure the 30-second `terminationGracePeriodSeconds` and omit a `preStop` hook in `k8s/deployment.yaml`.
- [x] T015 [P] [US1] Add US1 startup, health-check, and shutdown diagnostic logging in `app/main.py` without request bodies or secrets.

**Checkpoint**: Health and graceful termination behavior are independently testable.

---

## Phase 4: User Story 2 - Create a Valid Order (Priority: P1)

**Goal**: Create an ephemeral order and return the complete approved HTTP 201 contract.

**Independent Test**: POST a valid order and verify HTTP 201, a valid UUID, normalized product text, submitted positive quantity, and `status="created"`.

### Tests for User Story 2

- [x] T016 [P] [US2] Add contract tests for `POST /orders` valid responses in `tests/contract/test_orders_contract.py`.
- [x] T017 [P] [US2] Add integration coverage for normalized products and distinct UUIDs in `tests/integration/test_orders.py`.

### Implementation for User Story 2

- [x] T018 [US2] Implement normalized `OrderRequest.product` handling in `app/main.py`, resolving `data-model.md` `OrderRequest.product`.
- [x] T019 [US2] Implement strict positive `OrderRequest.quantity` handling in `app/main.py`, resolving `data-model.md` `OrderRequest.quantity`.
- [x] T020 [US2] Implement HTTP 201 order creation with `Order.order_id`, `Order.product`, `Order.quantity`, and `Order.status` in `app/main.py`, resolving `data-model.md` `Order`.
- [x] T021 [P] [US2] Add US2 order-creation outcome diagnostic logging in `app/main.py` without logging secrets or order payload details.

**Checkpoint**: Valid order creation is independently testable and returns the complete contract.

---

## Phase 5: User Story 3 - Reject Invalid Orders (Priority: P1)

**Goal**: Reject malformed order payloads with HTTP 422 and no order creation side effect.

**Independent Test**: Submit missing fields, whitespace-only products, zero/negative/fractional/null/boolean/string quantities, and unexpected fields; verify every response is HTTP 422.

### Tests for User Story 3

- [x] T022 [P] [US3] Add strict invalid-request unit tests in `tests/unit/test_order_validation.py`.
- [x] T023 [P] [US3] Add HTTP 422 integration tests for malformed payloads in `tests/integration/test_order_validation.py`.

### Implementation for User Story 3

- [x] T024 [US3] Configure `extra="forbid"` and strict Pydantic field behavior for `data-model.md` `OrderRequest.product` and `data-model.md` `OrderRequest.quantity`.
- [x] T025 [US3] Ensure whitespace-only and missing `OrderRequest.product` values return HTTP 422 in `app/main.py`.
- [x] T026 [US3] Ensure boolean, numeric-string, fractional, null, missing, zero, and negative `OrderRequest.quantity` values return HTTP 422 in `app/main.py`.
- [x] T027 [US3] Reject unexpected JSON fields for `OrderRequest` with HTTP 422 and no order creation in `app/main.py`.

**Checkpoint**: Invalid order inputs are independently testable and return explicit HTTP 422 failures.

---

## Phase 6: User Story 4 - Deploy and Operate the Service Safely (Priority: P2)

**Goal**: Reproduce a secure Kubernetes deployment with resources, Service access, health/runtime evidence, and termination behavior.

**Independent Test**: Dry-run and policy-check manifests, deploy to Kubernetes, verify `/health` and `/orders`, and perform an in-flight SIGTERM termination check.

### Tests for User Story 4

- [x] T028 [P] [US4] Add manifest policy unit tests in `tests/unit/test_manifest_policy.py` for non-root, privilege escalation, capabilities, resources, probes, and termination grace.
- [x] T029 [P] [US4] Add a manifest validation entry point to `scripts/validate.sh`.

### Implementation for User Story 4

- [x] T030 [US4] Set container `runAsNonRoot`, `allowPrivilegeEscalation: false`, and dropped capabilities in `k8s/deployment.yaml`.
- [x] T031 [US4] Define CPU and memory requests and limits for the container in `k8s/deployment.yaml`.
- [x] T032 [US4] Make the container image tag configurable and expose the application through `k8s/service.yaml`.
- [x] T033 [US4] Implement repository checks for `DeploymentConfiguration` security, resources, probes, image configuration, and Service access in `policies/validate_manifests.py`.
- [x] T034 [US4] Implement deployed `/health` and `/orders` runtime evidence in `scripts/runtime-validation.sh`.
- [x] T035 [US4] Run `scripts/termination-drain-validation.sh` to demonstrate an accepted in-flight request during SIGTERM, verify Service traffic removal and the 30-second grace period, and retain Kubernetes/application/client evidence.
  - **Run evidence (2026-11-28, Minikube):** Request `order-api-drain-20261128192200-374661` reached the test middleware with all 37 request-body bytes at `19:22:09.342790Z`; Uvicorn logged SIGTERM/shutdown at `19:22:09.590432973Z`; the request completed at `19:22:29.128019Z` and the separate client captured HTTP 201 at `19:22:29.621845Z`. Completion was 19.538 seconds after SIGTERM and before the Kubernetes termination deadline `19:22:39Z`. The `Killing` event was recorded; Uvicorn logged waiting for connections and `Application shutdown complete`. EndpointSlice state marked the target `ready=false, terminating=true` while the survivor was ready, and all eight new Service requests returned HTTP 201 from that survivor. Production resources and the 30-second grace setting were unchanged; no `preStop` hook was used.
  - **Raw evidence:** `/tmp/order-api-drain-20261128192200-374661-evidence/` contains timestamped application logs, client response, Service routing results, EndpointSlice JSON, Kubernetes events, Pod details, and generated test resources.
- [x] T036 [P] [US4] Update `scripts/validate.sh` to run `python3 -m unittest`, `kubectl apply --dry-run=client -f k8s/`, and `python3 policies/validate_manifests.py k8s/`.

**Checkpoint**: Kubernetes deployment and runtime safety validation are complete.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Reconcile documentation and run the complete reproducible validation flow.

- [x] T037 [P] Align `specs/001-order-api-baseline/quickstart.md` with the approved `unittest`, PyYAML, `kubectl`, Docker, and `curl` tooling.
- [x] T038 [P] Remove or prevent sensitive order payload and secret logging from `app/main.py`.
- [x] T039 Run `python3 -m unittest discover -s tests -p 'test_*.py'` and resolve failures.
- [x] T040 Run `docker build --tag order-api:local .`.
- [x] T041 Run `kubectl apply --dry-run=client -f k8s/` and `python3 policies/validate_manifests.py k8s/`.
- [x] T042 Run `./scripts/runtime-validation.sh` against a deployed clean-environment instance and record evidence.
- [x] T043 Re-read the implementation against `specs/001-order-api-baseline/spec.md` and confirm additive response behavior.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; can start immediately.
- **Foundational (Phase 2)**: Depends on Setup; blocks every user story.
- **User Stories (Phase 3+)**: Depend on Foundational completion.
- **Polish (Phase 7)**: Depends on all required user stories being complete.

### User Story Dependencies

- **US1 (P1)**: Independent after Foundation.
- **US2 (P1)**: Independent after Foundation; shares `app/main.py` with US1 and US3.
- **US3 (P1)**: Independent after Foundation; shares `app/main.py` with US2.
- **US4 (P2)**: Independent after Foundation; consumes the application health/order contracts.

### Within Each User Story

- Write tests before implementation.
- Implement shared models before routes.
- Complete story-specific tests and implementation before moving to the next phase.
- US1 is the MVP slice.
- T005 supplies shared Pydantic configuration only. T006-T009 are independent foundational file creation tasks and may run in parallel.
- T006-T009 do not depend on T005.

## Parallel Opportunities

- T002-T004 can run in parallel after T001.
- T005-T009 are independent foundational tasks; T006-T009 may run in parallel with T005 when work is distributed across separate files.
- Within US1, T010-T11 tests may run in parallel; T15 logging may run alongside manifest work.
- Within US2, T016-T17 tests may run in parallel.
- Within US3, T022-T23 tests may run in parallel.
- Within US4, T028-T29 tests and validation entry-point work may run in parallel.

## Parallel Example: User Story 1

```bash
Task: "Add unittest health endpoint coverage in tests/unit/test_health.py and tests/integration/test_health.py"
Task: "Add deployed health and probe assertions to scripts/runtime-validation.sh"
```

## Parallel Example: User Story 2

```bash
Task: "Add contract tests for POST /orders valid responses in tests/contract/test_orders_contract.py"
Task: "Add integration coverage for normalized products and distinct UUIDs in tests/integration/test_orders.py"
```

## Parallel Example: User Story 3

```bash
Task: "Add strict invalid-request unit tests in tests/unit/test_order_validation.py"
Task: "Add HTTP 422 integration tests for malformed payloads in tests/integration/test_order_validation.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundation.
2. Complete US1 health and probe behavior.
3. Stop and validate the health contract independently.
4. Deploy a demo only after US1 passes.

### Incremental Delivery

1. Complete Setup and Foundation.
2. Add US1 health behavior.
3. Add US2 valid order creation.
4. Add US3 strict invalid-order rejection.
5. Add US4 Kubernetes deployment and runtime evidence.
6. Finish cross-cutting validation.

### Parallel Team Strategy

1. Complete Setup and Foundation together.
2. Use separate developers for US1, US2, US3, and US4 after Foundation.
3. Sequence final shared integration validation after story work converges.

## Notes

- [P] tasks use different files or independent validation surfaces.
- [Story] labels are used only inside user-story phases.
- Every `data-model.md` constrained field is cited in at least one implementing task:
  - `OrderRequest.product`: T018, T024, T025
  - `OrderRequest.quantity`: T019, T024, T026
  - `Order.order_id`, `Order.product`, `Order.quantity`, `Order.status`: T020
