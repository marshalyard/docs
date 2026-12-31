# Functions

Status: **partly built**. Steps 1 to 5 of the [delivery order](#delivery-order) are done, except on a
Raspberry Pi; what was built is in [roundhouse's changes](../changes/roundhouse.md). The limits below
are starting guesses.

## Purpose

[Stage 2](../roadmap.md) runs functions, in WebAssembly first (2a) and then in containers (2b): an event from
[pointsman](../components/pointsman/design.md) runs one function on one machine. That needs a new
component, **roundhouse**: in a rail yard, the building where engines of
different kinds are kept and sent out to work. This page designs it, and how events reach it.

**Decided:** roundhouse has its own repository and works alone from its own config file. It is open
to any runtime: WebAssembly, containers and packages in different languages
([ADR 4](../adr/0004-pluggable-runtimes.md)). WebAssembly is built first.

**The rule for every function:** it receives an HTTP request carrying a CloudEvent, and answers
with an HTTP response. Only the sender differs: pointsman for background events, gatehouse (the API
gateway) when a client is waiting.

**Assumed, not confirmed:** the first function receives an event, may call an HTTP API, and keeps
no state.

**Not goals for stage 2:** signalbox, sign-in, public addresses, building or uploading
functions, stored state, workflows, several machines, or running code from strangers.

## The big picture

```
stage 2     sender ---> pointsman ---> roundhouse ---> function ---> HTTP API
                        stores,        limits,     (Wasmtime)
                        retries        isolates

stage 5     normal HTTP:       client <--> gatehouse <---------------> roundhouse
            answer later:      client ---> gatehouse ---> pointsman ---> roundhouse
```

To pointsman, a function is an ordinary destination; to roundhouse, pointsman is an ordinary HTTP
client. Neither requires the other.

## Flows

**An event.** pointsman stores it, answers `202`, and posts it to roundhouse. The status the
function returns decides whether pointsman retries. The response body is discarded.

**An HTTP request (stage 5).** From outside, gatehouse is a normal HTTP API: a client sends a
request, waits, and gets the function's status, headers and body. Inside, gatehouse makes the
request an event by adding headers to it, and sends it straight to roundhouse:

```
POST /orders/42?notify=yes          as the client sent it
Authorization: Bearer ...           as the client sent it
ce-specversion: 1.0                 added by gatehouse
ce-id: 7f3a...
ce-source: /gatehouse/shop/orders   the tenant and the route
ce-type: http.request

{"total": 5}                        as the client sent it
```

This is how CloudEvents are sent over HTTP in binary mode, so there is no format of our own and
nothing to convert in either direction. A function that does not care ignores the headers, so an
existing web application needs no adapter.

| Route | Path | The client gets |
|---|---|---|
| normal (the default) | client <-> gatehouse <-> roundhouse | the function's response |
| accept and answer later | client -> gatehouse -> pointsman -> roundhouse | `202`; the event is stored and retried |

- **Normal requests are not stored or retried.** pointsman cannot serve them: it answers `202` once
  an event is stored, and discards what the function returns.
- **Forged events.** gatehouse removes any `ce-*` headers that a client sends. Real events from outside go
  to pointsman, from someone with an account.
- **`GET` and other requests without a body.** The [CloudEvents HTTP
  binding](https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/bindings/http-protocol-binding.md) covers
  methods that support a body, so these carry the same headers but may not count as CloudEvents under the standard.
- **Answer-later routes** lose the method, path, query and other headers in pointsman, which keeps
  only the event's attributes, `content-type` and trace headers.
  [gatehouse](gatehouse.md#requests-that-are-answered-later) makes attributes of what matters.

Considered and rejected: wrapping the request in an event body, which needs a format for requests
and responses and an adapter for existing applications; and a request and reply mode in pointsman,
which adds a second path that skips its log, retries and dead letters.

## Is pointsman the event bus?

pointsman already does the central work of one: it stores events, filters them, sends each to many
receivers, and retries for each separately. A route with its destination is a subscription. There
are no topics; matching on `type` and `source` does their job.

| Missing | Today | Proposal |
|---|---|---|
| Managing subscriptions | one config file, reloaded as a whole | signalbox (the control plane) keeps them as resources and writes the file (stage 4) |
| Tenancy | built: shared, with limits for each tenant; policies decide who may claim which `source` | open to separate instances later ([ADR 11](../adr/0011-shared-pointsman.md)) |
| Replay | none; the log is deleted once delivered, and replay is a stated non-goal | dead-letter replay first, when needed; full replay deferred |
| Consumers that pull | none; pointsman only pushes | siding, the planned queue (stage 7), as a pointsman destination |

**Recommendation:** pointsman is the event bus. Do not add a broker, and do not add an API for
managing subscriptions to pointsman yet: it would compete with the file over which is right.

A broker would bring pull and replay, but is a second durable store doing much of what pointsman
does. Revisit it if replay or ordering becomes a real need, and the API if people who use pointsman
alone ask for it.

### Scaling the configuration

A file that is replaced as a whole suits a handful of subscriptions edited by hand, not thousands
that change all the time: one bad entry rejects the whole change. The intended fix, designed with
signalbox, is for signalbox to **send changes one resource at a time**, each accepted or rejected
on its own, to both pointsman and roundhouse. The file stays for standalone use. Nothing is built
for this in stage 2.

Better reloading does not remove limits inside pointsman, which signalbox's design must respect.
None of them has been measured:

- Removing a subscription takes two reloads, and waits for its pending events. With the default
  retries that can be over an hour.
- Every destination reads the whole log and skips what is not its own, so work grows with events
  times subscriptions.
- Each destination reserves 40 open files by default. At a limit of 1,024, about 24 destinations
  leave pointsman its minimum of 16 connections.

## Approaches considered

| | For | Against |
|---|---|---|
| **A. HTTP handler** (`wasi:http`), our own roundhouse | a standard interface; the same contract fits events, client requests and containers | a function that needs the event reads its headers, or uses a library |
| **B. Typed event function**, our own WIT interface | pleasant to write | our own standard and libraries for each language; containers need a second contract |
| **C. Build on [Spin](https://spinframework.dev/v4/http-trigger)** | most of the work exists, with SDKs | its application format and release pace become ours; containers do not fit; less is learnt |

**A**, because one contract covers events, replies and containers. B can come later as a library on
top of it. C is the fallback if roundhouse proves too much work; Spin 4 documents a 0.3 release
candidate of `wasi:http`, so functions might need changes to move.

## roundhouse design

### Config

Same conventions as pointsman: unknown keys stop startup, `roundhouse check` validates, `${NAME}` and
`${file:/path}` are read, and `SIGHUP` reloads all or nothing.

```yaml
server:
  listen: 0.0.0.0:8090
  max_request_size: 64KiB
  max_concurrency: 16          # calls at once, all functions
  auth: { token: "${ROUNDHOUSE_TOKEN}" }  # in its own header, not Authorization
defaults:                      # per function, overridable
  start_timeout: 10s           # waiting for an instance to start
  timeout: 3s                  # running, once started
  max_waiting: 32              # requests held while instances start
  memory: 64MiB
  concurrency: 4
functions:
  order-mail:
    runtime: wasm
    component: /etc/roundhouse/order-mail.wasm
    env: { MAIL_TOKEN: "${MAIL_TOKEN}" }
    allow_http: ["https://api.mail.example"]
```

The matching pointsman destination:

```yaml
destinations:
  order-mail:
    url: http://roundhouse:8090/functions/order-mail
    concurrency: 4             # no more than the function's
    sign_for: roundhouse       # or, without stationmaster, a Roundhouse-Token header
```

### Runtimes

One contract for all of them: an HTTP request comes in, and an HTTP response goes back.

| Runtime | The author provides | roundhouse runs it | When |
|---|---|---|---|
| `wasm` | a component | in Wasmtime, in its own process | stage 2a |
| `container` | an image that listens on a port | as a container it starts and stops | stage 2b |
| `package` | source and dependencies for a language | inside a base container for that language, which serves HTTP and calls the handler | not scheduled |

```yaml
functions:
  resize:  { runtime: container, component: "ghcr.io/example/resize@sha256:9c1e…" }
  report:  { runtime: package, language: python, path: /etc/roundhouse/report.zip, handler: app.handle }
```

- A package always runs in a container, never as a bare process, which could read the machine's
  files and other functions' secrets.
- A new language is a new base image, not a change to roundhouse.
- Who builds a package's dependencies, and when, is open.

### Function contract

What follows is for WebAssembly, the first runtime.

- A function is a component that exports `wasi:http/incoming-handler` 0.2.
- It receives an HTTP request carrying a CloudEvent. From pointsman that is a `POST`, in binary or
  structured mode. From gatehouse it is the client's request with event headers added, and the
  client's `Authorization` header reaches the function.
- roundhouse passes the request on unchanged, except for removing its own token header. It does not
  require the event headers, so a function can be called with plain `curl`.
- For pointsman, `2xx` means done. Other statuses are explained [below](#status-codes).
- Each WebAssembly call gets a fresh instance. Nothing in memory survives.
- **It may run more than once for one event.** With no state, it cannot detect that itself, so it
  should pass the event's `source` and `id` to the API it calls as an idempotency key.

### What a container function says

An outline, so that a function's description does not have to change when containers are built. What runs them, and
how that is kept safe, is [stage 2b's own design](containers.md).

```yaml
kind: Function
name: shop-api
runtime: container
code: shop-api@sha256:9c1e…    # the image; the same field as for every runtime
timeout: 30s
memory: 256MiB                 # of one instance
concurrency: 80                # calls at once, in all instances together
env: { MODE: live }
allow_http: ["https://api.example.com"]
container:                     # only for this runtime
  port: 8080
  per_instance: 20             # calls at once in one instance; default 1
  start_timeout: 10s
  max_waiting: 32
  idle_after: 5m               # then an instance is stopped
  command: ["serve"]           # default: the image's own
```

- **Shared fields mean the same for every runtime.** What only one needs is in a section named after it. A WebAssembly
  function with `container` is refused, as is any unknown field.
- **`concurrency` stays the limit on calls.** For WebAssembly every call has its own instance, so nothing changes
  there. For a container, it and `per_instance` say how many instances there can be: 80 and 20 make 4. A separate
  limit on instances would only be able to contradict them.
- **One call at a time is the default for `per_instance`,** as an application that cannot do more would fail in ways
  that are hard to find.
- **The port** is also given as the variable `PORT`, as in [Cloud
  Run](https://cloud.google.com/run/docs/container-contract), so that many images work unchanged. An instance is ready
  when it accepts a connection there.
- **`allow_http` must be kept to, or refused.** If the engine cannot limit where a container connects to, a function
  that relies on it must not run.
- **No files last,** no volumes and no choice of a user or of privileges. An image that needs them is refused, not run
  differently.
- **An image for several processors** is a list of images. roundhouse refuses lists today, and has to pick its own
  from it.

### Runtime interface

A sketch, not compiled:

```rust
trait Runtime {
    /// Load and check once, at start or reload.
    async fn prepare(&self, spec: &FunctionSpec) -> Result<Box<dyn Function>, PrepareError>;
}

trait Function {
    /// One call, within the limits in its spec. Dropping the future must stop the work.
    /// `usage` is kept up to date meanwhile, so it is known for failed and abandoned calls too.
    async fn call(&self, request: Request<Bytes>, usage: Arc<Usage>)
        -> Result<Response<Bytes>, CallError>; // Crashed, TimedOut, ResponseTooLarge
}
```

Everything else (HTTP, tokens, concurrency, metrics, traces) stays outside the runtime. For
containers and packages, `prepare` would fetch the image and `call` would forward the request to a
running container. Unlike a WebAssembly instance, a container is slow to start, so that runtime
must keep instances warm, reuse them and stop idle ones. It does this behind `call`; whether the
interface also needs a way to stop or drain a function is settled in stage 2b, so the
interface is not final until then.

### Scale to zero

A function with no requests should use nothing. A WebAssembly function already does: an instance
exists only during a call. A container is stopped when idle, and the next request has to start it.

roundhouse holds that request while the instance starts. Up to `max_waiting` requests wait, each
for at most `start_timeout`; more are refused. Running time is limited separately by `timeout`.
With several machines, something must also choose where to start a function; that is a later
design.

### Life of a call

1. Check the token, find the function and read the request.
2. Take a concurrency slot. If an instance is starting, wait for it, within `max_waiting` and
   `start_timeout`. If all instances are busy, answer `429`.
3. Create or choose an instance and start the clock.
4. Run it, and hold the response until it is complete. If roundhouse streamed, pointsman could
   read a `200` and count the event as delivered before the function failed. Normal requests can
   be streamed later, if [the caller asks](gatehouse.md#answers-bit-by-bit).
5. Answer, discard the instance, record the usage.

If the caller disconnects, the call is stopped.

## Status codes

Through gatehouse, the client gets the status as it is. For events from pointsman, what happens is
fixed by its code: `2xx` is delivered; `408`, `429`, `5xx`, a timeout or a
connection error is retried; anything else goes to dead letters at once.

| Case | roundhouse answers | pointsman |
|---|---|---|
| Function answers | the function's status | by the rule above |
| Function crashes or exceeds memory | `500` | retries |
| Function exceeds its time | `504` | retries |
| Response too large | `502` | retries |
| No free slot, or too many waiting | `429` with `Retry-After` | retries |
| No instance within `start_timeout` | `503` with `Retry-After` | retries |
| roundhouse stopping | nothing: it refuses the connection | retries |
| Request too large | `413` | dead letter |
| Bad token | `401` | dead letter |
| Unknown function | `404` | dead letter |

- A function that passes on a `404` from an API sends its event to dead letters. Function authors
  need to know this.
- A wrong token or name loses no events, but fills the dead letters, and nothing replays them yet.
  So deploy a function before its route, and let roundhouse accept two tokens during a change.
- `429` uses up one of pointsman's 25 attempts, so a function that is overloaded for about an hour
  loses events to dead letters. Match the two concurrency settings.

## Limits, isolation and tenancy

**Time.** For events, waiting, starting and running together must stay under pointsman's delivery
timeout, 5 s by default, or pointsman sends the event again while the first call is still going.
The 3 s default for running leaves room for WebAssembly, where starting takes well under a
millisecond. A container function that receives events needs a longer timeout on its pointsman
destination. roundhouse cannot see that setting, so the two must be changed together.
[Epoch interruption](https://docs.wasmtime.dev/api/wasmtime/struct.Config.html#method.epoch_interruption)
stops a busy function, but not one waiting in a host call, so the whole call also has a timer.

**Taking turns.** A busy function must give way to others every few milliseconds, not only be
stopped at its limit. Otherwise a few of them occupy every processor thread and everything else
waits. Wasmtime's epochs can do this too.

**Memory.** A limit per instance. The worst case is `max_concurrency` times the memory limit, 1 GiB
above, plus roundhouse.

**Access.** No files and no raw sockets. Outgoing HTTP goes only to hosts in `allow_http`, checked
in Wasmtime's hook for [outgoing requests](https://docs.rs/wasmtime-wasi-http/48/wasmtime_wasi_http/p2/index.html).
Redirects are not followed for the function. A function sees only its own `env`.

**Trust.** WebAssembly separates functions within one process, so a flaw in Wasmtime affects all of
them. Such flaws occur: [48.0.12](https://github.com/bytecodealliance/wasmtime/blob/release-48.0.0/RELEASES.md),
of 17 December 2026, fixed several. roundhouse must follow security releases quickly, and is for
tenants who trust each other.

**Tenancy.** A function belongs to the `default` tenant or to one named in the config, and is then called
at `/tenants/<tenant>/functions/<name>`. Metrics carry the tenant ([ADR 7](../adr/0007-tenants.md)). Limits for a
tenant as a whole are not built yet.

## Health, metrics, traces and usage

- `/healthz` and `/readyz`. A function that cannot be loaded stops startup, or rejects the reload.
- `/metrics`: calls by function and result, duration, calls running, refused calls, and time to
  prepare.
- Traces: a span for each call, under pointsman's delivery span. The function receives its
  `traceparent`; passing it to an API is the function's job at first.
- Usage: calls, run time, peak memory and errors, as [observability](../architecture/observability.md)
  asks. Counters are lost on restart, so they are not yet the durable record it wants.

## Measured

A throwaway test on 26 December 2026: Wasmtime 48.0.12, one 306 KB Rust function that reads a
CloudEvent and answers with JSON, called inside one process without a network. One run on each
machine, all with 4 processors, so read the numbers as rough.

| | ARM server (Neoverse N2, Linux) | x86 server (EPYC, Linux) | 2015 desktop (i5-6600, macOS) |
|---|---|---|---|
| Compile the function | 116 to 154 ms | 139 to 161 ms | 166 to 169 ms |
| Load it already compiled | 8 to 9 ms | 1 ms | 1 to 4 ms |
| One call in a fresh instance, median | 0.08 ms | 0.07 ms | 0.12 ms |
| The same, 99th percentile | 0.11 ms | 0.13 ms | 0.22 ms |
| Calls per second, 16 callers | 33,000 | 25,800 | 21,300 |
| Memory when idle | 16 MB | 20 MB | 5 MB |
| Memory for each waiting call | 0.11 MB | 0.10 MB | 0.07 MB |
| Program size | 21 MB | 26 MB | 24 MB |
| Normal call while 8 functions loop | 2.0 s, or 0.55 s with turns | 2.0 s, or 0.55 s with turns | 2.3 s, or 0.63 s with turns |

The call figures use Wasmtime's pooling allocator. A crash, an endless loop, too much memory and
sleeping past the limit were each stopped on all three, and the next call succeeded.

**What this decides**

- **A fresh instance for every call is affordable.** There is no need to reuse instances.
- **Use the pooling allocator.** On Linux, without it, 16 callers got about 8,000 calls per second,
  a third to a quarter as many.
- **Keep compiled functions on disk.** Loading one is at least ten times faster than compiling.
  Wasmtime trusts these files completely, so roundhouse loads only files it wrote itself, and never
  accepts one from a user.
- **Make functions take turns**, as described under [limits](#limits-isolation-and-tenancy).

**Still a risk: a Raspberry Pi.** Its processor is much slower than these, so only the memory
figures are likely to carry over. The pooling allocator also reserves a large range of addresses
for each instance, and a Pi's kernel may offer less of it than a server's. Check both before
claiming support.

## Platform choices

| Choice | Reason |
|---|---|
| `wasi:http` 0.2 | [WASI 0.3](https://github.com/WebAssembly/WASI/releases) is released, but Wasmtime calls its 0.3 HTTP module [experimental, and not ready for production](https://github.com/bytecodealliance/wasmtime/blob/release-48.0.0/crates/wasi-http/src/p3/mod.rs) |
| Wasmtime 48 | every 12th version has [24 months of support](https://docs.wasmtime.dev/stability-release.html), others two; it needs [Rust 1.95](https://github.com/bytecodealliance/wasmtime/blob/release-48.0.0/Cargo.toml) |
| 64-bit Linux with glibc | on ARM this is [Tier 2](https://docs.wasmtime.dev/stability-tiers.html); musl and 32-bit ARM are Tier 3. So the image cannot copy pointsman's static musl build |
| Rust for the first function | its `wasm32-wasip2` target is [Tier 2](https://doc.rust-lang.org/nightly/rustc/platform-support.html) |

[Go](https://component-model.bytecodealliance.org/language-support/building-a-simple-component/go.html)
and [Python](https://github.com/bytecodealliance/componentize-py) have tools for building
components, but we have not checked them with `wasi:http` 0.2. JavaScript's
[ComponentizeJS](https://github.com/bytecodealliance/ComponentizeJS) calls itself experimental.

## Testing

- Test functions that crash, loop, sleep, use too much memory, answer too much, and call a host that is not allowed,
  and start too slowly. Each must give the status in the table and leave roundhouse serving others. Later runtimes
  must pass the same tests.
- End to end with the real pointsman: delivery, retry after a crash, dead letter on `404`, and
  killing roundhouse during a call.
- On `x86_64` and `aarch64` in CI, and on a real Raspberry Pi before release.

## Delivery order

1. **Spike, thrown away.** Done, except on a Raspberry Pi: see [measured](#measured).
2. **One function, alone.** Config, `check`, the contract and the runtime interface, called with
   `curl`.
3. **Limits.** Time, memory, concurrency, allowed hosts, and the misbehaving test functions.
4. **With pointsman.** Status codes and end-to-end tests. This meets the roadmap's goal for stage 2a.
5. **Operating.** Reload, clean shutdown, metrics, traces, usage, image and release.
6. **Containers (stage 2b).** Its own design first: the container engine, warm instances, stopping
   when idle and limiting outgoing traffic. The interface changes here if it has to.

## Open questions for the owner

1. Is pointsman the event bus, with subscriptions managed by signalbox?
2. Is the first function right: one event in, perhaps one HTTP call, no state? What would it do?
3. Which Raspberry Pi is the smallest to support, and who can test on one?
4. Is Rust alone enough for the first release?
5. Should dead-letter replay in pointsman come before functions are used for real work?
6. Which language should packages support first?
