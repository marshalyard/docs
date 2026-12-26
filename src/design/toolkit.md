# Contributor toolkit

Status: **first stage built** (the `CLAUDE.md` template, the change-code skill and the
documentation check), with the pull request title check and the tag action added for
[ADR 8](../adr/0008-tag-every-merge.md), in [marshalyard/toolkit](https://github.com/marshalyard/toolkit). The agents
and other skills are not.

## Why

Contributors who use an AI coding tool should get the project's way of working without having to
explain it each time, spend no more tokens than the task needs, and use a model suited to it.

## What

A public repository, `marshalyard/toolkit`, packaged as a Claude Code plugin named `marshalyard`
and listed in its own marketplace. Component repositories enable it in their settings, so there is
one copy. A plugin cannot ship a `CLAUDE.md`, so each component holds a copy of the template.

A contributor who trusts the folder gets the marketplace, and installs the plugin once per clone:
`claude plugin install marshalyard@marshalyard --scope project`.

The plugin has no version number, so every commit to the toolkit's `main` is a new version.

| Part | Contents | Loaded |
|---|---|---|
| `CLAUDE.md` template | the few rules that always apply, under 40 lines | every session |
| Skills | change code, write a decision record, start a component, release | when the task needs it |
| Agents | search, implement, review, each with a fixed model | when started |

| Work | Model |
|---|---|
| Finding code, reading logs, mechanical edits | Haiku |
| Features, tests, documents | Sonnet |
| Architecture, decision records, hard bugs, security review | Opus |

Skills and agents name model tiers, not versions, so they do not go stale.

## Rules

- Anyone can use it: no personal settings, addresses or paths, and no other plugin needed.
- Nobody needs it to contribute. The rules it applies are written in this book, and checks in CI
  enforce what can be enforced.
- A person decides and is responsible for every change. Commits carry no AI attribution lines;
  the organisation profile says that AI is used. Component settings turn Claude Code's off.
- Someone without access to a model can still run a skill with the one they have.
- Each skill stays short and points to the documents instead of repeating them.

## Every change is documented centrally

Each change to a component comes with a pull request in `docs`, and the two link to each other.

- The component's own documents still change in the code pull request
  ([ADR 5](../adr/0005-component-documents.md)).
- The `docs` pull request adds one entry to that component's change page,
  `src/changes/<component>.md`: what changed, why, and the link to the code pull request. It also updates the architecture, roadmap or decisions when
  the change affects them.
- The change-code skill opens both and adds the links.
- A shared CI check fails a component pull request whose description has no link to a `docs` pull
  request. This also covers people who do not use the toolkit. It reads only the description; a
  reviewer checks that the link is the right one.
- The `docs` pull request is merged after the code pull request, and closed if that one is.

## Saving tokens

In order of expected effect: one task per session, with decisions kept in the documents; a small
`CLAUDE.md`; searching before reading whole files; a cheaper model for mechanical work. An agent
starts with no context and reads again, so it is used for wide searches and independent review,
not for small edits.

## Found while building

A line in `CLAUDE.md` saying to change code through the skill was not enough: in a trial, the
session changed the code without it. An instruction at the top to invoke the skill before editing
any file worked in the next trial.

## Done when

Two real tasks are done with and without the toolkit, with the same model for the main session,
and their token use and results are recorded here. A part that does not help is removed.

## Order

1. `CLAUDE.md` template, the change-code skill and the documentation check, tried on pointsman.
2. The three agents.
3. The other skills, each when first needed.

## Open questions

- Whether to support other AI coding tools, for example through an `AGENTS.md` file.
