<!--
Sync Impact Report:
- Version change: template/unversioned → 1.0.0
- Modified principles: none; existing constitution contained only unresolved template placeholders
- Added sections: Specification-Driven Delivery; Automated Testing and Validation;
  Security by Default; Reliability and Graceful Shutdown; Observability and Operational
  Diagnostics; Reproducible Deployments and Operational Safety; Additional Constraints;
  Development Workflow; Governance
- Removed sections: unresolved constitution-template placeholder sections
- Follow-up TODOs: none
-->

# Order API Constitution

## Core Principles

### I. Specification-Driven Delivery
The constitution governs cross-cutting engineering principles and non-negotiable constraints.
Feature specifications govern feature-specific functional and non-functional requirements.
Requirements in `specs/order-api.md` are authoritative for the Order API. Changes MUST preserve
approved requirements unless a specification amendment records the change. Work SHOULD follow
specify → plan → tasks → implementation and MUST trace requirements to tests and deployment
checks.

If a constitution and a feature specification conflict, implementation MUST stop and the conflict
MUST be resolved through clarification or an approved amendment. Neither document SHALL silently
override the other.

### II. Automated Testing and Validation
Every behavior change MUST include focused automated tests. Unit tests cover request validation
and response behavior; integration tests cover FastAPI routes and the deployed health contract.
Kubernetes manifests MUST pass configured policy and lint checks, and runtime validation MUST
cover `/health` and `/orders`. The full relevant test, policy, and runtime suite MUST pass before
merge or deployment.

### III. Security by Default
Containers MUST run as non-root, disable privilege escalation, and drop Linux capabilities unless
explicitly justified and required. Kubernetes workloads MUST define CPU and memory requests and
limits. Inputs MUST be validated at API boundaries, secrets MUST NOT be committed or logged, and
security policies MUST NOT be weakened to pass validation.

### IV. Reliability and Graceful Shutdown
The service MUST expose a health contract suitable for Kubernetes probes and maintain readiness
and liveness behavior appropriate to application state. SIGTERM handling MUST stop new request
acceptance and allow in-flight requests to finish within the configured termination grace period.
Deployments MUST retain deterministic restart and shutdown behavior; failures MUST be explicit
and recoverable.

The technical plan determines implementation mechanisms, configuration, probe timing, and
shutdown sequencing while preserving these required outcomes.

### V. Observability and Operational Diagnostics
The application SHOULD emit structured logs for startup, shutdown, request outcomes, and
operational failures, with request and correlation identifiers when available. Logs MUST NOT
contain secrets or unnecessary sensitive data. Health and runtime evidence MUST be sufficient
to diagnose deployment failures and validate the service contract.

Technical plans determine the concrete logging, metrics, tracing, and diagnostics tooling.

### VI. Reproducible Deployments and Operational Safety
Deployments MUST use declarative Kubernetes manifests, an explicitly configurable image tag,
and a Kubernetes Service for access. Changes MUST be reproducible in a clean environment and
SHALL be deployable through a documented, reviewable process. Rollouts and rollbacks MUST remain
operationally safe; configuration changes MUST be validated before application of manifests.

The technical plan determines the concrete build, packaging, rollout, rollback, and manifest
implementation while preserving reproducibility and operational-safety outcomes.

## Additional Constraints

- The project MUST remain a minimal FastAPI Python service without unnecessary dependencies or
  unapproved infrastructure.
- API versions and response contracts MUST be additive unless a breaking change is explicitly
  specified, reviewed, and migrated.
- The pinned runtime dependency set and Kubernetes manifests SHALL be the source of reproducible
  builds.
- Spec Kit specifications, plans, task lists, checklists, and other approved project artifacts
  MUST be version-controlled.
- Local environment state, credentials, caches, temporary generated files, and secrets MUST NOT
  be committed.

## Development Workflow

- Specification and acceptance criteria MUST be reviewed before implementation.
- Changes MUST follow the repository's minimal, incremental workflow and update directly related
  tests and documentation.
- Review and merge gates MUST verify specification coverage, tests, security policies, resource
  configuration, health behavior, and reproducible deployment evidence.
- Destructive or scope-expanding changes require explicit approval.

## Governance

This constitution supersedes conflicting informal practices. A feature specification remains
authoritative for feature-specific requirements, as defined in Specification-Driven Delivery.

Amendments require a written rationale and impact analysis, an update to this document, dependent
template review, and approval by the repository owner or designated maintainers. Amendments MUST
use semantic versioning: MAJOR for incompatible governance removals or redefinitions, MINOR for
new or materially expanded principles, and PATCH for clarifications or wording fixes.

Compliance is reviewed in implementation plans, code reviews, merge checks, and deployment
validation. Deviations require an explicit, time-bound exception recorded with an owner and
rationale. Runtime and infrastructure validation SHALL NOT disable or bypass a stated security
or reliability rule.

**Version**: 1.0.0 | **Ratified**: 2026-11-28 | **Last Amended**: 2026-11-28
