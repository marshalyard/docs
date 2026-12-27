# 11. Tenants share a pointsman, and placement stays open

Status: Accepted, 2026-12-27

## Context

pointsman knows nothing of tenants yet. Either one pointsman learns to serve all of them, or each tenant
gets its own.

| | Shared | One for each tenant |
|---|---|---|
| Memory | one process | about 2 to 8 MB idle for each |
| Speed | events are flushed to disk together, which is where the speed comes from | each flushes alone, on the same disk |
| A busy tenant | can fill the disk or the queue for all, unless it is limited | fills its own |
| A crash | stops all tenants | stops one |
| Keeping events apart | depends on our code | separate processes and files |
| Work | tenants in events, routes, limits and metrics | starting, upgrading and addressing many processes |

The first installations are small, and their tenants trust each other. The goal, though, is a platform that
can grow to many tenants on several machines, and isolate those that need it.

## Decision

Tenants share one pointsman for now. **Which pointsman serves a tenant is a setting of the platform, never
an assumption in the code.** Later there can be several shared ones, and a tenant can have its own.

Shared, one each and anything between are then the same design with a different placement. To keep it that
way, these rules hold from the first version with tenants:

1. **Every event carries its tenant**, on disk too, taken from the sender's proven identity and never from
   what the sender claims.
2. **Nothing crosses between tenants inside pointsman.** An event only meets its own tenant's
   subscriptions. An event for another tenant goes through that tenant's front door, with its
   permission, so it does not matter whether that is the same process.
3. **Everything that is counted or limited is so per tenant:** disk space, events per second, waiting
   events, destinations, metrics and usage.
4. **No one relies on there being one pointsman.** Senders use an address that the platform gives them for
   their tenant. Names and permissions do not mention an instance.
5. **signalbox sends an instance only the items of the tenants it serves**, and knows more than one
   instance of a component.

The same rules apply to later components that hold data for tenants, such as siding and depot.

## Growing

| Step | When | What it takes |
|---|---|---|
| 1. One shared instance | now | the five rules |
| 2. An instance for one tenant | a tenant is large, or must be isolated | placement in signalbox |
| 3. Several shared instances, on several machines | one machine is too small | moving a tenant between instances |
| 4. One tenant over several instances | one tenant is larger than one instance | dividing its events; not designed |

**Moving a tenant** is meant to need no copying: new events go to the new instance, while the old one
delivers what it has and is then done with that tenant. During that time, events can arrive out of
order, which pointsman does not promise anyway.

## Consequences

Small installations stay small, and a new tenant needs no new process. Limits per tenant become part of the
work on tenants: without them, one tenant could stop the others.

Until step 2 exists, a mistake in pointsman can expose one tenant's events to another, and a crash stops
everyone. So this is for tenants who trust each other, as [tenancy](../architecture/tenancy.md) says.

This does not copy events to a second machine. An instance that is lost takes its undelivered events with
it, shared or not. That is a separate problem, and a later decision.
