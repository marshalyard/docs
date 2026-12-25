# Contributor toolkit

Status: proposed, not built.

## Why

Contributors who use an AI coding tool should get the project's way of working without having to
explain it each time, spend no more tokens than the task needs, and use a model suited to it.

## What

A public repository, `marshalyard/toolkit`, packaged as a Claude Code plugin. Component
repositories enable it in their settings, so there is one copy.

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
  the organisation profile says that AI is used.
- Someone without access to a model can still run a skill with the one they have.
- Each skill stays short and points to the documents instead of repeating them.

## Saving tokens

In order of expected effect: one task per session, with decisions kept in the documents; a small
`CLAUDE.md`; searching before reading whole files; a cheaper model for mechanical work. An agent
starts with no context and reads again, so it is used for wide searches and independent review,
not for small edits.

## Done when

Two real tasks are done with and without the toolkit, with the same model for the main session,
and their token use and results are recorded here. A part that does not help is removed.

## Order

1. `CLAUDE.md` template and the change-code skill, tried on pointsman.
2. The three agents.
3. The other skills, each when first needed.

## Open questions

- The exact plugin and marketplace layout, checked against Claude Code's documentation when built.
- Whether to support other AI coding tools, for example through an `AGENTS.md` file.
