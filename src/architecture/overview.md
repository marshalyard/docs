# Target architecture

This describes where the platform is heading, not what is built. The [roadmap](../roadmap.md)
says what exists.

## Goals

- Easy to set up, from one Raspberry Pi to several machines or Kubernetes.
- Modular: every component is useful alone and works with the others.
- One control plane, signalbox, with a CLI, a control panel, sign-in and permissions.
- Health, metrics and traces of every service, and usage per tenant and resource
  ([observability](observability.md)).
- Tenants share an installation without seeing each other ([tenancy](tenancy.md)).
- A way to learn how a cloud is built, with the reasons for each decision written down.

**Not goals:** matching the breadth of a commercial cloud, hosting it for others, or being
production ready before it has been tested as such.

## Rules for components

1. Each has its own repository, releases and documentation.
2. Each runs from its own config file, without signalbox.
3. They talk over open standards (HTTP, CloudEvents, OCI), so any one can be replaced.
4. No component requires another.
5. Each reports health and metrics, passes traces on, and reloads its config without a restart.

## Shape

```
        yard     yardmaster
          \       /
          signalbox --- stationmaster
              |
   gatehouse   pointsman   roundhouse   siding   depot   lockers   ledger   logbook
                             |
                          goodshed
```

| Component | Job | Roadmap stage |
|---|---|---|
| pointsman | route events | 1 |
| roundhouse | run functions on any runtime, scale to zero | 2a, 2b |
| stationmaster | IAM: identity and permissions | 3 |
| goodshed | the registry: keep the code of functions, and hand it out by its digest | 3b |
| signalbox | the control plane: keep what is running equal to what was declared | 4 |
| `yard` | the CLI: signalbox from a terminal | 4 |
| logbook | logs: what functions and components wrote, for those who may read it | 4b |
| gatehouse | the API gateway: public HTTP entry and TLS | 5 |
| trainset | set up the whole set with one command | 3c |
| yardmaster | the control panel: signalbox in a browser, for users and operators | 6 |
| siding | the queue: hold messages until a consumer takes them | 7 |
| depot | object storage: store objects, compatible with S3 | 8 |
| lockers | NoSQL: key-value tables | 9 |
| ledger | SQL: databases on demand | 10 |
| timetable, coupler | scheduled events, and database outbox rows as events | not scheduled |

Components are named after a rail yard: its people, places and equipment.

## Open questions

- The runtime interface: decided in the [functions design](../design/functions.md).
- How private networks work, on one machine and across several: not designed yet.
- How functions receive events and reply: decided in the [functions design](../design/functions.md).
- How signalbox reaches components on other machines: decided before the platform runs on several machines.
