# Order API Specification

## 1. Purpose

Build a minimal REST API for creating orders and checking application health.

## 2. Functional Requirements

### FR-01: Health Check
- The API must expose `GET /health`.
- It must return HTTP 200 when the application is healthy.
- The response must contain `status: healthy`.

### FR-02: Create Order
- The API must expose `POST /orders`.
- It must accept a JSON request containing:
  - `product`: non-empty string.
  - `quantity`: positive integer.
- It must generate a unique UUID for every order.
- It must return the order ID, product, quantity, and order status.
- The initial order status must be `created`.
- Successful order creation must return HTTP 201 Created.
- The response must be JSON with the following fields:
  - `order_id`: valid UUID.
  - `product`: the normalized product name.
  - `quantity`: the submitted quantity.
  - `status`: `created`.
- Invalid requests must return HTTP 422 Unprocessable Entity.
- `product` must be a non-empty string after trimming whitespace.
- `quantity` must be a positive integer. Zero, negative values, and non-integer values must be rejected.
- The API must trim leading and trailing whitespace from the product name before processing it.
- The response must return the normalized product name.

## 3. Non-Functional Requirements

### NFR-01: Container Security
- The application container must not run as root.
- Privilege escalation must be disabled.
- Linux capabilities must be dropped unless explicitly required.

### NFR-02: Resource Management
- Kubernetes containers must define CPU and memory requests.
- Kubernetes containers must define CPU and memory limits.

### NFR-03: Health and Reliability
- The application must expose a health endpoint suitable for Kubernetes health checks.
- The application must handle SIGTERM gracefully.
- It must stop accepting new requests and allow in-flight requests to complete within the configured Kubernetes termination grace period.

### NFR-04: Deployment
- The application must be deployable to Kubernetes using declarative manifests.
- The deployment must use a configurable container image tag.
- The application must be accessible through a Kubernetes Service.

## 4. Acceptance Criteria

- [ ] `GET /health` returns HTTP 200 with `{"status": "healthy"}`.
- [ ] `POST /orders` creates an order and returns a unique UUID.
- [ ] Missing or invalid order fields are rejected.
- [ ] The container runs as a non-root user.
- [ ] CPU and memory requests and limits are defined.
- [ ] Kubernetes health checks are configured.
- [ ] Kubernetes manifests pass the configured policy checks.
- [ ] The deployed application passes a runtime health check.

## 5. Out of Scope

- Persistent database storage.
- Authentication and authorization.
- Payment processing.
- External integrations.
- Order update or cancellation workflows.
