# Feature Specification: Order API Baseline

**Feature Branch**: `[001-order-api-baseline]`

**Created**: 2026-11-28

**Status**: Draft

**Input**: User description: "Create the Spec Kit-managed baseline feature specification for the existing Order API project."

## Baseline and Provenance

This specification establishes the reviewed baseline for the existing Order API. The authoritative functional and non-functional requirements remain the project specification at [specs/order-api.md](/specs/order-api.md).

Requirements labeled **Existing** preserve approved behavior and acceptance criteria from that source. Requirements labeled **Refinement** add an approved feature, constitution, or design decision beyond that source. Refinements do not change the existing out-of-scope boundaries.

The current implementation is reviewed as an implementation gap assessment, not as authority to weaken or reinterpret existing requirements.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Check Service Health (Priority: P1)

An operator or platform health checker requests the service health status so that it can determine whether the Order API is available.

**Why this priority**: Health visibility is required for safe deployment, Kubernetes probes, and operational diagnosis.

**Independent Test**: Issue a health request against a running service and verify the response status and body.

**Acceptance Scenarios**:

1. **Given** the Order API is running and healthy, **When** an operator requests health, **Then** the service returns HTTP 200 with `status: healthy`.
2. **Existing:** **Given** the service is running and healthy, **When** Kubernetes probes run, **Then** the existing `GET /health` contract remains suitable for determining application health.
3. **Refinement:** **Given** Kubernetes readiness and liveness probes are configured, **When** a probe runs, **Then** it uses the existing `GET /health` endpoint and receives HTTP 200, with no shutdown-specific 503 or additional health endpoint.
4. **Existing:** **Given** SIGTERM is received during shutdown, **When** accepted in-flight requests are active, **Then** the application drains them and allows them to complete within the configured Kubernetes termination grace period.
5. **Refinement:** **Given** a Pod is terminating, **When** Kubernetes updates terminating Pod and EndpointSlice behaviour, **Then** the Pod is removed from normal Service traffic and no default `preStop` hook is used.

**Shutdown and Readiness Decision (Approved Option A + D)**

- The existing `GET /health` contract is preserved: it returns HTTP 200 with `{"status": "healthy"}` when the application is healthy.
- Kubernetes readiness and liveness probes must use the same existing `GET /health` endpoint.
- There is no shutdown-specific HTTP 503 response and no additional health endpoint.
- During Pod termination, the application relies on Kubernetes terminating Pod and EndpointSlice behaviour to remove the Pod from normal Service traffic.
- The application must handle SIGTERM gracefully and drain accepted in-flight requests within the configured Kubernetes termination grace period.
- A `preStop` hook is not required and must not be added by default.

---

### User Story 2 - Create a Valid Order (Priority: P1)

A client submits a product name and positive quantity, receives a newly created order, and can identify it by its unique order ID.

**Why this priority**: Order creation is the API's primary business function.

**Independent Test**: Submit one valid order and verify the response fields and HTTP status independently of health and deployment checks.

**Acceptance Scenarios**:

1. **Existing:** **Given** a valid product name and positive integer quantity, **When** the client creates an order, **Then** the service returns HTTP 201 and a JSON order containing a valid unique UUID, the normalized product name, the submitted quantity, and status `created`.
2. **Existing:** **Given** a product name containing leading or trailing whitespace, **When** the client creates an order, **Then** the service trims the whitespace and returns the normalized product name.

---

### User Story 3 - Reject Invalid Orders (Priority: P1)

A client submits missing or invalid order fields and receives a clear validation failure instead of creating an order.

**Why this priority**: Input validation prevents malformed orders and protects the API contract.

**Independent Test**: Submit missing fields, empty or whitespace-only products, zero or negative quantities, and non-integer quantities, then verify each rejected request.

**Acceptance Scenarios**:

1. **Existing:** **Given** a missing or invalid order field, **When** the client creates an order, **Then** the service rejects it with HTTP 422.
2. **Existing:** **Given** a whitespace-only product name, **When** the client creates an order, **Then** the service rejects it with HTTP 422.
3. **Existing:** **Given** a quantity that is zero, negative, or non-integer, **When** the client creates an order, **Then** the service rejects it with HTTP 422.
4. **Refinement:** **Given** a quantity that is a boolean, numeric string, fractional value, null, or missing, **When** the client creates an order, **Then** the service rejects it with HTTP 422.
5. **Refinement:** **Given** a JSON object containing valid `product` and `quantity` fields plus any unexpected field, **When** the client creates an order, **Then** the service rejects the request with HTTP 422 and creates no order.

---

### User Story 4 - Deploy and Operate the Service Safely (Priority: P2)

A platform operator deploys the API to Kubernetes and uses health, resource, security, and shutdown contracts to run it safely.

**Why this priority**: Deployment is only complete when the service is reproducible and operationally safe.

**Independent Test**: Deploy through the declarative manifests, verify policy and runtime checks, and terminate the service during a request lifecycle.

**Acceptance Scenarios**:

1. **Existing:** **Given** the Kubernetes deployment manifests, **When** policy checks run, **Then** security and resource requirements pass without weakening policy.
2. **Refinement:** **Given** a deployed service, **When** Kubernetes runtime readiness and liveness health checks run, **Then** both use `GET /health` and pass while healthy.
3. **Existing:** **Given** termination is requested, **When** in-flight work is active, **Then** SIGTERM handling allows accepted in-flight requests to finish within the configured termination grace period.
4. **Refinement:** **Given** a Pod is terminating, **When** Kubernetes updates terminating Pod and EndpointSlice behaviour, **Then** normal Service traffic stops routing to the Pod and no default `preStop` hook is used.
5. **Refinement:** **Given** startup or shutdown is observed, **When** the service emits operational evidence, **Then** startup, shutdown, request outcomes, or operational failures are diagnosable without secrets or unnecessary sensitive data.

---

### Edge Cases

- Missing `product` or `quantity` fields must be rejected as invalid requests.
- A product containing only whitespace must be rejected after trimming.
- Leading and trailing whitespace around a valid product name must be removed before processing and response.
- A `quantity` boolean must be rejected with HTTP 422.
- A numeric string, such as `"1"`, must be rejected with HTTP 422 rather than coerced into an integer.
- A fractional quantity must be rejected with HTTP 422.
- A quantity of zero or a negative value must be rejected with HTTP 422.
- A null or missing quantity must be rejected with HTTP 422.
- JSON fields not defined by the order request contract must be rejected with HTTP 422.
- Every successful order must receive a distinct UUID.
- Normal application shutdown must not interrupt an in-flight request beyond the configured Kubernetes termination grace period.
- During Pod termination, Kubernetes terminating Pod and EndpointSlice behaviour must remove the Pod from normal Service traffic while accepted in-flight work is allowed to finish.
- `GET /health` remains the Kubernetes readiness and liveness endpoint and must not return HTTP 503 during shutdown or introduce an additional health endpoint.
- No `preStop` hook is required by default.
- Health evidence must remain sufficient to diagnose deployment and probe failures.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001 - Existing:** The system MUST expose `GET /health`.
- **FR-002 - Existing:** The health endpoint MUST return HTTP 200 with `{"status": "healthy"}` when healthy.
- **FR-003 - Existing:** The system MUST expose `POST /orders`.
- **FR-004 - Existing:** Order creation MUST accept a product name and quantity as a JSON request.
- **FR-005 - Existing:** `product` MUST be a non-empty string after trimming leading and trailing whitespace.
- **FR-006 - Existing:** `quantity` MUST be a positive integer. Zero, negative values, and non-integer values MUST be rejected with HTTP 422.
- **FR-006 - Refinement:** The JSON representation is clarified as follows: booleans, numeric strings, fractional values, null, and missing values MUST be rejected with HTTP 422.
- **FR-007 - Existing:** The system MUST generate a unique UUID for every successful order.
- **FR-008 - Existing:** A successful order response MUST include `order_id`, `product`, `quantity`, and `status`.
- **FR-009 - Existing:** `order_id` MUST be a valid UUID and `status` MUST be `created`.
- **FR-010 - Existing:** Successful order creation MUST return HTTP 201 Created.
- **FR-011 - Existing:** Invalid requests MUST return HTTP 422 Unprocessable Entity.
- **FR-012 - Existing:** The system MUST trim the submitted product name and return the normalized name.
- **FR-013 - Refinement:** `POST /orders` MUST reject JSON objects containing unexpected fields with HTTP 422.

### Non-Functional Requirements

- **NFR-001 - Existing:** Containers MUST run as non-root.
- **NFR-002 - Existing:** Privilege escalation MUST be disabled.
- **NFR-003 - Existing:** Linux capabilities MUST be dropped unless explicitly required.
- **NFR-004 - Existing:** Kubernetes containers MUST define CPU and memory requests and limits.
- **NFR-005 - Refinement:** Kubernetes MUST use the existing `GET /health` endpoint for both readiness and liveness probes. The endpoint MUST remain HTTP 200 with `{"status": "healthy"}` when healthy, with no additional health endpoint or shutdown-specific HTTP 503 response.
- **NFR-006 - Existing:** The application MUST handle SIGTERM gracefully.
- **NFR-007 - Existing:** The application MUST drain accepted in-flight requests after receiving SIGTERM and complete them within the configured Kubernetes termination grace period.
- **NFR-007 - Refinement:** During Pod termination, Kubernetes terminating Pod and EndpointSlice behaviour MUST remove the Pod from normal Service traffic, and no `preStop` hook is required by default.
- **NFR-008 - Existing:** The application MUST be deployable using declarative Kubernetes manifests.
- **NFR-009 - Existing:** The deployment MUST use a configurable container image tag.
- **NFR-010 - Existing:** The application MUST be accessible through a Kubernetes Service.
- **NFR-011 - Refinement:** API boundaries MUST validate inputs and reject malformed order data with explicit failure outcomes.
- **NFR-012 - Refinement:** Startup, shutdown, request outcomes, and operational failures SHOULD have structured diagnostic evidence, with request or correlation identifiers when available. This requirement does not mandate a logging framework, monitoring product, telemetry platform, or specific observability implementation.
- **NFR-013 - Refinement:** Operational diagnostic evidence MUST NOT contain secrets or unnecessary sensitive data.
- **NFR-014 - Refinement:** Deployment configuration and validation evidence MUST be reproducible in a clean environment.
- **NFR-015 - Refinement:** Behavior changes MUST include focused automated tests; deployed health behavior MUST have runtime validation evidence, and deployed order behavior MUST verify the successful order response contract, including `order_id`, normalized `product`, submitted `quantity`, and `status`, without requiring persistent order storage.
- **NFR-016 - Refinement:** Kubernetes manifests MUST pass configured policy and lint checks before merge or deployment.
- **NFR-017 - Refinement:** API response contracts MUST remain additive unless an explicitly approved breaking change is specified and migrated.

### Implementation Gap Assessment

The following gaps are observed against the baseline and require resolution before the baseline can be considered implemented. They do not alter or add to the approved requirements.

- The current request model does not normalize or reject whitespace-only product names, and it does not reject all non-positive or non-integer quantities under every JSON representation.
- The current request model does not enforce rejection of unexpected JSON fields.
- The current order creation response is not explicitly documented or implemented as HTTP 201 Created.
- No Kubernetes manifests, health probes, security context, resource requests and limits, configurable image tag, or Service are present in the inspected repository.
- No application test suite or policy/runtime validation suite is present in the inspected repository.
- SIGTERM and graceful shutdown behavior is not explicitly configured or evidenced in the inspected application and deployment surface.
- The shutdown/readiness decision is resolved: Kubernetes readiness and liveness use `GET /health`, terminating Pod and EndpointSlice behaviour removes the Pod from normal traffic, SIGTERM triggers an in-flight drain, and no shutdown-specific 503, second health endpoint, or default `preStop` hook is used.
- Startup, shutdown, request, and operational diagnostic evidence is not explicitly implemented or documented.

### Key Entities *(include if feature involves data)*

- **Order**: A created order containing a unique order identifier, normalized product name, positive quantity, and `created` status.
- **Health State**: The current application readiness for handling health and order requests.
- **Deployment Configuration**: Declarative Kubernetes settings for image selection, access, probes, resources, security, and termination behavior.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001:** 100% of valid order creation scenarios return HTTP 201 with a unique valid UUID, normalized product, submitted quantity, and `created` status.
- **SC-002:** 100% of missing, whitespace-only, boolean, numeric-string, fractional, zero, negative, null, or unexpected-field order submissions are rejected with HTTP 422; zero, negative, non-integer, missing-field, and unexpected-field behavior includes the existing and approved refinement rules.
- **SC-003:** The health endpoint returns HTTP 200 with `{"status":"healthy"}` in every healthy-runtime acceptance test.
- **SC-004:** 100% of inspected application containers satisfy non-root, privilege escalation, capability, CPU request, CPU limit, memory request, and memory limit policy checks.
- **SC-005:** 100% of Kubernetes manifest policy and lint checks pass in a clean validation environment.
- **SC-006:** A deployed instance completes a runtime health check and a runtime order creation check successfully. The runtime order check verifies HTTP 201 and the complete successful response contract for a valid order; it does not require a follow-up lookup or persistent storage.
- **SC-007:** A termination test demonstrates that Kubernetes terminating Pod and EndpointSlice behaviour removes the Pod from normal Service traffic, the application handles SIGTERM by draining accepted in-flight requests, and no accepted request is interrupted beyond the configured termination grace period.
- **SC-008:** Startup, shutdown, request outcomes, and operational failures are diagnosable from available operational evidence without exposing secrets or unnecessary sensitive data.

## Assumptions

- The API is an unauthenticated, ephemeral demonstration service; it does not persist orders.
- The order contract is limited to health checking and single-order creation.
- Kubernetes is the intended deployment platform, as stated in the existing requirements.
- The existing `specs/order-api.md` remains the authoritative requirements source until amended through an approved specification change.
- The constitution's "SHOULD" observability provisions are refinements for baseline quality and do not create authentication, storage, payment, or integration requirements.
- The positive-integer quantity rule is existing; explicit rejection of booleans, numeric strings, fractional values, null, and missing values is an approved JSON representation refinement.
- Unexpected JSON fields are rejected rather than ignored as an approved feature refinement.
- UUID uniqueness means a distinct UUID is generated for every successful order creation.
- The configured Kubernetes termination grace period and probe timing values are deployment inputs selected during technical planning.
- Approved Kubernetes design refinement: readiness and liveness probes use `GET /health`; Pod termination relies on terminating Pod and EndpointSlice behaviour for traffic removal and no default `preStop` hook.
- Existing graceful-shutdown behavior: SIGTERM handling drains accepted requests within the configured termination grace period.

## Out of Scope

- Persistent database storage.
- Authentication and authorization.
- Payment processing.
- External integrations.
- Order update or cancellation workflows.
- New API endpoints or response fields beyond the existing order and health contracts.
