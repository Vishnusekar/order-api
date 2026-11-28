# Data Model

## OrderRequest

API-boundary input model for order creation.

| Field | Type | Validation | Normalization |
|---|---|---|---|
| `product` | string | Required; not whitespace-only | Trim leading and trailing whitespace |
| `quantity` | strict integer | Required; greater than zero | No conversion or normalization |

Rules:

- Reject booleans, numeric strings, floats, null, and missing values.
- Reject unknown fields.
- Preserve additive API response fields only.

## Order

Ephemeral successful order response.

| Field | Type | Value |
|---|---|---|
| `order_id` | UUID string | Newly generated UUID for each successful creation |
| `product` | string | Trimmed `OrderRequest.product` |
| `quantity` | strict positive integer | Submitted `OrderRequest.quantity` |
| `status` | enum string | `created` |

No order entity is persisted.

## HealthState

The external representation remains:

```json
{"status":"healthy"}
```

The service remains HTTP 200 while healthy, including during termination. It has no shutdown-specific state or separate endpoint.

## DeploymentConfiguration

Declarative settings include a configurable image tag, liveness and readiness `GET /health`, a 30-second termination grace period, CPU/memory requests and limits, non-root security settings, a Kubernetes Service, and no default preStop hook.
