# 13. trainset uses Docker Compose

Status: Accepted, 2026-12-28

## Context

[trainset](../design/trainset.md) sets up the whole platform on one Linux machine, such as an old laptop, a Raspberry Pi or a rented
server. Something has to start the components, restart them, keep them apart and collect their logs.

| | For | Against |
|---|---|---|
| **A. Docker Compose** | images are built and tested already; the same on every distribution; well known; later components that are not ours, such as Dex or a log store, come as images | Docker must be installed; its service runs as root and uses memory |
| B. Programs under systemd | nothing to install; the least memory; good isolation too | our programs need glibc 2.36, so some distributions are too old; every program from elsewhere must be packaged; two ways to test |
| C. Podman with [Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) | no service as root; systemd starts it | versions differ much between distributions; fewer people know it |
| D. A small Kubernetes, such as k3s | made for this | far more to run and learn than the platform itself, on one machine |

## Decision

A. trainset writes an ordinary `compose.yaml` and calls `docker compose`.

## Consequences

- Docker is the only requirement, and trainset can install it.
- Whoever may use Docker controls the machine. Only root may, unless the owner changes that.
- The memory that Docker itself uses is measured on a small machine. If it is too much for a Raspberry Pi, B is the way to go
  back to, as the components' configs stay the same.
- Functions in containers (stage 2b) need a container engine too. This does not decide whether roundhouse may use Docker, which
  would give it control of the machine.
