# 4. Run functions through pluggable runtimes

Status: Accepted, 2026-12-25

## Context

The platform should run more than one kind of function. WebAssembly is small and starts quickly,
down to a Raspberry Pi, but fewer languages work well with it. Containers accept any language and
existing applications, and are heavier. MicroVMs such as Firecracker isolate more strongly, and
need Linux with hardware virtualisation.

## Decision

The runner runs functions through a runtime interface, so that runtimes can be added without
changing the rest of the platform. WebAssembly with Wasmtime is built first, then containers.
MicroVMs may follow.

## Consequences

Users can choose a runtime for each function. The interface has to be designed before there is a
second runtime to test it against, so it may need to change when containers arrive. A machine
offers only the runtimes it can support.
