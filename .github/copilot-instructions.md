# Order API - Copilot Instructions

## Project Context
This project demonstrates Specification-Driven Development (SDD),
AI-assisted engineering, and SRE/DevOps guardrails.

The authoritative functional and non-functional requirements are in:
- specs/order-api.md

## Engineering Rules
1. Read the relevant specification before proposing or implementing changes.
2. Treat the specification as the source of truth.
3. Do not silently change, weaken, or remove requirements.
4. If a requirement is ambiguous, ask for clarification before implementation.
5. Keep the implementation minimal and avoid unnecessary dependencies.
6. Follow Python and FastAPI best practices.
7. Add or update automated tests for behaviour changes.
8. Do not modify unrelated files.
9. Explain proposed changes before making significant modifications.
10. Never claim a test or validation passed unless it was actually executed.

## Security and Reliability
1. Kubernetes containers must run as non-root.
2. Disable privilege escalation.
3. Drop Linux capabilities unless explicitly required.
4. Define CPU and memory requests and limits.
5. Configure appropriate Kubernetes health probes.
6. Support graceful application shutdown.
7. Never weaken security policies just to make validation pass.

## Collaboration
- Work incrementally.
- Explain the reasoning behind significant design decisions.
- Show the files that will be created or modified.
- Request approval before destructive actions or changes outside the task scope.
