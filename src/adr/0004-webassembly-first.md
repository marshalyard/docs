# 4. Run functions as WebAssembly first

Status: Proposed, 2026-12-25

## Context

The runner must be small and start quickly, down to a Raspberry Pi. Containers accept any language but are heavier.

## Decision

Run WebAssembly with Wasmtime first, behind an interface that lets containers be added.

## Consequences

Small footprint and a strong sandbox. Fewer languages work well, and existing applications need changes.
