# 2. Build our own control plane

Status: Accepted, 2026-12-25

## Context

Something must keep the running components equal to what was declared. Building on Kubernetes operators is less work, and a CLI that only writes config files is simpler still.

## Decision

Write our own control plane, named signalbox. Kubernetes is one place it can run.

## Consequences

It works without Kubernetes and is the main thing to learn. It is the most work, including recovery from failures that Kubernetes would handle.
