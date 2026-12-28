# Observability

This is the target. pointsman and roundhouse have the parts that one component can do alone.
Metrics, health and traces describe how the platform is running. Usage, measured separately,
describes who used how much.

| | Operational metrics | Usage |
|---|---|---|
| Question | is it healthy, and how fast? | who used how much? |
| Seen by | the operator | each tenant for itself, the operator for all |
| Loss | a gap is acceptable | records should not be lost or counted twice |

## Operational metrics

Every component serves Prometheus metrics at `/metrics`. It works without signalbox, so
any existing monitoring tool can read it.

## Health

Every component serves `/healthz` (the process is alive) and `/readyz` (it can take work, with the
reason when it cannot).

signalbox (the control plane) checks all of them and gives one view of the platform: each service and machine
as healthy, degraded or down, with the reason and since when. It is read through the API, then the
CLI, then yardmaster. A component's own endpoints keep working when signalbox is down.

## Tracing

One request or event can be followed through every component it passes.

- Components use [OpenTelemetry](https://opentelemetry.io) and pass the W3C `traceparent` on, over
  HTTP and in CloudEvents (its distributed tracing extension), including retries.
- Traces are sent to any OpenTelemetry collector. Storing and searching them uses an existing
  tool.
- Tracing is off until a collector is configured, and samples a set share of requests, to stay
  light on a Raspberry Pi.
- Logs carry the trace ID, so a log line leads to its trace.

## Logs

**logbook** (planned, [stage 4b](../roadmap.md#stage-4b-logbook-logs)) keeps what functions and
components write, so that a developer can read a function's output without access to the machine. An
existing tool stores the lines. A tenant reads only its own, and has a limit on their size and age. Until
then, they go to each component's standard error. The [logbook design](../design/logbook.md) says what comes next.

## Usage

Each component records what every tenant used:

| Component | Measured |
|---|---|
| roundhouse | calls, run time, memory, errors |
| pointsman | events received, delivered and dead-lettered |
| gatehouse | requests, bytes in and out |
| siding | messages sent and received, messages waiting |
| depot | bytes stored, requests |
| lockers, ledger | bytes stored, reads and writes or queries |

pointsman's three are already counters in its `/metrics`, per destination and without tenant
labels; the [other open questions](#open-questions) decide how they are collected and labelled.

Usage is kept over time and can be shown per tenant, service and resource, through signalbox's
API, then the CLI, then yardmaster. It is for seeing consumption, not for billing.

## Open questions

- Which tool stores and shows traces in the default setup, if any.
- How usage records are collected and stored: sent as CloudEvents through pointsman, or read from
  each component's metrics. The [signalbox design](../design/signalbox.md) proposes a third way: over
  the connection each component keeps to signalbox.
- How long usage is kept.
- How a component used on its own, with no tenants, labels what it measures.
