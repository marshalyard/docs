# Repositories, CI and releases

This is the target. Today there are `docs`, `.github` and `pointsman`, which runs its own checks
and releases by tag, with its own release workflow until a second component needs it. There is no `starter` repository yet; the one shared check is in `toolkit`.

## Repositories

| Repository | Holds |
|---|---|
| one per component | its code, its documents, its releases |
| `docs` | platform documents, and the book that shows every component's |
| `.github` | organisation profile, shared workflows, contribution and security files |
| `starter` | the tested set of versions, one-command setup, end-to-end tests |
| `toolkit` | the [contributor toolkit](../design/toolkit.md) and the check for a linked `docs` pull request |

Every component repository has:

- a protected `main`, changed through pull requests and squash merges;
- a `README.md` and `docs/`, shown in the book ([ADR 5](../adr/0005-component-documents.md));
- the licence `MIT OR Apache-2.0` (documents here are CC BY 4.0).

## Checks on every pull request

Formatting, linting with warnings as errors, tests, and a check of dependency licences and known
vulnerabilities. The pull request must also link to one in `docs` that records the change.

## Releases

A component releases by pushing a tag such as `v0.2.0` ([ADR 6](../adr/0006-versions-and-releases.md)).
The tag builds:

- binaries for `aarch64` and `x86_64` Linux;
- a container image for both, published to the GitHub container registry;
- release notes, listing the changes since the last tag and anything that breaks.

While a component is at `0.x`, a minor version may break compatibility and a patch version may
not.

The `starter` repository then moves to the new version in a pull request, and its end-to-end tests
decide whether the set still works.
