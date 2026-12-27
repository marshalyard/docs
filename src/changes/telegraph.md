# telegraph changes

What changed in telegraph and why, newest first.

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
