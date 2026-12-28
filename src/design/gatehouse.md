# gatehouse

Status: **decided, not built**. Every number is a starting guess.

## Purpose

The gatehouse is where someone from outside enters the yard: they say where they want to go, show who they are if they
have to, and are let through or not. gatehouse is the platform's API gateway. It gives a function a public address.

**Goals**

- To a client it is an ordinary HTTP API. Nothing about the request or the answer shows that a function is behind it.
- To a function, a request is an event like any other, with the headers described in
  [functions](functions.md#flows).
- Nothing is reachable by accident: a function has no public address until someone writes a route, and the route says who may
  use it.
- One tenant's traffic does not stop another's.
- It works alone, from its own file, as every component does.

**Not goals for version 1:** TLS of its own ([below](#tls)), WebSockets, answers that are sent bit by bit, caching,
compression, changing bodies, API keys for customers, several gatehouses that share their limits, or calling anything but
functions and pointsman.

## The big picture

```
client ---TLS---> Caddy ---HTTP---> gatehouse ---> roundhouse ---> function
                  certificates,     routes,    \
                  HTTP/2 and 3      identity,   '-> pointsman      answer later (step 4)
                                    limits
```

1. Caddy, which [trainset](trainset.md#opening-it-to-other-machines) already brings, ends TLS and passes the request on.
2. gatehouse finds the route by host, path and method. If there is none, the answer is `404`.
3. It counts the request against the limits, and checks the caller if the route asks for it.
4. It removes what a client may not send, adds the event's headers, and calls the function **in the name of the route**.
5. The status, headers and body of the function go back to the client.

gatehouse keeps nothing about a request. If it restarts, clients try again, and no event is lost, as none was accepted.

## Routes

```yaml
server:
  listen: 0.0.0.0:8040
  behind: [172.18.0.0/16]           # proxies whose X-Forwarded-For is believed; default none
  max_request_size: 1MiB
  max_concurrency: 256              # requests at once, all routes
storage: { path: /var/lib/gatehouse }   # its key and the copy of the policies
stationmaster: { url: "http://stationmaster:8060", public_key: "3f9a…" }
roundhouse: { url: "http://roundhouse:8090" }
defaults:                           # for each route, overridable
  timeout: 30s
  concurrency: 32
  rate: { per_client: 20/s, all: 200/s }
hosts:
  shop.example: { tenant: shop }
tenants:
  shop:
    routes:
      orders:
        host: shop.example
        path: /orders/*
        methods: [GET, POST]        # default all
        to: orders-api              # a function of this tenant
        access: public              # or stationmaster; there is no default
```

- **One host has one tenant.** Only the operator writes `hosts`, so a tenant cannot take over another's name, or
  part of its paths. With `domain: apps.example`, each tenant also gets `<tenant>.apps.example` without being listed.
- **`path` is exact, or ends in `/*`.** `/orders/*` fits `/orders`, `/orders/` and everything below. The longest one
  wins; then one that names the method wins over one that does not. Two routes that fit the same requests equally well are refused
  when the config is loaded, so the order in the file never matters.
- **No patterns, regular expressions or rewriting.** The function gets the whole path as the client sent it. A web
  application in one function has the route `/*` and does the rest itself.
- **`access` has to be written.** A forgotten line must not make something public.
- Without `stationmaster`, only `public` routes are possible, and gatehouse sends the old `Roundhouse-Token`, if one is
  configured.

**Paths are not guessed at.** Two programs that read a path differently are a classic way around a rule for `/admin`. So
gatehouse compares the path as it is, and answers `400` to one with `.` or `..` as a part, with a `\`, or with an encoded
`/`, `\`, `.` or zero byte. This also keeps a request inside the function that it was sent to, as the path is put after
`/functions/<name>`.

### Later, from signalbox

A route becomes a resource, `kind: Route`, and an item for gatehouse, like [functions and
subscriptions](signalbox.md#resources). A host becomes `kind: Host`, for operators.

| To | the caller needs |
|---|---|
| make a route | `gatehouse:PutRoute` on it, **and** `roundhouse:CallFunction` on its target, as with a subscription |
| make a route `public` | also `gatehouse:OpenRoute` on it, which the ready-made policy `admin` has and `developer` has not |
| read or delete one | `gatehouse:ReadRoute`, `DeleteRoute` |
| call one with `access: stationmaster` | `gatehouse:CallRoute` |
| give a host to a tenant | `gatehouse:PutHost`, for operators |

signalbox makes the function first and the route after it, and deletes in the other order.

## From a request to an event

```
POST /orders/42?notify=yes                              from the client
Host: shop.example                                      from the client
Authorization: Bearer …                                 from the client
content-type: application/json                          from the client
ce-specversion: 1.0                                     added
ce-id: 0b6f…                                            added, new for each request
ce-source: /gatehouse/shop/orders                       added: the tenant and the route
ce-type: http.request                                   added
ce-time: 2026-12-28T13:00:00Z                           added
ce-caller: stationmaster:shop:account/ci                added, if gatehouse checked who it is
x-forwarded-for: 203.0.113.9                            replaced: the client's address
x-forwarded-proto: https                                replaced
x-forwarded-host: shop.example                          replaced
traceparent: …                                          replaced
```

This is roundhouse's contract as it is today, so a function that runs behind pointsman runs here too, and `curl` can
imitate both. A policy can still use `event.type`, `event.source` and `http.method`.

**What a client may not send** is removed first:

| Removed | Because otherwise |
|---|---|
| every `ce-*` | it could forge an event, or claim to be a caller |
| `Marshalyard-Token`, `Roundhouse-Token` | a function could act as the caller |
| `Forwarded`, every `X-Forwarded-*`, `X-Real-IP` | it could claim another address. The right-most address that is not in `behind` is the client's |
| `traceparent`, `tracestate`, `baggage` | strangers could turn tracing on for all their requests, or mix up traces. gatehouse starts a new one |
| `Connection` and all that it names, `Keep-Alive`, `TE`, `Transfer-Encoding`, `Upgrade` | they are about one connection |
| `Proxy` | some programs take it for a setting, [httpoxy](https://httpoxy.org) |
| the same with `_` in place of `-`, such as `ce_id` | many web frameworks cannot tell the two apart; [nginx](https://nginx.org/en/docs/http/ngx_http_core_module.html#underscores_in_headers) ignores all names with `_` by default |

`Authorization` and `Cookie` reach the function: they belong to the application.

**In the answer,** gatehouse removes only what is about the connection, and `Marshalyard-*` and `ce-*`.

### Requests that are answered later

Step 4 of the [delivery order](#delivery-order). A route can go to pointsman in place of a function:

```yaml
      new-order:
        host: shop.example
        path: /webhooks/orders
        methods: [POST]
        event: { type: order.received }
        access: public
```

The body becomes the event's data, with its `content-type`. The answer is `202` with the event's ID once pointsman has stored
it, and what subscribes to `order.received` runs, with retries. pointsman keeps only attributes, so what else matters is made
one: `ce-subject` is the path below the route, and `keep_headers: { X-GitHub-Event: githubevent }` names others. There is no way
to accept the attributes of a client: whoever may send real events has an account and uses pointsman.

A sender who repeats a request makes two events. If it sends an `Idempotency-Key`, that becomes the event's ID, so
the function can notice.

## Who may call

| `access` | Who | What the function learns |
|---|---|---|
| `public` | anyone | nothing in `ce-caller`. The application can check its own users with `Authorization` |
| `stationmaster` | who has `gatehouse:CallRoute` on `gatehouse:shop:route/orders`, with a token for `gatehouse` in `Marshalyard-Token` | the caller's name in `ce-caller` |

**roundhouse is called by the route,** not by the caller: gatehouse signs a token for `gatehouse:shop:route/orders`, valid
for 60 s. A route may call its own target without a policy, a deny still applies, and a function of another tenant needs that
tenant's policy. This is [how pointsman delivers](stationmaster.md#deliveries), and telegraph's rule names gatehouse
already.

So whoever may call the route needs no permission for the function, and one who has it can go around the route only
if roundhouse can be reached, which it cannot from outside.

**Users of an application** are not stationmaster's. In version 1 the function checks them, with the `Authorization` header
that it gets. That is a burden for WebAssembly: each call starts afresh, so a function that checks a
[JWT](https://www.rfc-editor.org/rfc/rfc7519) fetches the issuer's keys every time, or has them in its settings. AWS's gateway
[does it](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html) before the function is
called, and keeps the keys. `access: { jwt: { issuer, audience } }` has its place for this and is step 6, after version 1.

### Browsers

A page from another address may only use an API that agrees. This is set for a route, and gatehouse answers the
browser's question (`OPTIONS`) itself, before identity and without starting the function:

```yaml
        cors: { origins: ["https://shop.example"], headers: [content-type, authorization], credentials: false, max_age: 1h }
```

- `origins: ["*"]` together with `credentials: true` is refused.
- Without `cors`, `OPTIONS` goes to the function like any method.
- With it, gatehouse replaces what the function says about it, so that there is one answer.

## Limits

| | Default | Over it |
|---|---|---|
| Request line and headers | 64 KiB, 100 headers | `431` |
| Time for the headers to arrive | 10 s | disconnected |
| Body | 1 MiB | `413`, at once if `Content-Length` says so |
| Time for the body, and between two parts of it | 30 s, 10 s | `408` |
| Whole request | 30 s | `504` |
| Answer | 10 MiB | cut off, and counted |
| A client that takes nothing of its answer | 30 s | disconnected |
| Requests at once: a route, a tenant, everything | 32, half of all, 256 | `503` with `Retry-After` |
| Rate of a client, and of a route | 20/s, 200/s | `429` with `Retry-After` |
| Connections | 1,024, or fewer if the limit on open files is low | they wait |

- **A client is an IPv4 address, or the first 64 bits of an IPv6 one,** as one customer usually has all of those. People behind
  one router share it, so the limit is generous.
- **Rates are counted in memory,** for at most 100,000 clients; the longest quiet one is forgotten. They start again after a
  restart. They protect against mistakes and simple attacks, not against a large one, which has to be stopped before it
  reaches the machine.
- **Bodies pass through** and are not collected, so memory does not grow with their size. roundhouse collects them, and takes a
  place for the call only once the body is there, so a slow client blocks no function.
- roundhouse has its own, smaller limits today: 64 KiB for a request and 1 MiB for an answer. `gatehouse check` cannot see
  them; trainset raises both to match.

**Waiting for a function that sleeps** is roundhouse's work, which
[holds the request](functions.md#scale-to-zero) while a container starts. gatehouse only has to wait long enough. Its
`timeout` covers starting and running, and must be longer than the function's `start_timeout` and `timeout` together. Once both
come from signalbox, it can check that.

**Answers bit by bit** (server-sent events, large downloads) and WebSockets need roundhouse to pass on an answer that is not
finished. It holds the whole answer today, for [a good reason](functions.md#life-of-a-call). They come together with a design
for both, probably with containers.

## TLS

Something has to hold certificates, get and renew them, and speak HTTP/2 to browsers. trainset has Caddy for this
from its first `open`, for goodshed and pointsman. Three ways:

| | For | Against |
|---|---|---|
| **A. Caddy stays in front of everything** | nothing to build: own and public certificates, HTTP/2 and 3, large layers for goodshed; done by a project that does only this | one more program from elsewhere; two places with limits |
| B. gatehouse replaces Caddy | one program less, all ours | we build and maintain certificates, HTTP/2, and passing gigabytes to goodshed, a different job from calling functions |
| C. both, on different ports | each does its own | two that need port 443, which [ACME's TLS check](https://www.rfc-editor.org/rfc/rfc8737) insists on; every certificate matter solved twice |

**A** was chosen for version 1. It is the least work, and the least that can go wrong in the one part that faces the
internet. gatehouse speaks plain HTTP on the platform's network, and is useful from its first step.

**One port 443 for all.** pointsman keeps its own name there, and goodshed its port. Caddy sends every other name to
gatehouse.

**Public names of tenants** work without wildcards. Caddy can get a certificate
[when a name is first used](https://caddyserver.com/docs/automatic-https#on-demand-tls), and asks an address first
whether it may. gatehouse answers that at `/hosts?domain=…`, with `200` only for a name in `hosts`, or a tenant's name below
`domain`. Without this question, anyone could make Caddy ask for any number of certificates, and Let's Encrypt allows
[50 a week](https://letsencrypt.org/docs/rate-limits/) for each registered domain. At home, Caddy's own authority signs them in the
same way.

### If gatehouse ends TLS itself

For whoever uses it without trainset, `tls: { cert, key }` with rustls is a small step (5). Getting certificates would
be the next, and was compared for that. Let's Encrypt shortens them [from 90 to 64 days in February 2027 and to 45 in
2028](https://letsencrypt.org/2025/12/02/from-90-to-45), so renewing by hand is no way out.

| Crate, on 2026-12-28 | Licence | Last release | Fits |
|---|---|---|---|
| [instant-acme](https://github.com/djc/instant-acme) 0.8 | Apache-2.0 | 3 December 2026 | tokio, hyper and rustls, as we have. Only the protocol, so storing, renewing and answering the check are ours. Knows when the authority [wants a renewal](https://www.rfc-editor.org/rfc/rfc9773) |
| [rustls-acme](https://github.com/FlorianUekermann/rustls-acme) 0.16 | Apache-2.0 or MIT | 23 December 2026 | does everything, on port 443 alone; but brings a second async runtime and HTTP client |
| [tokio-rustls-acme](https://github.com/n0-computer/tokio-rustls-acme) 0.11 | Apache-2.0 or MIT | 26 November 2026 | the same for tokio; brings another HTTP client, reqwest |
| [acme2](https://github.com/lucacasonato/acme2), [acme-micro](https://github.com/kpcyrd/acme-micro) | MIT | 2022, April 2026 | need OpenSSL |

**instant-acme** would be the choice. One thing concerns the whole platform: telegraph uses `ring` for cryptography, and
instant-acme [removed it](https://github.com/djc/instant-acme/pull/377) on 19 December, after its last release. rustls-acme needs
`aws-lc-rs` already. So telegraph should move to `aws-lc-rs` before that, for its own reasons too. It is a C library, so the image
builds have to be tried, above all pointsman's for musl.

## When things fail

| What | The client gets |
|---|---|
| No such host, or no route | `404`. The same text for both |
| The method does not fit any route for this path | `405` with `Allow` |
| Token missing or wrong; not allowed | `401`, `403`, before anything is said about the function |
| No permissions received from stationmaster yet | `503` for routes with `access: stationmaster`; public ones work |
| roundhouse cannot be reached | tried again for up to 3 s, then `503`. Only while nothing of the request was sent |
| roundhouse does not accept the route, or does not know the function | `502`, and the reason in the log: it is our mistake, not the client's |
| The function crashed, was too slow, or answered too much | `502`, `504`, `502` |
| The function is busy | `429` from roundhouse becomes `503` with `Retry-After`, as the client did nothing wrong |
| The function itself answers with any status | that status, unchanged |
| The client leaves | the call is stopped |

**A request is never sent twice** once any of it may have arrived, not even a `GET`: the function decides what is
safe to repeat, not we.

A `404` can come from a function or from roundhouse. gatehouse can tell which, as roundhouse
[marks its own answers](#what-the-components-need).

## Health, metrics, traces and usage

- `/healthz`, `/readyz`, `/metrics` and `/hosts` are on a second address, `server.manage`, as everything on the first one is the
  clients'. A tenant's application can have a `/metrics` of its own.
- **Metrics** for each route: requests by class of status, duration as a histogram, requests running, refused by limit and by
  access, bytes in and out. Requests without a route are one number, without host or path: anyone can make those up.
- **Traces:** gatehouse starts the trace, with a span for the request, and roundhouse's call below it.
- **Log:** a line for each `5xx` and for refusals, as in the other components. It has the route, the status and the trace,
  never the query, which often holds secrets. A line for every request is a setting, off by default, and belongs to
  [logbook](../roadmap.md#stage-4b-logbook-logs) later.
- **Usage** for each tenant and route: requests, bytes in and out.

## Approaches considered

What gatehouse is built on is in [ADR 14](../adr/0014-own-gateway-behind-caddy.md): our own program on hyper and telegraph, behind an
existing server that ends TLS.

## What the components need

| | |
|---|---|
| **roundhouse** | [built](../changes/roundhouse.md): a header `Roundhouse-Refused: <reason>` on answers that are its own, and the same header removed from what a function says. Without it, a wrong token between gatehouse and roundhouse looks like the application's `401` |
| **stationmaster** | [built](../changes/stationmaster.md): gatehouse as a component that signs for a `route`; the actions `gatehouse:CallRoute`, and with signalbox `PutRoute`, `OpenRoute`, `ReadRoute`, `DeleteRoute`, `PutHost`; `CallRoute` in `developer` |
| **telegraph** | the client's address for each connection in `serve`; for step 4, a route may do `pointsman:SendEvent` as its delivery. The rule for calling functions is there already. For TLS of our own, `serve` has to take more than TCP |
| **trainset** | gatehouse in the set, and Caddy's names from `/hosts` |
| **pointsman** | for step 4, nothing |

Reading a config, tokens, policies, traces, limits on the time of a connection and stopping come from telegraph. The limit on
open files, which pointsman has, moves there.

## Threats

| Threat | Answer |
|---|---|
| A forged event or caller | the headers [removed](#from-a-request-to-an-event), and a test for every way to write them |
| Request smuggling: two programs see different ends of a request | requests are built anew, never copied, with one length. If a client sends both `Transfer-Encoding` and `Content-Length`, hyper follows the first, drops the second and closes the connection afterwards, as [the standard](https://www.rfc-editor.org/rfc/rfc9112#section-6.1) says. It does not tell us, so gatehouse cannot refuse such a request |
| A path that means something else further on | refused, see [routes](#routes) |
| A tenant takes another's name | hosts are the operator's |
| A tenant's page reads another's cookies | tenants below one `domain` are parts of one site to a browser: one can set a cookie for all. Give tenants who do not trust each other separate domains. The [public suffix list](https://publicsuffix.org/learn/) solves this for hosters |
| Too many requests | limits for each client, route and tenant; still, one machine can be overwhelmed |
| Slow clients | time limits, and no place is taken at the function before the body is there |
| A stranger reaches a component through gatehouse | it calls only roundhouse and pointsman, at the addresses in its own file. A route names a function, never a URL |
| Someone reaches gatehouse past Caddy and claims an address | only `behind` is believed, and only Caddy is on the network's outside |
| Errors tell too much | fixed texts; the reason is in the log |

## Testing

- **As a client sees it:** the same requests to a small web server directly and through gatehouse, with equal answers: methods,
  empty bodies, many headers with one name, `HEAD`, `204`, `100-continue`, odd but valid paths.
- **Forging:** every reserved header in each spelling, twice, with `_`, and named by `Connection`. The function must see none.
- **Paths:** a list of known tricks against a route for `/admin/*` beside a public `/*`.
- **Smuggling:** raw bytes on a socket, with the known cases.
- **Access:** each row of the tables, with and without permission, across tenants, and with stationmaster down.
- **Limits:** slow and huge requests; one tenant at its limit while another is served.
- **Failure:** roundhouse restarted under load. No request may run twice.
- **End to end** in trainset: a public name, over TLS, to a function.
- **Measured:** time added to a call, requests per second and memory, next to a direct call to roundhouse.

## Delivery order

1. **A public route.** Config, routes, headers, limits on size and time, health and metrics. *`curl` reaches a function through
   gatehouse at a path of our choice.* First, roundhouse marks its own answers.
2. **Identity.** Signing for routes, `access: stationmaster`, tenants. *A function that only one account may call.*
3. **From the internet.** Rates, `cors`, `/hosts`, and trainset with Caddy in front. *A browser reaches a function over TLS at its own
   name.* This meets the goal of stage 5.
4. **Answer later**, through pointsman. *A webhook from outside becomes an event that is not lost.*
5. **Managed by signalbox:** `Route` and `Host`, and `yard apply`. Before or after 4, once signalbox is there. Also `tls` from files.
6. After version 1: users of an application, answers bit by bit with WebSockets.

## Decided on 2026-12-28

1. **Caddy stays in front in version 1** ([ADR 14](../adr/0014-own-gateway-behind-caddy.md)). gatehouse with certificates of its
   own is a good thing to learn from, but it is most of the work and the riskiest part. It can come later without changing a
   route.
2. **Users of an application wait until after version 1.** Functions check them until then.
3. **Only an admin of the tenant may make a route public,** not a developer.
4. **Paths reach the function whole.** A choice for each route can be added.
5. **A request is not sent again** when roundhouse stops in the middle, not even a `GET`, as the function may have run.
