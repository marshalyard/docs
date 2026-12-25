# Metrics and usage

This is the target; none of it is built. Two different things are measured.

| | Operational metrics | Usage |
|---|---|---|
| Question | is it healthy, and how fast? | who used how much? |
| Seen by | the operator | each project for itself, the operator for all |
| Loss | a gap is acceptable | records should not be lost or counted twice |

## Operational metrics

Every component serves Prometheus metrics at `/metrics`, and health at `/healthz` and `/readyz`.
It works without the control plane, so any existing monitoring tool can read it.

## Usage

Each component records what every project used:

| Component | Measured |
|---|---|
| runner | calls, run time, memory, errors |
| pointsman | events received, delivered and dead-lettered |
| gateway | requests, bytes in and out |
| queue | messages sent and received, messages waiting |
| storage | bytes stored, requests |
| nosql, sql | bytes stored, reads and writes or queries |

Usage is kept over time and can be shown per project, service and resource, through the control
plane's API, then the CLI, then the panels. It is for seeing consumption, not for billing.

## Open questions

- How usage records are collected and stored: sent as CloudEvents through pointsman, or read from
  each component's metrics. Decided with the control plane design.
- How long usage is kept.
- How a component used on its own, with no projects, labels what it measures.
