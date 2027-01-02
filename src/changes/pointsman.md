# pointsman changes

What changed in pointsman and why, newest first.

## 2027-01-02: events from gatehouse's routes

pointsman takes events from a route of gatehouse without a policy, if they are for the route's own tenant. This is for
[requests that are answered later](../design/gatehouse.md#requests-that-are-answered-later).
[Pull request](https://github.com/marshalyard/pointsman/pull/36)

## 2026-12-31: lines wait until logbook knows pointsman

Lines that logbook turned away for this are sent again instead of being dropped. [Pull request](https://github.com/marshalyard/pointsman/pull/35)

## 2026-12-31: pointsman's own lines go to logbook

New `logbook:` setting. A line about a delivery is about its destination, so a tenant can read why one is failing.
[Pull request](https://github.com/marshalyard/pointsman/pull/34)

## 2026-12-30: The log's records come from telegraph

The record format and recovery of the log are now in telegraph, where [logbook](../design/logbook.md) uses them too.
The files on disk are unchanged. [Pull request](https://github.com/marshalyard/pointsman/pull/33)

## 2026-12-30: What a deleted tenant had is thrown away

Step 4 of [deleting a tenant](../design/tenant-deletion.md#delivery-order): pointsman removes what waits for a deleted
tenant's destinations, their retries and dead letters, without delivering, then the destinations, and takes no more
events for it, also when its own config file still names them. No released stationmaster tells of a deletion yet.
[Pull request](https://github.com/marshalyard/pointsman/pull/32)

## 2026-12-29: It counts what is used

The fifth step of the [health and usage design](../design/health-usage.md): pointsman counts the events each tenant had accepted, and the deliveries, failed attempts and dead letters of each subscription. With this, `yard usage` shows numbers.
[Pull request](https://github.com/marshalyard/pointsman/pull/31)

## 2026-12-29: It says how it is

The third step of the [health and usage design](../design/health-usage.md): pointsman tells signalbox whether it is ready and
which version it is. With this, `yard status` is complete. [Pull request](https://github.com/marshalyard/pointsman/pull/30)

## 2026-12-29: Subscriptions from signalbox

pointsman can take its destinations and routes from [signalbox](../design/signalbox.md), one `subscription` each. It
accepts nothing until it knows them all, and removing one delivers what waits first. A tenant is there while it has a
subscription. signalbox does not send them yet. [Pull request](https://github.com/marshalyard/pointsman/pull/29)

## 2026-12-28: A retry never comes early

A retry could come up to 1 ms sooner than its wait, or than the `Retry-After` of the receiver, said. The due time is now
rounded up. [Pull request](https://github.com/marshalyard/pointsman/pull/28)

## 2026-12-28: No more destinations than there is room for

An operating system limits how many files a program may have open, and connections count too. If pointsman runs out, it
stops. It worked out at the start how many connections it can serve, but destinations that a reload added later took
files from those connections, and far too many destinations were accepted at the start as well.

- **Destinations that do not fit are refused, with the reason:** at the start, by `pointsman check` and by a reload,
  which then keeps the old config. Each needs its `concurrency` and 8 more files.
- **Destinations are kept half of what the limit leaves,** so that a reload can add some. With a low limit fewer
  connections are served at once than before: 480 with a limit of 1,024 and one destination, where it was 920. Further
  ones wait. With a limit of 65,536 nothing changes for them.

**Before you update,** run the new `pointsman check` on your config, with the same limit as pointsman has. A config with
more than 23 destinations of the default `concurrency` no longer starts with a limit of 1,024, as many containers have.
Raise it with `--ulimit nofile=65536`, or lower the `concurrency`. Only Linux has this check.

pointsman also moves to telegraph 0.9, which brings two things:

- A client that takes nothing of its answer for 30 seconds is disconnected.
- The name of a tenant in the config that starts or ends with `-` gives a warning. A later version will refuse it.

[Pull request](https://github.com/marshalyard/pointsman/pull/27)

## 2026-12-28: Starting without a destination

`destinations: {}` with `routes: []` is now accepted, so pointsman can start before there is anything to deliver to,
as [trainset](../design/trainset.md) needs for a new platform. Until there is a route, events get `422`, as events without a
matching route always did.

Leaving either out is still an error, so that a file emptied by accident changes nothing. Without destinations, old
events no longer stay on disk.
[Pull request](https://github.com/marshalyard/pointsman/pull/26)

## 2026-12-27: Tenants

Several tenants can share one pointsman, as [ADR 11](../adr/0011-shared-pointsman.md) decided. Each has its own
destinations and routes in the config, and its own address, such as `/tenants/shop/events`. An event only
meets the destinations of its tenant, and its tenant is stored with it. What names no tenant belongs to
`default`, so existing configs and data keep working.

Each tenant can be limited in disk space, waiting events, events per second and destinations. Over a limit it
gets `429`, and the others notice nothing. Metrics are labelled by tenant.

Limits alone were not enough. The log frees space only behind the slowest destination, so one receiver that
hangs would have kept every tenant's events on disk. The waiting events of such a destination now move to a file
of its own.

Connections, the queue for writing and a crash are still shared, so this is for tenants who trust each other.
Going back to an older version is not possible while events of other tenants are stored.
[Pull request](https://github.com/marshalyard/pointsman/pull/25)

## 2026-12-27: Senders are checked, and deliveries signed

With a `stationmaster` section in the config, pointsman checks who sends each event and whether a policy
lets them, by the event's own `type` and `source`. It uses its own copy of the policies, so it goes on while
[stationmaster](../design/stationmaster.md) is down. The old single token still works for as long as it is
configured.

A destination with `sign_for: roundhouse` gets signed deliveries, so roundhouse needs no shared token any
more. This is set for each destination, because whoever receives such a token can call functions for a
minute. An outside webhook must never get one.

Cedar would have taken the binary over its 10 MB target. It is now built for size, and is 8.2 MB. A
checked event takes 0.17 ms of CPU time instead of 0.04 ms. Both are measured on an x86_64 Mac.

Everything still belongs to the tenant `default`. Tenants come next, with their limits, as
[ADR 11](../adr/0011-shared-pointsman.md) asks.
[Pull request](https://github.com/marshalyard/pointsman/pull/24)

## 2026-12-27: Shared code comes from telegraph

pointsman no longer has its own code for reading a config, serving HTTP, sending traces and stopping.
It uses [telegraph](telegraph.md), which roundhouse uses too, so a fix there reaches both.

Three things change for users. A request that its client abandons is recorded in traces, as an error.
Durations may be written in days, such as `7d`. A mistake in the config no longer shows a value that
came from a variable or a file, as it may be a secret.
[Pull request](https://github.com/marshalyard/pointsman/pull/23)

## 2026-12-26: Throughput measured on Linux

pointsman's design had only macOS figures, and none for the container. It now has Linux figures
for a normal build and for the musl build the image uses, over the log alone and over HTTP. Both
pass the target of 10,000 durable events a second with 256 clients and fall short with 64 or
fewer, which is the same as on macOS. The musl build is about a third slower at 64 clients and a
fifth at 1,024, so its allocator is the next thing to try if low concurrency matters. The figures
vary by up to two times from run to run on the laptop used, and `aarch64` is not measured. The
binary is 7.2 MB and an idle container uses 2.3 MiB. [Pull request](https://github.com/marshalyard/pointsman/pull/22)

## 2026-12-26: Connections fit the limit on open files

pointsman could be stopped by opening enough connections, with no token needed. A container
usually starts with 1,024 as its limit on open files and pointsman took up to 4,096 connections;
once they used the files up, the log could not open its next segment, or a delivery could not read
one, and either stopped the process. No event was lost, but it was down until restarted. It found
this while measuring throughput in the container. pointsman now leaves room for the files the rest
of the process needs and serves fewer connections when the limit is low, saying so when it starts.
The rest wait in the operating system's queue. [Pull request](https://github.com/marshalyard/pointsman/pull/21)

## 2026-12-26: The published image is tested

Each release now pulls the image from the registry the way a user would, on `x86_64` and
`aarch64` machines, checks that it is the image for that machine and reports the released version,
and runs the same test that CI runs on a freshly built one. Before, nothing ran the published
image. The test is its own workflow, so it can also be run by hand against any version. If it
fails the release stays, and the failed run says not to trust the image.
[Pull request](https://github.com/marshalyard/pointsman/pull/20)

## 2026-12-26: Tracing

With `tracing.endpoint` set, pointsman sends a span for each request and each delivery attempt to
an OpenTelemetry collector, as [designed](#2026-12-26-tracing-designed). Each attempt passes its
own `traceparent` to the destination, so a receiver that traces carries on from it, and a trace
that the caller did not sample is passed on unsampled. A collector that is down or slow costs
spans, not events: they are dropped and counted in `pointsman_spans_total`. Log lines about an
event given up on carry its `trace_id`, and at most one is written a second per destination so an
outage does not flood the log. Off by default; changing it needs a restart. No new dependency, and
the release binary is 7.2 MB on Linux. [Pull request](https://github.com/marshalyard/pointsman/pull/19)

## 2026-12-26: Tracing, designed

pointsman's [design](https://github.com/marshalyard/pointsman/blob/main/docs/design.md#tracing)
now says how it will trace: spans for each request and each delivery attempt, sent to an
OpenTelemetry collector as OTLP over HTTP with JSON, off unless an endpoint is set. JSON over HTTP
needs no new dependency, so the binary stays small. It also names the counters in `/metrics` that
are pointsman's usage data, without tenant labels, which wait for the control plane's design.
Nothing is built yet. [Pull request](https://github.com/marshalyard/pointsman/pull/18)

## 2026-12-26: Every merge is released

Every merge into `main` is now tagged and released, as [ADR 8](../adr/0008-tag-every-merge.md)
describes. The shared workflow in `.github` tags the merge with the next version from the pull
request title, and pointsman's own workflow builds the image and binaries with that version. The
tag is the version, so `Cargo.toml` and `Cargo.lock` hold `0.0.0` and the Dockerfile puts the real
version in when it builds. The first merge after this one is `v0.1.0`, and the image moves from a
tag pushed by hand to this. [Pull request](https://github.com/marshalyard/pointsman/pull/17)

## 2026-12-26: Releases

Pushing a version tag such as `v0.1.0` published the container image for `x86_64` and
`aarch64` to the GitHub container registry, and a release with a static binary for each. The first
release, 0.1.0, ships everything in stage 1 of the [roadmap](../roadmap.md). The workflow lives in
pointsman until a second component needs it, then moves to `.github`
([ADR 6](../adr/0006-versions-and-releases.md)). [Pull request](https://github.com/marshalyard/pointsman/pull/16)

## 2026-12-26: Container image

pointsman can be built as a small container image that runs without root, tested on `x86_64` and
`aarch64`, so that it can run on a Raspberry Pi or a cluster. It is published with the first release.
[Pull request](https://github.com/marshalyard/pointsman/pull/15)

## 2026-12-26: Dead-letter size limit

`dead_letter_max_size` limits how much a destination's dead letters may take, so that one broken
receiver cannot use up the disk limit that all destinations share. It is off unless set. At the
limit the oldest letters are discarded, logged and counted. [Pull request](https://github.com/marshalyard/pointsman/pull/14)

## 2026-12-26: Help flag

`pointsman --help` and `-h` print the usage and exit 0, so asking for help is no longer an
error. [Pull request](https://github.com/marshalyard/pointsman/pull/13)

## 2026-12-26: Contributor toolkit

pointsman now sets up the [contributor toolkit](../design/toolkit.md): a `CLAUDE.md`, the plugin
with its change-code skill, and a check that each pull request links to one here. This gives
contributors the project's way of working without having to explain it. [Pull request](https://github.com/marshalyard/pointsman/pull/12)
