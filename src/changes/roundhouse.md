# roundhouse changes

What changed in roundhouse and why, newest first.

## 2027-01-02: a killed instance may have been out of memory

If an instance of a container function was killed and Docker gives no reason, the function's log now says "it ended with
code 137: killed, perhaps because it was out of memory". It only gave the code before. [Pull request](https://github.com/marshalyard/roundhouse/pull/26)

## 2027-01-02: WebAssembly functions call only the public internet

`allow_http` no longer lets a WebAssembly function call this machine or its network, [as for
containers](../design/containers.md#network). Who writes a function through signalbox may not be who owns the machine.
**A function that calls an internal address needs an exception** in `server.allow_internal`, which only the owner can
write. The request goes to the address that was checked, so a name that changes in between does not help. `https` now
trusts the authorities of the system. [Pull request](https://github.com/marshalyard/roundhouse/pull/25)

## 2027-01-02: functions in containers can call others

`allow_http` now works for [functions in containers](../design/containers.md#network), and needs turntable 0.3.0.
roundhouse hands the list over, and turntable's gate lets those calls out and no others. What the gate refuses is in the
log of the function, so its owner sees which address is missing. [Pull
request](https://github.com/marshalyard/roundhouse/pull/24)

## 2027-01-02: as many containers as the calls need

Step 4 of [functions in containers](../design/containers.md#delivery-order). A function gets more instances when calls
wait, and one that had no call for `idle_after` is stopped. So a function that nobody calls uses no memory.

- **One place decides** which call goes where and which instance is let go, so a call never goes to one that is being
  stopped. A test tries this in 2,000 random orders.
- **An instance has to take a connection before it gets calls,** and the first call uses that same connection.
- **When turntable has no room,** the instance that has been idle for the longest is stopped, also one of another
  tenant. It had no calls, so that tenant's next call is slower, and nothing fails.
- **New metrics** for instances, starts and waiting.

[Pull request](https://github.com/marshalyard/roundhouse/pull/23)

## 2027-01-02: an image can be a function

Step 3 of [functions in containers](../design/containers.md#delivery-order). An image that answers HTTP is a function with
`runtime: container`, called like any other. [turntable](../design/containers.md#turntable) starts it with the first
call, and the calls go through its gate. There is one instance, which runs until the function is changed or roundhouse
stops. Stopping it when nobody calls is the next step.

- **`check` starts nothing.** To begin a session at turntable would end the instances of the roundhouse that runs. So
  `check` asks the registry for the image, and turntable only whether it is ready.
- **A roundhouse starts without turntable,** and fetches the images once it is there. The WebAssembly functions should
  not wait for it.
- **`max_memory` is only for WebAssembly,** which reserves that much for each call. What a container may have is
  turntable's `memory_per_instance`.
- **New refusals:** `503` with `not-started`, and `429` also when too many calls wait. The time that a call waits does not
  count as running, neither for its `timeout` nor in what its tenant used.
- **The log does not say which instance** a line is from, as there is only one. It is added with the next step.

[Pull request](https://github.com/marshalyard/roundhouse/pull/22)

## 2026-12-31: lines wait until logbook knows roundhouse

Lines that logbook turned away for this are sent again instead of being dropped. [Pull request](https://github.com/marshalyard/roundhouse/pull/21)

## 2026-12-31: roundhouse's own lines go to logbook

With `logbook:` set, what roundhouse says itself is kept there too, and what it says about one function is among that
function's lines. [Pull request](https://github.com/marshalyard/roundhouse/pull/20)

## 2026-12-30: the lines of functions go to logbook

Part of step 4 of the [logbook design](../design/logbook.md#delivery-order). With a `logbook` section in the config,
what a function prints can be searched there. [Pull request](https://github.com/marshalyard/roundhouse/pull/19)

## 2026-12-30: Log lines with the time and the call

Step 1 of [logbook](../design/logbook.md#delivery-order). Each line that a function prints has the time, the function,
the call, the trace and the event's ID, so `docker logs roundhouse | grep call=…` shows one call. Secret values that the
function was given show as `***`. The lines look different from before. [Pull request](https://github.com/marshalyard/roundhouse/pull/18)

## 2026-12-29: It counts what is used

The fifth step of the [health and usage design](../design/health-usage.md): roundhouse counts the calls of each function, those that failed or were turned away, and their run time.
[Pull request](https://github.com/marshalyard/roundhouse/pull/17)

## 2026-12-29: It says how it is

The third step of the [health and usage design](../design/health-usage.md): roundhouse tells signalbox whether it is ready and
which version it is. [Pull request](https://github.com/marshalyard/roundhouse/pull/16)

## 2026-12-29: The signalbox code that telegraph shares

The `signalbox:` section, how signalbox is followed, and the stand-in for it in the tests now come from telegraph,
where pointsman takes them from too. roundhouse's own copies are gone. It behaves as before; only the message for a
refused address reads differently.
[Pull request](https://github.com/marshalyard/roundhouse/pull/15)

## 2026-12-28: Functions from signalbox

With a `signalbox:` section in its file, roundhouse takes its functions from [signalbox](../design/signalbox.md), and
`yard apply` is enough to make one run. Code is fetched beside the connection, so a slow registry holds up only what is
in it. roundhouse checks each function itself as well: code only from a registry, and only the variables of its own
tenant.

With signalbox, a change of roundhouse's file needs a restart. trainset does not set any of this up yet.
[Pull request](https://github.com/marshalyard/roundhouse/pull/14)

## 2026-12-28: A reload loads only what changed

Every reload used to make a new engine and load all functions. Now the engine stays, and only functions that differ
are loaded: those with other settings, or whose file has other contents. If one function cannot run, everything stays
as it was, as before. [signalbox](../design/signalbox.md) needs this to apply one function at a time.

Measured with 20 functions and a debug build, for a change to one of them:

| | before | after |
|---|---|---|
| another setting: served after | 0.08 s | 0.05 s |
| another setting: reload finished after | 2.3 s | 0.09 s |
| new code: served after | 0.75 s | 0.56 s |
| new code: reload finished after | 3.1 s | 0.56 s |

Most of the time before went into letting go of the old engine. That held up no call, but the next change had to wait
for it. New code still has to be compiled, which is most of what is left.

The new `server.max_memory` is the largest `memory` that a function may ask for, as the engine reserves its room when
it is made. Existing configs go on without it: the room is then 256 MiB, or that of the largest function if that is
more. A new `max_memory`, `max_concurrency` or `compiled_ttl` still loads every function.
[Pull request](https://github.com/marshalyard/roundhouse/pull/13)

## 2026-12-28: roundhouse's own answers are marked

An answer that is not the function's now has the header `Roundhouse-Refused`, with the reason in a word, such as
`not-found`, `busy` or `crashed`. [gatehouse](../design/gatehouse.md) needs it: a `404` that a function gives is for the
client, and one of roundhouse means that the route is wrong. A function cannot send this header itself.

Statuses stay as they were, so nothing changes for pointsman or other callers.
[Pull request](https://github.com/marshalyard/roundhouse/pull/12)

## 2026-12-28: Starting without a function

`functions: {}` is now accepted, so roundhouse can start before there is anything to run, as
[trainset](../design/trainset.md) needs for a new platform. Functions come with a later reload.

Leaving `functions` out is still an error. Otherwise a file emptied by accident would remove every function at the
next reload.
[Pull request](https://github.com/marshalyard/roundhouse/pull/11)

## 2026-12-28: Code from a registry

`component` can now name code in [goodshed](../design/goodshed.md#roundhouse-fetches-code), or in another
registry that follows the OCI standard, instead of a file on roundhouse's own machine. It must have a digest, and
what arrives is compared with it.

With `sign_for: goodshed`, roundhouse asks in the name of the function, so goodshed gives it the code of its own
tenant and no other's. The code is kept on disk for each tenant, and functions start from there while goodshed is
down.

When it starts, roundhouse now prints its public key before it loads the functions, as the key must be registered
before goodshed gives it anything. Nothing changes for functions in files.
[Pull request](https://github.com/marshalyard/roundhouse/pull/10)

## 2026-12-27: No code of its own for tenants

roundhouse used its own code to name and address what belongs to a tenant. It now uses that of
[telegraph](telegraph.md), as pointsman does. Nothing changes for users.

Its README and example now show how pointsman calls functions without a shared token: with
`sign_for: roundhouse` on the destination, since pointsman 0.4.
[Pull request](https://github.com/marshalyard/roundhouse/pull/9)

## 2026-12-27: stationmaster decides who may call

With a `stationmaster` section in the config, roundhouse checks who sent each call and whether a policy
lets them, with its own copy of the policies. It goes on while [stationmaster](../design/stationmaster.md)
is down. The caller's token never reaches the function. The old single token still works for as long as it
is configured, so that callers can move one by one.

Functions can belong to a tenant, and are then called at `/tenants/shop/functions/resize`. Existing
functions belong to the tenant `default` and keep their address.

pointsman does not sign its deliveries yet, so it still needs the old token.
[Pull request](https://github.com/marshalyard/roundhouse/pull/8)

## 2026-12-27: Shared code comes from telegraph

roundhouse no longer has its own copy of the code for reading a config, serving HTTP, sending traces
and stopping. It uses [telegraph](telegraph.md), as pointsman does.

Two things change for users. Traces can go to an `https` collector with a certificate from a private
authority, if the system trusts it. A `tracing` section without an `endpoint` means that tracing is
off, and is no longer an error. Functions still reach only servers with a public certificate.
[Pull request](https://github.com/marshalyard/roundhouse/pull/7)

## 2026-12-27: Image, binaries and cleanup

Every merge now publishes a container image and binaries for `x86_64` and `aarch64`. The binaries need
glibc 2.36 or newer, as Wasmtime supports musl less well. The workflow that does this was
pointsman's; it moved to `.github`, so that components share one.

Compiled functions that nothing has used for 7 days are removed from disk, or after
`storage.compiled_ttl` if that is set. With this, stage 2a is built, but not yet tested on a Raspberry
Pi. [Pull request](https://github.com/marshalyard/roundhouse/pull/6)

## 2026-12-27: Reload and traces

`SIGHUP` loads the config and every function again, and changes nothing if any of it is wrong.
Running calls finish on the old version and still count towards the limits. Changing the address,
the storage path or tracing needs a restart.

With `tracing` set, each call is a span under its caller's, so an event can be followed from the
request that sent it, through pointsman, to the function. Failed, refused and abandoned calls are
recorded too, and their log lines carry the trace ID. An `https` collector needs a certificate from a
public authority. Compiled copies of old functions are not removed from disk yet.
[Pull request](https://github.com/marshalyard/roundhouse/pull/5)

## 2026-12-27: Health, metrics, usage and a clean stop

roundhouse serves `/healthz`, `/readyz` and `/metrics`, as every component
[must](../architecture/observability.md). For each function it counts calls by how they ended, and
measures run time and peak memory, for failed and abandoned calls too; these are also the function's
usage. When asked to stop, it refuses new callers and lets running calls finish, for up to 25
seconds.

Two things differ from the design, which now says so. The runtime records what a call uses while it
runs, because nothing is returned when the caller leaves. And a stopping roundhouse refuses
connections, where the design had it answer `503`; pointsman retries both. Traces are still missing.
[Pull request](https://github.com/marshalyard/roundhouse/pull/4)

## 2026-12-27: Events from pointsman

roundhouse is now tested with a released pointsman: events arrive whole, are tried again after a
crash, become dead letters when the function refuses them, and survive a burst or roundhouse being
killed during a call. roundhouse itself did not have to change. The README explains which settings
have to match, as pointsman sends up to 32 events at once by default and a function takes 4.

This meets the goal of [stage 2a](../roadmap.md#stage-2a-roundhouse-functions-in-webassembly). The
stage is not done until roundhouse reports health, metrics, traces and usage.
[Pull request](https://github.com/marshalyard/roundhouse/pull/3)

## 2026-12-27: Limits for each function

`concurrency` limits how many calls of one function run at once, so that one busy function cannot
take every place. `allow_http` lists the addresses a function may send HTTP requests to; until now
every request was refused. The scheme, host and port must match exactly, and redirects are not
followed. This completes the limits in the [design](../design/functions.md#limits-isolation-and-tenancy).

One limit was added to the design: a call has at most 10 requests open at once, and more wait. Each
takes up an open file, and without files roundhouse could serve nobody. HTTPS trusts public
certificate authorities only, so an API with a private one cannot be called yet.
[Pull request](https://github.com/marshalyard/roundhouse/pull/2)

## 2026-12-27: The first working version

roundhouse runs WebAssembly functions from a config file and answers HTTP requests with them, at
`/functions/<name>`. It is called the same way whoever calls, so pointsman's events and gatehouse's
client requests will both arrive there. Every call gets a fresh sandbox with limits on time, memory
and response size, no files and no network. Busy functions take turns, and compiled functions are
kept on disk, both as the [measurements](../design/functions.md#measured) suggested.

Two things were added to the design. Function names are up to 63 lowercase letters, digits and `-`,
so that they can name a host or a container later. A call may hold at most 1,000 handles to requests,
headers and the like, because these use roundhouse's memory and not the function's.

Limits for each function on concurrency and on the hosts it may call, reloading, a clean shutdown,
health and metrics endpoints and an image are still missing, and pointsman has not been connected
yet. [Pull request](https://github.com/marshalyard/roundhouse/pull/1)
