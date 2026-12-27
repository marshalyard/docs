# 12. Function code lives in our own registry, goodshed

Status: Accepted, 2026-12-27

## Context

roundhouse reads a function's WebAssembly from a path on its own disk. That suits one machine and one person.
With more machines, or tenants who deploy for themselves, the code has to come from somewhere shared.

The plan so far had two such places. [signalbox](../design/signalbox.md) would store WebAssembly, and
containers would come from an image registry. Each further runtime could have added another.

The options:

| | For | Against |
|---|---|---|
| A. signalbox stores WebAssembly, a registry stores images | no new component for WebAssembly | two ways to deploy, and large files in the control plane |
| B. An existing registry, such as Zot or GitHub's | works today | nothing learned; its own accounts and permissions beside stationmaster's |
| **C. Our own registry** | one way for every runtime, with our tenants and permissions | the most work, and one more program to run |

marshalyard exists to learn how a cloud works by building one. A registry is a good part to build: it is small
enough to finish, and has a public standard to be measured against.

## Decision

We build **goodshed**, named after the shed where a rail yard keeps goods before they are loaded. It does
what ECR does on AWS.

1. **It speaks a standard, not a protocol of ours:** the
   [OCI distribution specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md),
   which `docker push` uses. The official
   [conformance tests](https://github.com/opencontainers/distribution-spec/tree/main/conformance) run in its CI.
2. **It holds the code of every runtime.** WebAssembly is stored as the
   [CNCF's guidance](https://tag-runtime.cncf.io/wgs/wasm/deliverables/wasm-oci-artifact/) describes, container
   images as they are. A new runtime needs no new place.
3. **Code is named by its digest.** A tag such as `v2` can move, so it is resolved to a digest when a function is
   deployed. What runs is then exactly what was deployed, and rolling back means naming the earlier digest.
4. **stationmaster decides** who may push and pull, for each tenant. The space used is counted and limited for
   each tenant too.
5. **roundhouse keeps what it has fetched,** and checks it against its digest. Functions it already has start
   while goodshed is down.
6. **Nobody has to use it.** A path on disk still works in roundhouse, and so does any other registry that
   follows the standard, as [ADR 1](0001-modular-components.md) asks.

**Compiled functions stay out of it.** They are a cache on each machine. They only fit one kind of processor and
one version of Wasmtime, and Wasmtime runs them without checking them, so they must not come from elsewhere.

## Consequences

- Every runtime is deployed the same way, and signalbox stores only digests. Its design changes with this
  record.
- goodshed comes before functions in containers, which cannot work without a registry.
- A full installation runs one more program. Its memory on a Raspberry Pi has to be measured.
- Whoever can push the code of a function decides what it does. Pushing is therefore as sensitive as deploying.
- Files live on goodshed's own disk at first. Once [depot](../roadmap.md#later-stages) exists, they can move there.
- [ADR 3](0003-existing-security-components.md) still holds: hashing, signatures and TLS come from established
  libraries.

**Left to its [design](../design/goodshed.md):** how `docker login` works with tokens from stationmaster, how files that nothing uses are
found and deleted safely, whether tenants share identical files, and whether pushed code is signed.
