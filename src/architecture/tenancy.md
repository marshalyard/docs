# Tenancy

This is the target; none of it is built. A tenant is a namespace that owns resources
([ADR 7](../adr/0007-tenants.md)).

## What is isolated

| Layer | Isolation |
|---|---|
| Names | two tenants can each have a function called `orders` |
| Access | each component refuses anything across tenants unless policies on both sides allow it ([stationmaster](../design/stationmaster.md#deciding)) |
| Data | events, queues, objects and databases are stored per tenant |
| Running code | functions of one tenant cannot reach another's memory or files |
| Limits | each tenant has quotas, so one cannot use up the machine |
| Visibility | usage, logs, traces and health are shown only for one's own tenant |
| Network | private networks per tenant, later |

The operator manages tenants and their quotas, and sees all of them.

## How far to trust it

Isolation is built up stage by stage and has to be tested at each. Until it has been, the platform
is for tenants who trust each other, not for strangers sharing a machine. Containers isolate less
strongly than microVMs, which matters when choosing a runtime
([ADR 4](../adr/0004-pluggable-runtimes.md)).

## Open questions

- How a component used on its own handles tenants; most likely as the `default` tenant.
- Whether pointsman learns about tenants, or each tenant gets its own instance.
- Which quotas each service has.
