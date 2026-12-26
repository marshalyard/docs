# 6. Components version independently and are tested as a set

Status: Accepted, 2026-12-25. Partly superseded by [8](0008-tag-every-merge.md): a release is no
longer a person's tag when ready, but every merge into `main`.

## Context

Each component must be usable alone ([ADR 1](0001-modular-components.md)), and people setting up
the whole platform need to know which versions work together. The options were:

- independent versions, with tested sets;
- one version for the whole platform, which is simple to explain but lets one unfinished
  component hold up the others;
- independent versions only, leaving users to find combinations that work.

## Decision

Each component has its own semantic version, starting at `0.x` while things can still break, and
releases when it is ready. The `trainset` repository pins a set of versions that has been tested
together. Pushing a tag builds the binaries and container images for ARM and x86. The checks are
written once in the `.github` repository and called by each component.

## Consequences

Components stay standalone. The tested set and its end-to-end tests have to be maintained. A
change to the shared checks affects every component at once.
