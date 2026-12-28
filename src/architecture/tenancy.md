# Tenancy

This is the target. A tenant is a namespace that owns resources ([ADR 7](../adr/0007-tenants.md)).

**Built so far:** stationmaster, roundhouse and pointsman keep the names and permissions of tenants apart.
pointsman also keeps their events apart, and limits each tenant. Logs, health and networks are not
separated yet.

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

The operator manages tenants and their quotas, and sees which there are and how much each uses. What is inside a tenant,
such as its logs, stays closed to an operator who is not in one of its groups
([stationmaster](../design/stationmaster.md)).

## Shared or separate

Tenants share instances of a component at first. A tenant can get its own later, when it is large or
must be isolated, because nothing in the design depends on sharing
([ADR 11](../adr/0011-shared-pointsman.md)).

## How far to trust it

Isolation is built up stage by stage and has to be tested at each. Until it has been, the platform
is for tenants who trust each other, not for strangers sharing a machine. Containers isolate less
strongly than microVMs, which matters when choosing a runtime
([ADR 4](../adr/0004-pluggable-runtimes.md)).

## Open questions

- How a component used on its own handles tenants; most likely as the `default` tenant.
- Which quotas each service has.
