# 16. A small helper holds the container engine

Status: Accepted, 2026-12-28

## Context

[Functions in containers](../design/containers.md) need a container engine. [ADR 13](0013-trainset-uses-compose.md) left open whether
roundhouse may use Docker, as whoever uses it freely controls the machine. roundhouse faces the network and reads what functions answer, so it
must be assumed that someone takes it over one day.

| | For | Against |
|---|---|---|
| A. roundhouse has Docker's socket | the least work | taking over roundhouse is taking over the machine |
| B. A proxy in front of the socket that filters requests | exists already | it has to recognise every dangerous setting, also those that Docker adds later |
| **C. A small helper of our own, turntable, alone holds the socket** | it is asked for "an instance of this image with this much memory" and decides the rest itself, so a dangerous setting cannot be asked for; works with any engine that has Docker's API | one more program to build, install and keep safe |
| D. roundhouse starts containers itself, with runc or youki | no service, the least memory | roundhouse needs many rights; images, networks and cleaning up are ours |
| E. A microVM for each instance, with Firecracker | the strongest walls | needs KVM, and is tested on servers only; images, kernel and network are ours to build |

## Decision

C. turntable speaks Docker's API. It starts with Docker's default runtime, runc. An engine without root and
[gVisor](https://gvisor.dev/docs/) can be chosen in its config, and are built and tested as a step of their own.

A second part of it, the gate, is on the functions' networks and has no access to the engine. All calls to and from functions
go through it.

## Consequences

- Whoever takes over roundhouse can start restricted containers within turntable's limits, but does not get the machine.
- turntable itself is worth as much as the engine. It stays small, has no network port, and reads nothing from functions except their output.
- With runc and an engine that runs as root, a mistake in the kernel or in runc is still enough for a function to get the machine. So until
  the stronger walls are built and tested, container functions are for code that the owner trusts.
- Tenants who do not trust each other need at least gVisor. (Until 2027-01-02 this also said an engine without root;
  [why that changed](../design/containers.md#why-gvisor-in-the-ordinary-engine).)
- Without turntable, roundhouse runs WebAssembly functions as before.
- Outgoing calls can be limited to HTTP and to allowed hosts, but programs have to use the proxy variables.
- microVMs stay possible behind turntable, without a change to roundhouse.
