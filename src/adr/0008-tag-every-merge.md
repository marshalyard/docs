# 8. Every merge into main is tagged and released

Status: Accepted, 2026-12-26

## Context

[ADR 6](0006-versions-and-releases.md) said a component releases when it is ready, by a person
pushing a tag. That leaves `main` ahead of the last release for as long as nobody remembers to tag,
and it makes each release a separate piece of work. The options were:

- a person tags when ready, as before;
- every merge into `main` is tagged, with the version worked out from the change;
- every merge is tagged, and the version is chosen by a person on each pull request.

`main` changes only through pull requests with squash merges, so each merge is one commit with one
title, and the title already says what kind of change it is (`feat:`, `fix:`, `docs:`, `chore:`).

## Decision

Every merge into `main`, in every repository, creates a tag `vX.Y.Z` on the merge commit. Nobody
tags by hand. A shared workflow in `.github`, called by each repository, does it.

**The version comes from the title of the merged pull request**, which becomes the commit title:

| Title | While `0.x` | From `1.0` |
|---|---|---|
| `feat:` | minor | minor |
| `fix:`, `docs:`, `chore:`, anything else | patch | patch |
| `!` after the type, or a `BREAKING CHANGE:` line in the body | minor | major |

A repository with no tag starts from `v0.0.0`, so its first `feat:` is `v0.1.0`. Leaving `0.x` is
a person's decision: a commit body line `Release-As: 1.0.0` sets the version instead of the rule.
A check on every pull request fails a title that does not follow the table, because the version
depends on it.

**The tag is the version.** The build takes the version from the tag, and files such as
`Cargo.toml` hold a placeholder. Nothing commits to `main` to bump a number, and no pull request
has to edit one.

**Every tag is a release.** For a component, the tag builds binaries and container images for
`aarch64` and `x86_64`, tags the image with the full version, the minor version and `latest`, and
publishes release notes: the pull request title, a link to it and to its record in `docs`, and any
`BREAKING CHANGE:` text. A repository with nothing to build, such as `docs`, has only the tag.

A tag rule on each repository makes tags permanent: they cannot be moved or deleted. Creating one
cannot be limited to the workflow, because a repository rule cannot name a workflow's own token
as the exception, so a person with write access could tag by hand. The next merge continues from
the highest tag, so a stray tag costs a version number, not a broken release.

The rest of ADR 6 stands: components version independently, `trainset` pins a tested set, and a
change to the shared checks affects every component at once.

## Consequences

A change is released when it merges, so what is on `main` is what can be run, and there is no
release day. Releases are small and frequent, and a documents-only change in a component also
makes one. The pull request title now matters, and is checked.

A tag pushed with a workflow's own token does not start another workflow. Tagging and building are
therefore one run of the shared workflow, in that order, and the run fails visibly if the build
does, leaving a tag without a release that is fixed by the next merge.

Two merges close together are tagged in order, one at a time. Moving to `1.0` and any exception
need a person to write the footer.
