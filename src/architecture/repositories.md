# Repositories, CI and releases

This is the target. Today there are `docs`, `.github`, `toolkit`, `telegraph`, `pointsman`,
`roundhouse`, `stationmaster`, `goodshed` and `trainset`. Each tags every merge ([ADR 8](../adr/0008-tag-every-merge.md)) through the shared
workflows in `.github`. pointsman still builds its image and binaries with its own copy. `trainset` has
no image, so it builds its programs itself. The shared checks, for the pull request title and the link to `docs`, are in `toolkit`.

## Repositories

| Repository | Holds |
|---|---|
| one per component | its code, its documents, its releases |
| `telegraph` | the Rust library that components share: config, HTTP, traces, metrics, stopping. Code that two components need goes here and is not copied |
| `docs` | platform documents, and the book that shows every component's |
| `.github` | organisation profile, the shared workflow that tags every merge, contribution and security files |
| `trainset` | the tested set of versions, one-command setup, end-to-end tests |
| `toolkit` | the [contributor toolkit](../design/toolkit.md), the checks for a linked `docs` pull request and a typed title, and the version rule |

Every component repository has:

- a protected `main`, changed only through pull requests and squash merges, with the title check
  required, and a rule that makes version tags permanent;
- a `README.md` and `docs/`, shown in the book ([ADR 5](../adr/0005-component-documents.md));
- the licence `MIT OR Apache-2.0` (documents here are CC BY 4.0).

## Checks on every pull request

Formatting, linting with warnings as errors, tests, and a check of dependency licences and known
vulnerabilities. The pull request must also link to one in `docs` that records the change, and its
title must say the kind of change, because the title sets the next version.

## Releases

Every merge into `main`, in every repository, is tagged and released by shared workflows in
`.github` ([ADR 8](../adr/0008-tag-every-merge.md)): one that tags, and one that also builds and
publishes a component. Nobody tags by hand.

1. The workflow reads the title of the merged pull request and takes the next version from it:
   `feat:` is a minor version, `fix:`, `docs:` and `chore:` a patch, and a breaking change a minor
   version while the component is `0.x` and a major one after. A body line `Release-As: 1.0.0`
   overrides the rule, for the move to `1.0`.
2. It tags the merge commit `vX.Y.Z`. The tag is the version; the build takes it from there.
3. For a component, it builds:
   - binaries for `aarch64` and `x86_64` Linux;
   - a container image for both, published to the GitHub container registry as the full version,
     the minor version and `latest`;
   - release notes: the pull request title, links to it and its record in `docs`, and any
     `BREAKING CHANGE:` text.

A repository with nothing to build, such as `docs` or `telegraph`, gets the tag only. Components name
telegraph by its tag, so each moves to a new version in a pull request of its own. Tags cannot be moved or
deleted; nobody is meant to create one by hand. Tagging and building are one run, because a tag pushed with a workflow's own token
does not start another workflow.

While a component is at `0.x`, a minor version may break compatibility and a patch version may
not.

The `trainset` repository then moves to the new version in a pull request, and its end-to-end tests
decide whether the set still works.
