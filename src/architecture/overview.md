# Target architecture

This describes where the platform is heading, not what is built. The [roadmap](../roadmap.md)
says what exists.

## Goals

- Easy to set up, from one Raspberry Pi to several machines or Kubernetes.
- Modular: every component is useful alone and works with the others.
- One control plane with a CLI, browser panels, sign-in and permissions.
- Health, metrics and traces of every service, and usage per tenant and resource
  ([observability](observability.md)).
- Tenants share an installation without seeing each other ([tenancy](tenancy.md)).
- A way to learn how a cloud is built, with the reasons for each decision written down.

**Not goals:** matching the breadth of a commercial cloud, hosting it for others, or being
production ready before it has been tested as such.

## Rules for components

1. Each has its own repository, releases and documentation.
2. Each runs from its own config file, without the control plane.
3. They talk over open standards (HTTP, CloudEvents, OCI), so any one can be replaced.
4. No component requires another.
5. Each reports health and metrics, passes traces on, and reloads its config without a restart.

## Shape

```
        CLI      panels
          \       /
        control plane --- IAM
              |
   gateway   pointsman   runner   queue   storage   nosql   sql
```

| Component | Job | Roadmap stage |
|---|---|---|
| pointsman | route events | 1 |
| runner | run functions on a choice of runtimes, scale to zero | 2 |
| IAM | identity and permissions | 3 |
| control plane | keep what is running equal to what was declared | 4 |
| CLI | the control plane from a terminal | 4 |
| gateway | public HTTP entry and TLS | 5 |
| starter | set up the whole set with one command | 5 |
| panels | the control plane in a browser, for users and operators | 6 |
| queue | hold messages until a consumer takes them | 7 |
| storage | store objects, compatible with S3 | 8 |
| nosql | key-value tables | 9 |
| sql | databases on demand | 10 |
| timer, relay | scheduled events, and database outbox rows as events | not scheduled |

Names other than pointsman are placeholders.

## Open questions

- The runtime interface: decided in the runner design.
- How private networks work, on one machine and across several: not designed yet.
- How functions receive events and reply: decided in the runner design.
- How the control plane reaches components on other machines: decided before the platform runs on several machines.
