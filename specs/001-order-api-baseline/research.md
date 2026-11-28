# Phase 0 Research

## Strict order request validation

- **Decision**: Use a Pydantic v2 `BaseModel` with `extra="forbid"`, `str_strip_whitespace=True`, `StringConstraints(min_length=1)`, and strict positive integer validation.
- **Rationale**: Pydantic v2 can reject booleans and numeric strings when strict validation is enabled. Extra-field rejection prevents silent contract expansion.
- **Alternatives considered**: Manual JSON parsing (duplicates FastAPI/Pydantic validation); coercive Pydantic types (could convert strings or booleans).

## HTTP status semantics

- **Decision**: Return 201 for successful order creation and let FastAPI/Pydantic return 422 for validation failures.
- **Rationale**: This implements the approved HTTP contract without custom error shapes.
- **Alternatives considered**: Custom 400 responses (not approved) and returning 200 (not approved).

## Kubernetes probes and shutdown

- **Decision**: Use `GET /health` for both probes, a 30-second pod termination grace period, no preStop hook, and Uvicorn/FastAPI process-level SIGTERM handling.
- **Rationale**: Kubernetes removes terminating endpoints from normal traffic; SIGTERM allows the server to stop accepting new work and drain accepted requests.
- **Alternatives considered**: A shutdown-specific 503 health state (explicitly prohibited), a preStop hook (not required), and custom signal handling (Uvicorn already provides this behavior).

## Probe and resource values

- **Decision**: Probe timing: initial delay 5 seconds, period 10 seconds, timeout 2 seconds, failure threshold 3; container requests 100m CPU/128Mi memory and limits 500m CPU/256Mi memory.
- **Rationale**: These modest demo values allow startup and provide clear bounded resource requests without overriding an approved external requirement.
- **Alternatives considered**: Zero resource requests (prohibited), probes with no timeouts (less reliable), and larger resource allocations (unnecessary).

## Container security

- **Decision**: Add a Dockerfile that creates and uses a numeric non-root UID/GID. Kubernetes will enforce non-root execution, no privilege escalation, and dropped capabilities.
- **Rationale**: Container and workload policy are both explicit rather than relying on one control alone.
- **Alternatives considered**: Running root and elevating at runtime (explicitly prohibited).

## Observability

- **Decision**: Use the standard Python logging facility for startup, shutdown, request outcomes, and failures. Do not log request bodies or secrets.
- **Rationale**: The constitution does not require a telemetry platform, and this keeps dependencies minimal.
- **Alternatives considered**: Full logging frameworks or OpenTelemetry (unnecessary dependencies).
