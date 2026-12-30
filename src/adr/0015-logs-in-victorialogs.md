# 15. Logs are stored in VictoriaLogs, behind our own logbook

Status: Replaced by [ADR 17](0017-own-log-store.md) on 2026-12-30; accepted on 2026-12-28

## Context

[logbook](../design/logbook.md) shows tenants what their functions wrote. Something has to store and search the lines,
on machines as small as a Raspberry Pi. We build things to learn from them, but use an existing engine where the
engine is not the point, as with SQLite, Cedar and Wasmtime. Here the point is what surrounds the store: tenants,
permissions, limits and following.

| | A. [VictoriaLogs](https://docs.victoriametrics.com/victorialogs/) 1.57.0 | B. [Loki](https://github.com/grafana/loki) 3.6.24 | C. Our own files |
|---|---|---|---|
| Licence | [Apache 2.0](https://github.com/VictoriaMetrics/VictoriaLogs) | AGPL 3 | ours |
| ARM | 64 and 32 bit | 64 bit checked | yes |
| Ready after (measured) | 0.3 s | 17 s | not built |
| Memory at rest (measured) | 8 MiB | 81 MiB | a few MiB expected |
| Memory after 200,000 lines (measured) | 177 MiB | 242 MiB | not built |
| Disk for them (measured) | 12 MB | 45 MB | plain text is the size of the lines |
| Tenants | [numbers in a header](https://docs.victoriametrics.com/victorialogs/#multitenancy); without it, tenant 0 | [names in a header](https://grafana.com/docs/loki/latest/operations/multi-tenancy/); without it, refused | a folder for each |
| Age | [one for all](https://docs.victoriametrics.com/victorialogs/#retention) | [for each tenant](https://grafana.com/docs/loki/latest/operations/storage/retention/), from 24 h | exact, for each |
| Size | one limit for all | none found in its page on retention | exact, for each |
| Deleting some lines | [for rare cases](https://docs.victoriametrics.com/victorialogs/#how-to-delete-logs) | not tried | a file at once; single lines need rewriting |
| Following | [5 s late](https://docs.victoriametrics.com/victorialogs/querying/#live-tailing) by default | not tried | ours to make |
| On one disk | made for it | its file system store is [not supported for production](https://grafana.com/docs/loki/latest/operations/storage/filesystem/) | made for it |

Measured once, on a Mac with an Intel processor, with 200,000 lines of two tenants and 20 functions. The formats
differed (JSON lines for A, OTLP for B), so the numbers show the order of size and no more. Nothing was measured on
ARM.

**C is closer than it looks.** pointsman already has a log in segments, about 1,000 lines of code. With a file per
tenant and day, limits and deletion would be exact, which neither A nor B offers. Reading 520 MiB of plain lines and
looking for a text took 1.8 s on the same Mac, probably from memory, so at our size a search needs no index. But
compression, indexes for longer times, and damage after a crash would be ours too, and it would be the second storage
engine that we maintain.

## Decision

A. VictoriaLogs stores and searches. **Only logbook speaks to it.** logbook decides who reads and writes, sets the
limits, passes new lines to followers, and offers an API of its own that does not show which store is behind it.

## Consequences

- One more program that is not ours runs on the machine, in a container without a way out. Its versions are part of
  trainset's set.
- Limits per tenant work on what comes in, not on what is stored, and the age is the same for all.
- A request that forgets the tenant would be answered from tenant 0. logbook never uses 0, and its tests check every
  request.
- The store can be replaced, by C for example, without changes in components, `yard` or yardmaster. Old lines need not
  be moved, as they are gone after a week.
- We learn less about storing logs than with C. If exact limits turn out to matter, or as an exercise of its own, C is
  the way to go.
- Memory on a Raspberry Pi has to be measured before this enters trainset's set.
