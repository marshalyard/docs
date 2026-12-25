# Target architecture

This describes where the platform is heading, not what is built. The [roadmap](../roadmap.md)
says what exists.

## Goals

- Easy to set up, from one Raspberry Pi to several machines or Kubernetes.
- Modular: every component is useful alone and works with the others.
- One control plane with a CLI, a UI, sign-in and permissions.
- A way to learn how a cloud is built, with the reasons for each decision written down.

**Not goals:** matching the breadth of a commercial cloud, hosting it for others, or being
production ready before it has been tested as such.

## Rules for components

1. Each has its own repository, releases and documentation.
2. Each runs from its own config file, without the control plane.
3. They talk over open standards (HTTP, CloudEvents, OCI), so any one can be replaced.
4. No component requires another.
5. Each reports health and metrics, and reloads its config without a restart.

## Shape

```
        CLI      UI
          \      /
        control API --- identity and permissions
             |
   pointsman   runner   timer   relay   gateway
```

| Component | Job |
|---|---|
| pointsman | route events |
| runner | run functions, scale to zero |
| control plane | keep what is running equal to what was declared |
| CLI, UI | clients of the control API |
| timer | send events on a schedule |
| relay | turn database outbox rows into events |
| gateway | HTTP entry and TLS |
| starter | set up the whole set with one command |

## Open questions

- How functions receive events and reply: decided in the runner design.
- How the control plane reaches components on other machines: decided before stage 5.
