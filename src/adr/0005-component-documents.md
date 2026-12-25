# 5. Component documents live with the code and are read centrally

Status: Accepted, 2026-12-25

## Context

Readers should find everything in one place. Documents also need to change together with the code
they describe. The options were:

- write everything in this repository: one place, but a code change needs a second pull request,
  so documents fall behind;
- keep documents in each component and link to them: they stay current, but readers jump between
  places;
- write them in each component and assemble them into this book.

## Decision

Documents about one component are written in its repository. This book copies them in when it is
built. Documents about the platform as a whole (architecture, decisions, standards and designs that
span components) are written here.

## Consequences

There is one place to read, and a change to code and its documents is one pull request. The book
is rebuilt daily, or by hand, so it can be up to a day behind. It shows each component's `main`
branch, which may describe work not yet released. A new page has to be listed in
`scripts/components.py` and `src/SUMMARY.md`, and a component that moves or deletes a listed file
breaks the build until this repository is updated.
