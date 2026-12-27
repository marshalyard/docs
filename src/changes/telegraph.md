# telegraph changes

What changed in telegraph and why, newest first.

## 2026-12-27: Components connect and listen

`connection` keeps the items that a component holds the same as those on a server. It is the first step
of [stationmaster](../design/stationmaster.md#delivery-order), which will send policies this way, and
signalbox will send functions and subscriptions. It follows the
[design](../design/signalbox.md#how-changes-reach-a-component), which changed in three places while
building it: the server keeps no history of changes, a refused change is tried again by itself, and
restoring a backup gives the server a new identity.

Nothing uses it yet, and **nothing is signed yet**: the server checks callers as it likes, but the
component trusts whoever answers. Signing is the next step. A component writes its whole copy again
after a change, which suits hundreds of items; many thousands are not measured.

`server::serve` can now send an answer bit by bit. Existing components need no change.
[Pull request](https://github.com/marshalyard/telegraph/pull/2)

## 2026-12-27: First modules

[telegraph](https://github.com/marshalyard/telegraph) is the Rust library that components share. It
starts with what pointsman and roundhouse each had a copy of: reading and checking a config file,
serving HTTP with limits, health and metrics endpoints, an HTTPS client, traces, and stopping
cleanly. Something that only one component needs stays in that component.

Where the two copies differed, the better one was kept. When the components move to telegraph, in
pull requests of their own, these things change:

- **pointsman:** a request that its client abandons is recorded in traces, durations may be written
  in days, such as `7d`, and a mistake in the config no longer shows a value that came from a
  variable or a file, as it may be a secret.
- **roundhouse:** it can send traces to an `https` collector with a certificate from a private
  authority. A `tracing` section without an `endpoint` means that tracing is off, and is no longer an
  error.

[Pull request](https://github.com/marshalyard/telegraph/pull/1)
