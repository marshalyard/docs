# gatehouse

Status: **decided on 2027-01-01. Steps 1 to 7a are built, which is version 1.** [What changed](#what-changed-on-2027-01-01) and [what was
decided](#decided-on-2027-01-01) are at the end. Every number is a starting guess.

## Purpose

The gatehouse is where someone from outside enters the yard: they say where they want to go, show who they are if they
have to, and are let through or not. gatehouse is the platform's API gateway. It gives a function a public address.

**Goals**

- To a client it is an ordinary HTTP API. Nothing about the request or the answer needs to know that a function is
  behind it.
- To a function, a request is an event like any other, with the headers described in
  [functions](functions.md#flows).
- Nothing is reachable by accident: a function has no public address until someone writes a route, and the route says
  who may use it.
- **A specification is true.** What an OpenAPI document says about a request is checked, or the document is refused.
- One tenant's traffic does not stop another's.
- It works alone, from its own file, as every component does.
- It grows in small steps, each of them useful without the next.

What existing gateways do better and worse, and what follows for the order, is in the [strategy](gatehouse-strategy.md).

## The big picture

```
client ---TLS---> Caddy ---HTTP---> gatehouse ---> roundhouse ---> function
                  certificates,     routes,    \
                  HTTP/2 and 3      identity,   '-> pointsman      answer later (step 7)
                                    checks,
                                    limits
```

Every request goes through the same stages in the same order. A stage that a route does not use costs nothing. What is
cheap and refuses most comes first.

| | Stage | Refuses with | Step |
|---|---|---|---|
| 1 | Read the head, within limits; find the client's address | `400`, `431` | 1 |
| 2 | Count against the client's rate | `429` | 3 |
| 3 | Find the route by host, path and method | `404`, `405` | 1 |
| 4 | Answer a browser's `OPTIONS` | | 3 |
| 5 | Who is it, and may they? | `401`, `403` | 2 |
| 6 | Count against route and tenant | `429`, `503` | 1, 3 |
| 7 | Check path, query and headers | `400` | 4 |
| 8 | Read and check the body, if the spec describes one | `400`, `413`, `415` | 5 |
| 9 | Answer from the cache | | 10 |
| 10 | Remove what a client may not send, add the event's headers | | 1 |
| 11 | Call the function **in the name of the route**, or hand the event to pointsman | `502`, `503`, `504` | 1, 7 |
| 12 | Pass the answer on, whole or bit by bit | | 1, 8 |

- Identity comes before checks, so a stranger learns nothing about what a protected API expects.
- The stages are fixed, in the code. There are no plugins and no order to configure: a wrong order of plugins is a
  hole that nobody sees.
- gatehouse keeps nothing about a request, except in the cache. If it restarts, clients try again, and no event is lost,
  as none was accepted. Open streams and WebSockets end with it.

## Config

```yaml
server:
  listen: 0.0.0.0:8040
  manage: 0.0.0.0:8041              # health, metrics, /hosts; never published outside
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
    routes:                         # one path, one function
      orders:
        host: shop.example
        path: /orders/*
        methods: [GET, POST]        # default all
        to: orders-api              # a function of this tenant
        access: public              # there is no default
    apis:                           # many, from an OpenAPI document
      catalog:
        host: shop.example
        path: /catalog              # put in front of the document's paths; default none
        spec: /etc/gatehouse/catalog.yaml
```

| Resource | Is | From |
|---|---|---|
| `Host` | a name on the internet and the one tenant that has it | step 1 in the file, step 6 in signalbox |
| `Route` | one path to one function | the same |
| `Api` | an OpenAPI document. Each of its operations becomes a route | step 4, step 6 |
| `Key` | a customer's API key | step 13 |

`gatehouse check` reads everything and prints the resulting table of routes, with their access. `SIGHUP` reads it
again while requests go on.

**One tenant's mistake does not reach the others.** A route or an API that is wrong stays as it was when the config is
read again, and everything else changes. If it was not there before, also after a restart, its path answers `503`, so
that its requests fall to no other route. If two of a tenant's fit the same requests, all of that tenant stays as it
was. Only a mistake outside of routes and APIs refuses the whole file. `gatehouse check` refuses any, so that whoever
changes the file learns of it, and `gatehouse_reloads_total` counts reloads as `whole`, `partly` or `refused`.

What does not change keeps its state: rates, and the answers of authorizers, go on over a reload.

**What tenants still share** is the process: if gatehouse crashes, all of them wait until it is back. Several gatehouses
beside each other change that.

## Routes

- **One host has one tenant.** Only the operator writes `hosts`, so a tenant cannot take over another's name, or
  part of its paths. With `domain: apps.example`, each tenant also gets `<tenant>.apps.example` without being listed.
- **`path` is exact, or ends in `/*`.** `/orders/*` fits `/orders`, `/orders/` and everything below. The longest one
  wins; then one that names the method wins over one that does not. Two routes that fit the same requests equally well
  are refused when the config is loaded, so the order in the file never matters.
- **No patterns, regular expressions or rewriting.** The function gets the whole path as the client sent it. A web
  application in one function has the route `/*` and does the rest itself. Parameters in a path, `/orders/{id}`, exist
  only in an [OpenAPI document](#apis-from-an-openapi-document).
- **`access` has to be written.** A forgotten line must not make something public.
- **`allow_from: [203.0.113.0/24]`** limits a route to addresses. It is no substitute for `access`, which still has to
  be there.
- Without `stationmaster`, only routes that are open to anyone are possible, and gatehouse sends the old
  `Roundhouse-Token`, if one is configured.

**Paths are not guessed at.** Two programs that read a path differently are a classic way around a rule for `/admin`.
So gatehouse compares the path as it is, and answers `400` to one with `.` or `..` as a part, with a `\`, with `//`,
with an encoded `/`, `\` or zero byte, or with an encoded letter, digit or `-._~`, which [mean the same as not
encoded](https://www.rfc-editor.org/rfc/rfc3986#section-2.3). Routes are matched with other encoded characters, such
as `%40`, read as what they stand for, and the function still gets the path as it came. Otherwise `/%61dmin` would pass a rule for `/*` and be
read as `/admin` by the function. Headers from which some frameworks take the path or method, such as
`X-Original-URL`, are not passed on. This also keeps a request inside the function that it was sent to, as the path is
put after `/functions/<name>`.

### Managed by signalbox

Step 6. A route becomes a resource, `kind: Route`, and an item for gatehouse, like [functions and
subscriptions](signalbox.md#resources). So do `kind: Api`, which carries the whole document, and `kind: Host`, for
operators.

```yaml
kind: Api
tenant: shop
name: catalog
host: shop.example
path: /catalog
spec: ./catalog.yaml          # `yard` sends its contents
```

| To | the caller needs |
|---|---|
| make a route | `gatehouse:PutRoute` on it, **and** `roundhouse:CallFunction` on its target and its authorizer, as with a subscription |
| make a route that is open, so not `access: stationmaster` | also `gatehouse:OpenRoute` on it, which the ready-made policy `admin` has and `developer` has not |
| make a route with `event` | `pointsman:SendEvent` for events of this type from this route, in place of `CallFunction` on a target |
| make an API | the same, for every operation in it; `OpenRoute` also for `publish` |
| read or delete one | `gatehouse:ReadRoute`, `DeleteRoute` |
| call one with `access: stationmaster` | `gatehouse:CallRoute` |
| give a host to a tenant | `gatehouse:PutHost`, for operators |

- signalbox makes the functions first and the route after them, and deletes in the other order.
- **gatehouse keeps tenants apart when one of them deploys.** Each item is taken or refused alone, without a restart.
  An API's document is first read by another process with five seconds and 256 MiB, one for each tenant at a time. If that hangs or
  crashes, the document is refused, and gatehouse goes on.
- **A route on a host that its tenant does not have** is refused, and taken as soon as the tenant gets that host. A name
  right below `domain` can only go to the tenant that is called so.
- **Until all is known, gatehouse answers `503`.** A request could otherwise fall to a wider route, or look as if its
  own were gone.
- **An API is one item,** right or wrong as a whole. gatehouse says why it refuses one, `yard apply` shows it, and the
  previous version stays. telegraph sends items of up to 1 MiB, so a document
  may have 512 KiB.
- signalbox reads targets and access from the document to check permissions, with the same reader as gatehouse, which is
  in telegraph. It then sends gatehouse what it read, as JSON, so that the two cannot understand a document differently.
- **YAML aliases (`*name`) are refused,** as a few of them can stand for a huge document. OpenAPI has `$ref`.

## APIs from an OpenAPI document

Steps 4 and 5. A tenant describes its API once, and gatehouse routes, protects and checks by that description
([ADR 18](../adr/0018-openapi-read-by-gatehouse.md)).

```yaml
openapi: 3.1.0
info: { title: Catalog, version: "1" }
paths:
  /items/{id}:
    get:
      operationId: getItem
      x-marshalyard: { function: catalog-read, access: public }
      parameters:
        - { name: id, in: path, required: true, schema: { type: string, pattern: "^[a-z0-9]{8}$" } }
        - { name: lang, in: query, schema: { enum: [en, de] } }
      responses: { "200": { description: one item } }
  /items:
    post:
      operationId: addItem
      x-marshalyard: { function: catalog-write, access: stationmaster }
      requestBody:
        required: true
        content:
          application/json:
            schema: { $ref: "#/components/schemas/Item" }
      responses: { "201": { description: made } }
components:
  schemas:
    Item:
      type: object
      required: [name, price]
      additionalProperties: false
      properties:
        name: { type: string, minLength: 1, maxLength: 200 }
        price: { type: integer, minimum: 0 }
```

**`x-marshalyard`** is written for every operation:

| Field | |
|---|---|
| `function` | a function of this tenant; required |
| `access` | as [for a route](#who-may-call); required |
| `timeout`, `rate`, `concurrency`, `cors`, `cache`, `stream` | optional, as for a route |

At the top of the document, `x-marshalyard` may give `function` and the optional fields for all operations, but **not
`access`**. An operation without it makes the document invalid.

**An operation is a route** with the name `<api>.<operationId>`, such as `gatehouse:shop:route/catalog.getItem`. So
identity, permissions, metrics and logs need nothing new, stationmaster's actions fit as they are, and a policy for
the whole API names `route/catalog.*`. `operationId` is therefore required, unique, and made of letters, digits, `-`,
`_` and `.`.

**Finding the operation.** Parameters are whole parts of a path. Parts are compared from the left, and a fixed one
wins over a parameter, so `/items/new` is never taken for an `id`. The standard leaves [other
cases](https://spec.openapis.org/oas/v3.1.2.html#path-templating) to the tool. A path or method that is not in the
document is `404` or `405`, and no function sees it.

**An API owns what is below its `path`.** A `/*` route above it does not take what the document lacks, so a web
application at `/*` and an API at `/api` live beside each other. Without a `path`, the API owns only the paths that it
lists.

**Step 4, as built:**

- A parameter's schema takes `type` (one value or a list of them), `enum`, `const`, `minLength`, `maxLength`,
  `pattern`, `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf`, `items`, `minItems`,
  `maxItems`, `uniqueItems` and `$ref` to `components.schemas`. Since step 5, a single value may have `allOf`,
  `anyOf`, `oneOf` and `not` too, as [the same checker](#our-own-checker-for-schemas) is used.
- A refusal names the place in the document, such as `paths./items.get.parameters[0]`, not the line.
- `+` in a query is a space, as web frameworks read it, and `x_version` counts as the header `x-version`.

### Used, only described, or refused

Whoever writes a rule in a document believes that it holds. So everything in it falls into one of three groups, and
nothing is skipped in silence:

| | What |
|---|---|
| **Used** | paths, methods, `operationId`, parameters in path, query and header; the request body; `required`; schemas; `$ref` within the document; `x-marshalyard`; `security`, only to compare it with `access` |
| **Only describes.** Accepted, and listed by `check` | `info`, `tags`, `summary`, `description`, `externalDocs`, `example`s, `deprecated`, `responses`, `servers`, `default`, `title`, `readOnly`, `writeOnly`, `format`; parameters called `Accept`, `Content-Type` or `Authorization`, which the standard says to ignore; other tools' `x-…` |
| **Refused** when loaded, with the line and the reason | everything else, such as `callbacks`, `webhooks`, cookie parameters, `deepObject`, `content` in a parameter, a `$ref` to another file or address, unknown fields, OpenAPI 2.0, 3.0 and 3.2 |

- **`format` checks nothing.** In JSON Schema it is [a note by
  default](https://json-schema.org/draft/2020-12/json-schema-validation#section-7.2.1), and tools disagree on what is
  a valid `email`. Use `pattern`.
- **`security`** has to agree with `access`. A document that promises clients a login while `access: public` checks
  nothing is refused; `access: function` says that the function does it.
- **3.1 only.** Its schemas are plain JSON Schema 2020-12; those of 3.0 are a dialect with `nullable`.
  [3.2](https://spec.openapis.org/oas/v3.2.0.html) came in September 2025 and keeps 3.1's schemas, so it is
  a small addition later.

### What is checked

| | How | If it does not fit |
|---|---|---|
| Path, query, header | decoded once; `integer`, `number` and `boolean` are read as such; lists as `a,b` or repeated, by `style` and `explode` | `400` |
| A query parameter that is there twice and is no list | refused, as programs disagree on which one counts | `400` |
| Query parameters and headers that the document does not name | passed on | |
| Type of the body | must be one of `content` | `415` |
| JSON body (`application/json`, `…+json`) | by its schema | `400` |
| JSON with one name twice in an object | refused, for the same reason | `400` |
| Other bodies, such as files | only their type; a schema for them is refused when loaded | |
| A compressed body where there is a schema | refused, as unpacking invites [bombs](https://cwe.mitre.org/data/definitions/409.html) | `415` |
| Answers | not checked | |

- **Not checking answers** is deliberate: they would have to be held whole, and a wrong answer is a bug to find in
  tests, not a reason for the client to get none. AWS validates only requests as well.
- **The function gets the bytes that the client sent.** gatehouse decides yes or no, and never fills in defaults or
  changes a number.
- **The answer says where and what,** one line of text as [everywhere](../architecture/api.md#status-codes):
  `body /price: must be at least 0`. It never repeats the value, which may be a secret or a script.
- **A checked body is held in memory,** unlike others. All of them together may take 64 MiB, and those of one tenant
  16 MiB; beyond that, requests wait, and then get `503`. While it is read, a request counts as running on its route.
- **The schemas of a document have a largest size** once they are loaded, 100,000 schemas and listed values together,
  as all tenants' documents are in the same memory. Each operation has its own copy of what it refers to.

### Our own checker for schemas

| | For | Against |
|---|---|---|
| **A. Our own, for a part of JSON Schema** | knows every keyword it does not know, which is the point; its cost for a request has a limit; small; and we learn it | ours to get right |
| B. The crate [jsonschema](https://github.com/Stranger6667/jsonschema) 0.68 (MIT, 27 December 2026) | complete, fast, maintained | the list of what we refuse is needed anyway, in front of it; a large dependency in the part that strangers reach |

**A**, with B in the tests as a second opinion.

- **Keywords:** `type`, `enum`, `const`, `properties`, `required`, `additionalProperties`, `minProperties`,
  `maxProperties`, `items`, `prefixItems`, `minItems`, `maxItems`, `uniqueItems`, `minLength`, `maxLength`, `pattern`,
  `minimum`, `maximum`, `exclusiveMinimum`, `exclusiveMaximum`, `multipleOf`, `allOf`, `anyOf`, `oneOf`, `not`, and
  `$ref` to `#/…`.
- **Refused:** the rest, such as `if`, `patternProperties`, `contains`, `dependentRequired`, `unevaluatedProperties`,
  `$dynamicRef` and `$id`. Each can be added when someone needs it.
- **Patterns** run on the [regex](https://docs.rs/regex/latest/regex/#untrusted-input) crate, whose time grows only
  with the length of the text, so no pattern can hang gatehouse. It has no look-around, and patterns that need it are
  refused. JSON Schema recommends JavaScript's patterns, where `\d` is `0` to `9`; in regex it is any digit of any
  script. gatehouse translates that.
- **Limits:** 512 KiB for a document, 500 operations, 64 levels of nesting in schemas and bodies, and 1,000,000 steps
  to check one body, as `anyOf` inside `anyOf` can multiply.
- **Tested** with the official [JSON-Schema-Test-Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite)
  (MIT). Each group of its tests must either pass or be refused when loaded. A wrong answer is never allowed, and the
  list of refused groups is in the repository.

### Seen by clients

The document is what customers need as well. `publish: /openapi.json` on an API serves it without `x-marshalyard`.
Drawing pages from it is left to existing tools.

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

**In the answer,** gatehouse removes only what is about the connection, and `Marshalyard-*`, `Gatehouse-*` and `ce-*`.

### Requests that are answered later

Step 7 of the [delivery order](#delivery-order). A route can go to pointsman in place of a function:

```yaml
      new-order:
        host: shop.example
        path: /webhooks/orders
        methods: [POST]
        event: { type: order.received }
        access: public
```

The body becomes the event's data, with its `content-type`. The answer is `202` with the event's ID once pointsman has
stored it, and what subscribes to `order.received` runs, with retries. pointsman keeps only attributes, so what else
matters is made one: `ce-subject` is the path below the route, and `keep_headers: { X-GitHub-Event: githubevent }`
names others. There is no way to accept the attributes of a client: whoever may send real events has an account and
uses pointsman.

A sender who repeats a request makes two events. If it sends an `Idempotency-Key`, that becomes the event's ID, so
the function can notice.

- **A body of the type `application/cloudevents` gets `415`.** pointsman reads type and source from it, so a stranger
  could write them.
- **Only `POST`,** unless `methods` says more, so that whoever looks at the address makes no event.
- **`Authorization` and `Cookie` cannot be kept,** as pointsman writes events to its disk. An authorizer can look at them.
- **`502` if nothing subscribes,** with the reason in the log. `202` would say that the event is safe.
- **Query, method and other headers are lost,** and an operation of an API cannot do this yet.

## Who may call

| `access` | Who | What the function learns | Step |
|---|---|---|---|
| `public` | anyone | nothing | 1 |
| `function` | anyone, as far as gatehouse is concerned. It says that the function checks, for example `Authorization` | nothing | 2 |
| `stationmaster` | who has `gatehouse:CallRoute` on `gatehouse:shop:route/orders`, with a token for `gatehouse` in `Marshalyard-Token` | the caller's name in `ce-caller` | 2 |
| `{ authorizer: … }` | whom a function of the tenant lets in | `ce-user`, `ce-userissuer`, `ce-context`, as the authorizer says | 7a |
| `{ jwt: … }` | a user of the application | `ce-user`, `ce-userissuer` | 9 |
| `{ key: true }` | who has an API key of the tenant | its name in `ce-apikey` | 13 |

`public`, `function` and `authorizer` need `gatehouse:OpenRoute`, as stationmaster has no say in who calls. The
difference is for the reader, and for the `check` of a document.

**roundhouse is called by the route,** not by the caller: gatehouse signs a token for `gatehouse:shop:route/orders`,
valid for 60 s. A route may call its own target without a policy, a deny still applies, and a function of another
tenant needs that tenant's policy. This is [how pointsman delivers](stationmaster.md#deliveries), and telegraph's rule
names gatehouse already.

So whoever may call the route needs no permission for the function, and one who has it can go around the route only
if roundhouse can be reached, which it cannot from outside.

### A function that decides

Not every caller has a token that gatehouse can check: a session cookie, a key that the application made itself, a
signature in a header. With `access: function` each function checks these for itself, and gatehouse refuses nobody. An
**authorizer** is one function that decides for many routes, before they run. AWS calls it a [Lambda
authorizer](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-lambda-authorizer.html).

```yaml
        access:
          authorizer:
            function: check-session   # of the same tenant
            identity: [authorization] # headers that say who calls; a request without them gets 401 at once
            keep: 30s                 # default 0: asked every time
            timeout: 5s               # the default
```

**What it gets** is the request as [an event](#from-a-request-to-an-event), with the same headers, method and path, but
`ce-type: http.authorize` and no body. It may be the target function of no route, or the same one, which tells the two
apart by the type.

| It answers | Then |
|---|---|
| `2xx` | the request goes on |
| `401` or `403` | the client gets that status, with gatehouse's own text |
| anything else, nothing in time, or it crashes | `503`. **Nobody is let in because a check failed** |

With a `2xx` it may name the caller in the header `Gatehouse-User`, and pass on up to 4 KiB in `Gatehouse-Context`.
The target function reads them as `ce-user` and `ce-context`, and `ce-userissuer` is
`gatehouse:shop:authorizer/check-session`. A client cannot write these, as every `ce-*` of its own is removed.

- **Kept answers** are off unless `keep` is set, for at most 5 minutes, and need `identity`. An answer is kept under
  a hash of the route, the method, the path with its query, and the values of the `identity` headers. Whoever sets
  `keep` says that nothing else decides: not a header outside the list, and not the caller's address. A session that
  was ended still works until the time is over. Only `2xx`, `401` and `403` are kept, at most 100,000 of them.
- **Order:** `allow_from` and the client's rate first, then the browser's `OPTIONS`, which no authorizer sees, then
  the authorizer, then the route's rate. Asking the authorizer has a budget of its own, as large as the route's `all`,
  and as many may be asked at once as the route's `concurrency`, so that strangers cannot start it without end or use
  up what the route has for those who may call.
- **No new permission:** the route signs the call, and a route may call a function of its own tenant already.
- **What it costs:** a second call for each request that is not answered from memory. Both are counted in usage.
- **A signature over the body,** as most webhooks have, cannot be checked here. The target function does that.

### Users of an application

They are not stationmaster's. Until step 9 the function checks them, with the `Authorization` header that it gets.
That is a burden for WebAssembly: each call starts afresh, so a function that checks a
[JWT](https://www.rfc-editor.org/rfc/rfc7519) fetches the issuer's keys every time, or has them in its settings. AWS's
gateway [does it](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html) before
the function is called, and keeps the keys. So does gatehouse then:

```yaml
        access: { jwt: { issuer: "https://login.example", audience: shop-api, scopes: [orders.write] } }
```

- Checked strictly, by [RFC 8725](https://www.rfc-editor.org/rfc/rfc8725): `RS256`, `ES256` or `EdDSA`, issuer,
  audience and time. A key comes from the issuer, never from the token.
- Keys are fetched from the issuer's published address in the background, and kept. An unknown key ID makes it look
  again, at most once a minute, so that made-up IDs do not cause a flood. If the issuer is down, the known keys stay
  valid.
- **The issuer's address comes from a tenant,** so gatehouse could be made to call the inside of the network. It uses
  `https` and public addresses only, as [decided for functions](containers.md#decided-on-2026-12-28); the operator can
  allow others.
- It works with any OpenID Connect provider, and later with
  [ticketoffice](../roadmap.md#stage-11-ticketoffice-user-pools).
- gatehouse only checks tokens. Login pages, sessions and cookies belong to the application or ticketoffice.
- **A route can ask for claims** beyond the scopes, such as a group:

  ```yaml
          access: { jwt: { issuer: "https://login.example", audience: shop-api, require: { groups: [admins] } } }
  ```

  Each claim under `require` has to be in the token and hold one of the listed values, as a text or among a list.
  Otherwise the answer is `403`. Rules that need more than that belong in the function, or in an authorizer.

**API keys** name a customer's program, not a person. gatehouse makes a key of 256 random bits, shows it once, and
stores only its SHA-256. A key has its own rate and may have a quota for each month, which is counted in usage and
exact to about 15 s. AWS advises [against keys as the only
protection](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-api-usage-plans.html); the
documentation will too.

### Browsers

A page from another address may only use an API that agrees. This is set for a route, and gatehouse answers the
browser's question (`OPTIONS`) itself, before identity and without starting the function:

```yaml
        cors: { origins: ["https://shop.example"], headers: [content-type, authorization], credentials: false, max_age: 1h }
```

- `origins: ["*"]` together with `credentials: true` is refused.
- Without `cors`, `OPTIONS` goes to the function like any method.
- With it, gatehouse replaces what the function says about it, so that there is one answer.

## Answers bit by bit

Step 8. For server-sent events, text from a language model, and large downloads.

roundhouse holds the whole answer today, for [a good reason](functions.md#life-of-a-call): pointsman must not take a
`200` for a delivery when the function crashes after it. For someone who waits, the reason does not hold. So **the
caller says what it wants**:

- A route with `stream: true` sends `Roundhouse-Answer: stream`. roundhouse then passes on status and headers as soon
  as the function has set them, and the body as it comes. Without the header, all stays as it is. pointsman never
  sends it.
- `wasi:http` 0.2, which functions use, can write a body in parts already. Functions need no new interface.
- **A failure after the start** can no longer be a status. roundhouse breaks the connection off without the end that
  HTTP requires, gatehouse does the same to the client, and both log it. A client that checks notices that the answer
  is incomplete.
- A stream keeps its place in `concurrency`, and the function's memory, until it ends. The function's own `timeout`
  covers all of it, so it has to be raised for that function.
- A slow client slows the function down and does not fill gatehouse's memory: at most 64 KiB wait in between.
- Caddy passes `text/event-stream` and answers without a length on [at
  once](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy#streaming).

| Limit | |
|---|---|
| Whole stream | 15 min |
| Nothing sent | 60 s. Send a comment line now and then |
| Size | 100 MiB |
| Streams at once, for each tenant | 32 |

**Requests bit by bit** are not planned. roundhouse reads a request whole before it takes a place for it, which is
what keeps slow clients away from functions.

## WebSockets

Step 11. A WebAssembly function gets a fresh instance for each call and remembers nothing. It cannot hold a
connection. **So gatehouse holds it, and each message is a call** ([ADR
19](../adr/0019-gatehouse-holds-websockets.md)). AWS does [the
same](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-websocket-api-overview.html) for Lambda,
and [Pushpin](https://github.com/fastly/pushpin) for ordinary web servers.

```
client ==WebSocket== gatehouse --- websocket.connect ----> function    2xx lets it in
                               --- websocket.message ----> function    the answer's body goes back
                               --- websocket.disconnect -> function    best effort
```

```yaml
      chat: { host: shop.example, path: /chat, to: chat, access: { jwt: … },
              websocket: { origins: ["https://shop.example"] } }
```

| A call | Method, `ce-type` | Body | The answer |
|---|---|---|---|
| Connect | `GET`, `websocket.connect` | none; the client's path, query and headers | `2xx` accepts. Other statuses go to the client |
| Message | `POST`, `websocket.message` | the message | body: sent to this client. `204`: nothing. `410`: close |
| Disconnect | `POST`, `websocket.disconnect` | none | ignored |

- Each has `ce-connection`, a random ID, and `ce-caller` or `ce-user` from the connect.
- **Who may** is decided at the connect. A connection ends when its token does, or after 2 h.
- **Messages of one connection are handled one after the other,** so their order holds. Up to 16 wait; beyond that
  gatehouse stops reading, and the client has to wait too.
- **A failed call is not repeated.** The client gets a close with `1011`, and has to connect again.
- **Origins are required.** Browsers let [any page](https://www.rfc-editor.org/rfc/rfc6455#section-10.2) open a
  WebSocket to any address and send cookies along; CORS does not cover this. Programs send no `Origin` and are let in,
  as they carry nobody's cookies.
- **What a function remembers** about a connection needs a place that lasts:
  [lockers](../plan.md#lockers-key-value-tables), or an API outside. Before that, only conversations where each
  message stands alone are possible. That is said plainly in the documentation.
- A restart of gatehouse closes all connections with `1012`, and so does [a reload of
  Caddy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy#streaming), unless told to wait. Clients must
  reconnect.

Frames are read by [tokio-tungstenite](https://github.com/snapview/tokio-tungstenite) (MIT). Ours would be more to
learn, but it is a parser that strangers reach. Containers could speak WebSocket themselves later; this design neither
needs nor prevents it.

### Events to the browser

Step 12, and the one that [others lack](gatehouse-strategy.md#what-gatehouse-should-be-good-at) in a form this small.
A page wants to know that an order has shipped. The event is in pointsman already.

- **A route `channel: orders`** is a stream of server-sent events, or a WebSocket, that no function runs for. It costs
  a connection and no place in roundhouse.
- **A subscription sends to it:** `to: { channel: orders }`. pointsman delivers to gatehouse as to a function, signed,
  and gatehouse passes the event to all who listen.
- **For whom:** `key: subject` on the channel gives a listener only the events whose `ce-subject` is its own
  `ce-user`. The filter comes from the token, never from the client.
- **To one connection:** `POST /connections/<id>` on gatehouse's inner address, for functions. This needs [functions
  with an identity](../plan.md#m9-it-remembers), and the new action `gatehouse:SendToConnection`.
- **Not stored.** Who is not connected misses it. `2xx` to pointsman means "passed to those who listen", not "seen".
  An application reads its state first and listens afterwards. A backlog may come when someone needs it.

## Caching

Step 10. In memory, only where a route says so, by the rules of [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111):

```yaml
        cache: { max: 5m, vary: [accept-language] }
```

- **What:** `GET` and `HEAD`, on routes that are open to anyone. The function says for how long, with `Cache-Control`;
  without it nothing is kept. `max` is the most that the route allows.
- **Never:** an answer to a request with `Authorization` or `Cookie`, one with `Set-Cookie`, `private` or `no-store`,
  a stream, or one over 1 MiB.
- **The key** is tenant, route, host, path, the whole query, and the headers in `vary`. **On a cached route the
  function gets no other header of the client.** So nothing can change the answer without changing the key, which
  closes [cache poisoning](https://portswigger.net/web-security/web-cache-poisoning).
- **One call for many:** if an answer is missing, one request fetches it and the others wait. That protects a function
  more than the cache itself.
- **A deployment empties it.** The item from signalbox changes when the function's code does, so old answers go at
  once. From a file, a reload empties it.
- 64 MiB in all, a quarter for each tenant; what was not used for longest goes first.
  [`Cache-Status`](https://www.rfc-editor.org/rfc/rfc9211) says what happened.

Compression stays with Caddy, which [has it](https://caddyserver.com/docs/caddyfile/directives/encode).

## Static websites

Step 14. **An interpretation:** the owner's list says "website", which probably meant WebSockets. Serving files is
useful too, as a page and its API then share one address and need no `cors`.

```yaml
      page: { host: shop.example, path: /*, to: { site: "shop-web@sha256:77ab…" }, access: public, fallback: /index.html }
```

- **The files come from goodshed,** as an artifact that `yard` pushes from a folder, like code. So a version is a
  digest, a deployment changes all files at once, and going back is one line. depot would fit as well, but is not
  designed.
- gatehouse unpacks it into its own folder and refuses links, paths that lead out, more than 10,000 files and more
  than 256 MiB.
- `ETag`, `304`, ranges, and types by the name's ending. No lists of folders, no templates.
- On one machine without the platform, **Caddy alone does this better.** The gain is one `yard apply` for page, API
  and functions.

## Limits

| | Default | Over it |
|---|---|---|
| Request line and headers | 64 KiB, 100 headers | `431` |
| Time for the headers to arrive | 10 s | disconnected |
| Body | 1 MiB | `413`, at once if `Content-Length` says so |
| Time for the body, and between two parts of it | 30 s, 10 s | `408` |
| Bodies held to be checked, together and for one tenant | 64 MiB, 16 MiB | they wait, then `503` |
| Whole request | 30 s | `504` |
| An authorizer's time, and what it passes on | 5 s, 4 KiB | `503` |
| Kept answers of authorizers | off; at most 5 min, 100,000 | the longest unused one is forgotten |
| Answer | 10 MiB | cut off, and counted |
| A client that takes nothing of its answer | 30 s | disconnected |
| Requests at once: a route, a tenant, everything | 32, half of all, 256 | `503` with `Retry-After` |
| Rate of a client, and of a route | 20/s, 200/s | `429` with `Retry-After` |
| Connections | 1,024, or fewer if the limit on open files is low | they wait |
| WebSockets and channels: a client, a tenant, everything | 10, 250, 500 | `429`, `503` |
| A WebSocket: message, rate, quiet, whole | 64 KiB, 10/s, 10 min, 2 h | closed |
| Waiting to be sent to one connection | 256 KiB | closed, so that a slow listener holds up nobody |

- **A client is an IPv4 address, or the first 64 bits of an IPv6 one,** as one customer usually has all of those.
  People behind one router share it, so the limit is generous.
- **Rates are counted in memory,** for at most 100,000 clients; the longest quiet one is forgotten. They start again
  after a restart. They protect against mistakes and simple attacks, not against a large one, which has to be stopped
  before it reaches the machine.
- **Bodies pass through** and are not collected, except those that a document describes. roundhouse collects them, and
  takes a place for the call only once the body is there, so a slow client blocks no function.
- roundhouse has its own, smaller limits today: 64 KiB for a request and 1 MiB for an answer. `gatehouse check` cannot
  see them; trainset raises both to match.

**Waiting for a function that sleeps** is roundhouse's work, which [holds the request](functions.md#scale-to-zero)
while a container starts. gatehouse only has to wait long enough. Its `timeout` covers starting and running, and must
be longer than the function's `start_timeout` and `timeout` together. Once both come from signalbox, it can check
that.

## TLS

Something has to hold certificates, get and renew them, and speak HTTP/2 to browsers. trainset brings Caddy for this
with its command [`open`](trainset.md#opening-it-to-other-machines), for goodshed, pointsman and gatehouse. Three ways
were weighed:

| | For | Against |
|---|---|---|
| **A. Caddy stays in front of everything** | nothing to build: own and public certificates, HTTP/2 and 3, large layers for goodshed; done by a project that does only this | one more program from elsewhere; two places with limits |
| B. gatehouse replaces Caddy | one program less, all ours | we build and maintain certificates, HTTP/2, and passing gigabytes to goodshed, a different job from calling functions |
| C. both, on different ports | each does its own | two that need port 443, which [ACME's TLS check](https://www.rfc-editor.org/rfc/rfc8737) insists on; every certificate matter solved twice |

**A** was chosen for version 1. It is the least work, and the least that can go wrong in the one part that faces the
internet. gatehouse speaks plain HTTP on the platform's network, and is useful from its first step.

**One port 443 for all.** pointsman keeps its own name there, and goodshed its port. Caddy sends every other name to
gatehouse.

**Public names of tenants** work without wildcards. Caddy can get a certificate [when a name is first
used](https://caddyserver.com/docs/automatic-https#on-demand-tls), and asks an address first whether it may. gatehouse
answers that at `/hosts?domain=…`, with `200` only for a name in `hosts`, or a tenant's name below `domain`. Without
this question, anyone could make Caddy ask for any number of certificates, and Let's Encrypt allows [50 a
week](https://letsencrypt.org/docs/rate-limits/) for each registered domain. At home, Caddy's own authority signs them
in the same way.

### If gatehouse ends TLS itself

**Decided: only as the last step (15), and only for whoever uses gatehouse without trainset.** In
three parts, each of which can be the end:

| | Gives | Costs |
|---|---|---|
| a. `tls: { cert, key }` | gatehouse alone on the internet, with certificates from elsewhere | small: telegraph's `serve` takes more than TCP |
| b. HTTP/2 | what browsers expect; many streams on one connection | [h2](https://github.com/hyperium/h2) (MIT) through hyper; its own attacks, such as [rapid reset](https://nvd.nist.gov/vuln/detail/CVE-2023-44487), and limits for each stream |
| c. certificates by itself (ACME) | no Caddy for tenants' names | storing, renewing, several names, and a mistake is an outage for everybody |

In trainset, Caddy stays even then: goodshed and pointsman need it too, it has HTTP/3, compression and years of
experience, and replacing it gives users nothing. It is worth doing for learning, once nothing else depends on it. [ADR
14](../adr/0014-own-gateway-behind-caddy.md) stands.

For c, these were compared. Let's Encrypt shortens them [from 90 to 64 days in February 2027 and to 45 in
2028](https://letsencrypt.org/2025/12/02/from-90-to-45), so renewing by hand is no way out.

| Crate, on 2026-12-28 | Licence | Last release | Fits |
|---|---|---|---|
| [instant-acme](https://github.com/djc/instant-acme) 0.8 | Apache-2.0 | 3 December 2026 | tokio, hyper and rustls, as we have. Only the protocol, so storing, renewing and answering the check are ours. Knows when the authority [wants a renewal](https://www.rfc-editor.org/rfc/rfc9773) |
| [rustls-acme](https://github.com/FlorianUekermann/rustls-acme) 0.16 | Apache-2.0 or MIT | 23 December 2026 | does everything, on port 443 alone; but brings a second async runtime and HTTP client |
| [tokio-rustls-acme](https://github.com/n0-computer/tokio-rustls-acme) 0.11 | Apache-2.0 or MIT | 26 November 2026 | the same for tokio; brings another HTTP client, reqwest |
| [acme2](https://github.com/lucacasonato/acme2), [acme-micro](https://github.com/kpcyrd/acme-micro) | MIT | 2022, April 2026 | need OpenSSL |

**instant-acme** would be the choice. One thing concerns the whole platform: telegraph uses `ring` for cryptography,
and instant-acme [removed it](https://github.com/djc/instant-acme/pull/377) on 19 December, after its last release.
rustls-acme needs `aws-lc-rs` already. So telegraph should move to `aws-lc-rs` before that, for its own reasons too.
It is a C library, so the image builds have to be tried, above all pointsman's for musl.

## When things fail

| What | The client gets |
|---|---|
| No such host, or no route | `404`. The same text for both |
| The method does not fit any route for this path | `405` with `Allow` |
| Token missing or wrong; not allowed | `401`, `403`, before anything is said about the function |
| No permissions received from stationmaster yet | `503` for routes with `access: stationmaster`; open ones work |
| No keys from a JWT's issuer yet | `503` |
| An authorizer refuses | its `401` or `403` |
| An authorizer is slow, crashes or answers something else | `503`, and the reason in the log |
| The request does not fit the document | `400` or `415`, with the place and the rule |
| roundhouse cannot be reached | tried again for up to 3 s, then `503`. Only while nothing of the request was sent |
| roundhouse does not accept the route, or does not know the function | `502`, and the reason in the log: it is our mistake, not the client's |
| The function crashed, was too slow, or answered too much | `502`, `504`, `502` |
| The same, after an answer has begun | the connection breaks off |
| The function is busy | `429` from roundhouse becomes `503` with `Retry-After`, as the client did nothing wrong |
| The function itself answers with any status | that status, unchanged |
| The client leaves | the call is stopped |
| signalbox or goodshed is down | nothing changes for clients |

**A request is never sent twice** once any of it may have arrived, not even a `GET`: the function decides what is
safe to repeat, not we.

**Whose answer is it?** A `404` can come from a function, roundhouse or gatehouse. roundhouse [marks its own
answers](#what-the-components-need), and gatehouse does the same: every answer has `Gatehouse-Trace`, and one that is
gatehouse's own has `Gatehouse-Refused` with a fixed word, such as `no-route`, `not-allowed`, `invalid` or `rate`. The
[rest](#health-metrics-traces-and-usage) is in the log. AWS, for comparison, says [`Missing Authentication
Token`](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html) when a
route does not exist.

## Health, metrics, traces and usage

- `/healthz`, `/readyz`, `/metrics` and `/hosts` are on a second address, `server.manage`, as everything on the first
  one is the clients'. A tenant's application can have a `/metrics` of its own.
- **Metrics** for each route: requests by class of status, duration as a histogram, requests running, refused by
  limit, by access and by check, bytes in and out, open connections, answers from the cache. Requests without a route
  are one number, without host or path: anyone can make those up.
- **Traces:** gatehouse starts the trace, with a span for the request, and roundhouse's call below it.
- **From an answer to its reason.** `Gatehouse-Trace` is the trace's ID, and it is there without a trace collector
  too. Each refusal and each `5xx` is a line about `gatehouse:shop:route/orders` in [logbook](logbook.md), with that
  ID, and so is what the function printed. At most 60 a minute are written about a route, so that a stranger cannot
  use up a tenant's allowance. `yard logs --trace 4bf9…`, which exists, shows both to whoever may read
  them. For a `403`, the line names what stationmaster's `explain` can be asked.
- The lines have the route, the status and the trace, never the query or a value from a body, which often hold
  secrets. A line for every request is a setting for each route, off by default.
- **Usage** for each tenant and route: requests, bytes in and out, and seconds of open connections.

## Approaches considered

What gatehouse is built on is in [ADR 14](../adr/0014-own-gateway-behind-caddy.md): our own program on hyper and
telegraph, behind an existing server that ends TLS. The market was compared again for this version, in the
[strategy](gatehouse-strategy.md). Two free gateways check requests against OpenAPI,
[APISIX](https://apisix.apache.org/docs/apisix/plugins/oas-validator/) and
[Tyk](https://tyk.io/docs/api-management/traffic-transformation/request-validation). They remain the way back if ours
turns out too much.

## What the components need

Checked against their code on 2027-01-01.

| | For step | |
|---|---|---|
| **roundhouse** | 1 | [built](../changes/roundhouse.md): a header `Roundhouse-Refused: <reason>` on answers that are its own, and the same header removed from what a function says. Without it, a wrong token between gatehouse and roundhouse looks like the application's `401` |
| | 8 | the answer bit by bit. Its inner `Function::call` returns a whole answer and waits for the function's end; both change. Usage and the trace end with the stream |
| **stationmaster** | 2 | [built](../changes/stationmaster.md): gatehouse as a component that signs for a `route`; the actions `CallRoute`, `PutRoute`, `OpenRoute`, `ReadRoute`, `DeleteRoute`, `PutHost`, `ReadHost`, `DeleteHost`; `CallRoute` in `developer` |
| | 12, 13 | new actions `gatehouse:SendToConnection`, and `PutKey`, `ReadKey`, `DeleteKey` |
| **telegraph** | 1 | [built](../changes/telegraph.md): the client's address for each connection in `serve`. A client that passes a body on is gatehouse's own |
| | 2 | nothing: the rule that lets a route call its function is there |
| | 7 | a route may do `pointsman:SendEvent` as its delivery |
| | 9 | checking `RS256` and `ES256`; it knows only Ed25519 |
| | 11 | connections that change their protocol. They leave hyper, and with it the count of connections and the orderly stop, so gatehouse counts and closes them itself |
| | 12 | a destination of pointsman may do `gatehouse:SendToConnection` as its delivery |
| | 14 | a route may do `goodshed:PullImage`; fetching from a registry moves here from roundhouse |
| **signalbox** | 6 | `Route`, `Host` and `Api`; it has `Function` and `Subscription` today |
| | 12 | a channel as the target of a subscription |
| **trainset** | 3 | [built](../changes/trainset.md): `open` with Caddy, gatehouse in the set, and Caddy's names from `/hosts` |
| **pointsman** | 7 | the version of telegraph with the rule above |

Reading a config, tokens, policies, traces, limits on the time of a connection and stopping come from telegraph. The
limit on open files, which pointsman has, moves there.

## New dependencies

Each needs the owner's approval, when its step begins. Looked up on 2027-01-01.

| Crate | Licence | Step | For | Instead |
|---|---|---|---|---|
| [regex](https://github.com/rust-lang/regex) 1.13 | MIT or Apache-2.0 | 4 | `pattern`. Compiled in already, as Cedar uses it. Added in step 4; YAML is read by telegraph | none |
| [jsonschema](https://github.com/Stranger6667/jsonschema) 0.68, **only in tests** | MIT | 5 | a second opinion on random schemas and bodies | the official tests alone |
| [tokio-tungstenite](https://github.com/snapview/tokio-tungstenite) 0.30 | MIT | 11 | WebSocket frames | our own, about 500 lines that face strangers |
| tokio-rustls 0.26, h2 0.4, instant-acme 0.8 | see [TLS](#tls) | 15 | TLS of our own | Caddy |

## Threats

| Threat | Answer |
|---|---|
| A forged event or caller | the headers [removed](#from-a-request-to-an-event), and a test for every way to write them |
| Request smuggling: two programs see different ends of a request | requests are built anew, never copied, with one length. If a client sends both `Transfer-Encoding` and `Content-Length`, hyper follows the first, drops the second and closes the connection afterwards, as [the standard](https://www.rfc-editor.org/rfc/rfc9112#section-6.1) says. It does not tell us, so gatehouse cannot refuse such a request |
| A path that means something else further on | refused, see [routes](#routes) |
| A body or query that gatehouse and the function read differently | names that are there twice are refused; compressed bodies too. A function still has to check what matters to it: a schema replaces no authorization |
| A document made to exhaust gatehouse: YAML that unfolds, references in a circle, slow patterns | limits on size, nesting and steps, no pattern that can hang, no fetching of references. A tenant's document is input from a stranger |
| A document that promises more than is checked | [refused](#used-only-described-or-refused) |
| An API opened by a merge or a default | `access` on every operation, and `OpenRoute` for open ones |
| A tenant takes another's name | hosts are the operator's |
| A tenant's page reads another's cookies | tenants below one `domain` are parts of one site to a browser: one can set a cookie for all. Give tenants who do not trust each other separate domains. The [public suffix list](https://publicsuffix.org/learn/) solves this for hosters |
| One person's answer from the cache for another | only open routes, nothing with `Authorization`, `Cookie` or `Set-Cookie`; tenant and route in the key |
| A poisoned cache | the function sees only headers that are in the key |
| A page of another site opens a WebSocket | `origins` is required |
| gatehouse is made to call an inner address, through an issuer | public addresses and `https` only |
| A kept answer of an authorizer lets the wrong request in | kept only when asked; route, method, path, query and the named headers are in the key |
| A failing authorizer lets everyone in | only `2xx` lets a request in |
| Too many requests or connections | limits for each client, route and tenant; still, one machine can be overwhelmed |
| Slow clients | time limits, and no place is taken at the function before the body is there |
| A stranger reaches a component through gatehouse | it calls only roundhouse, pointsman and goodshed, at the addresses in its own file. A route names a function, never a URL |
| Someone reaches gatehouse past Caddy and claims an address | only `behind` is believed, and only Caddy is on the network's outside |
| Errors tell too much | fixed texts, and for a check the place and the rule, never the value; the reason is in the log |

## Testing

- **As a client sees it:** the same requests to a small web server directly and through gatehouse, with equal answers:
  methods, empty bodies, many headers with one name, `HEAD`, `204`, `100-continue`, odd but valid paths.
- **Forging:** every reserved header in each spelling, twice, with `_`, and named by `Connection`. The function must
  see none.
- **Paths:** a list of known tricks against a route for `/admin/*` beside a public `/*`.
- **Smuggling:** raw bytes on a socket, with the known cases.
- **Access:** each row of the tables, with and without permission, across tenants, and with stationmaster down.
- **Authorizers:** every kind of answer, a timeout and a crash; no `identity` header; with `keep`, the same request with
  another token, method, path or query must ask again; a required claim that is missing, or of another type.
- **Documents:** the official schema tests; random schemas and bodies compared with a second checker; one document for
  each thing that is refused; published documents of real APIs, to learn what people need that we refuse.
- **Fuzzing** of the reader of documents, the checker and the path, in CI for a short time and longer before a release.
- **Limits:** slow and huge requests; one tenant at its limit while another is served; bodies that cost the most to
  check.
- **Streams:** a function that crashes in the middle, a client that stops reading, one that leaves, and stopping
  gatehouse. No place may stay taken.
- **WebSockets:** the [Autobahn](https://github.com/crossbario/autobahn-testsuite) test suite; order of messages; a
  flood; a token that ends.
- **Cache:** the same request with one header changed, for every header, must never mix answers of two users.
- **Failure:** roundhouse restarted under load. No request may run twice.
- **End to end** in trainset: a public name, over TLS, to a function.
- **Measured** at every step: time added to a call, requests per second and memory, next to a direct call to roundhouse.

## Delivery order

Each step can be used without the next. Work may stop after any of them.

| | Step | What it gives |
|---|---|---|
| 1 | **A public route.** Config, routes, headers, limits on size and time, trace ID, health and metrics | *`curl` reaches a function through gatehouse at a path of our choice* |
| 2 | **Identity.** Signing for routes, `access: stationmaster` and `function`, tenants, the reason of a refusal in the log | *A function that only one account may call* |
| 3 | **From the internet.** Rates, `allow_from`, `cors`, `/hosts`, and trainset with Caddy in front. Needs trainset's `open` | *A browser reaches a function over TLS at its own name.* This meets the goal of stage 5 |
| 4 | **An API from a document.** Reading OpenAPI 3.1, a route for each operation, path, query and headers checked. A body with a schema is still refused | *One file describes and protects an API* |
| 5 | **Bodies.** The checker for JSON Schema, with the official tests; `publish` | *A function sees only bodies that fit* |
| 6 | **Managed by signalbox.** `Route`, `Host` and `Api` | *One `yard apply` makes functions and their API; a mistake is shown and changes nothing* |
| 7 | **Answer later,** through pointsman | *A webhook from outside becomes an event that is not lost* |
| | **version 1 ends here** | |
| 7a | **Authorizers.** A function decides who may call. Needs no new dependency | *One function guards many routes* |
| 8 | **Answers bit by bit** | *A page shows text as a function writes it* |
| 9 | **Users of an application,** by JWT | *A function no longer checks tokens* |
| 10 | **Cache** | *A popular page costs one call a minute* |
| 11 | **WebSockets** | *A chat with a function* |
| 12 | **Events to the browser** | *A page shows an order as shipped when the event arrives* |
| 13 | **API keys** | *A customer has a key, a rate and a quota* |
| 14 | **Static websites** | *Page and API from one `apply`* |
| 15 | **TLS of its own,** if wanted | *gatehouse alone on the internet* |

- **What needs what:** 7a needs only 3, and can come sooner if wanted. 5 needs 4; 6 needs 4 for `Api`; 12 needs 7 and 8, and 11 for WebSockets. The others from 8 on
  can change places. If streaming is wanted sooner, 8 needs only 1.
- **Before step 3 is used from the internet** comes the [security review](../plan.md#work-across-all-stages), and
  again after 5, 9 and 11.
- 1, 2, 4 and 7 are one or two pull requests each; 3, 6 and 8 touch several repositories.

## Not planned

| | Why |
|---|---|
| Calling anything but functions, pointsman and goodshed | a general proxy is what others do well |
| Plugins and scripts in the gateway | a function is the place for code |
| Changing bodies; joining several calls into one | the same |
| Checking answers | see [above](#what-is-checked) |
| Sending a request again, circuit breakers, load balancing | only the function knows what is safe to repeat; there is one roundhouse |
| gRPC, GraphQL, MQTT, HTTP/3 | large; HTTP/3 comes from Caddy |
| A web application firewall | a rule set to maintain for ever. Put one in front |
| Certificates of clients (mTLS) | until someone needs it; Caddy can do it |
| Login pages and sessions | [ticketoffice](../roadmap.md#stage-11-ticketoffice-user-pools) |
| A portal for developers, selling APIs | `publish` and existing tools |
| Several gatehouses that share limits | with [several machines](../plan.md#several-machines) |

## What changed on 2027-01-01

| Before | Now | Why |
|---|---|---|
| Routes have no parameters | they have in OpenAPI documents; plain routes stay as they were | the owner wants APIs from a document |
| Bodies pass through and are never collected | those with a schema are held, within 64 MiB | they cannot be checked otherwise |
| `access` is `public` or `stationmaster` | also `function`, and later an authorizer, a JWT or a key | a document must not promise what nobody checks |
| signalbox "before or after" answer later | before | one `apply` is the point of the document |
| `tls` from files comes with signalbox | last, with the rest of TLS | nobody has asked for gatehouse alone yet |
| WebSockets, streaming and caching: no plan, or one line | designed, after version 1 | the owner wants a full gateway, step by step |
| roundhouse always holds the whole answer | unless the caller asks for a stream | see [above](#answers-bit-by-bit) |

## Decided on 2027-01-01

| | Question | Decision |
|---|---|---|
| 1 | OpenAPI 3.1 only? | **Yes.** 3.2 when someone has such a document; 3.0 never, as converters exist |
| 2 | Check path, query, headers and body of requests, and never answers? | **Yes** |
| 3 | `x-marshalyard` on each operation, `access` always written, no default for the whole document? | **Yes** |
| 4 | Refuse a document that uses anything unsupported? | **Yes**, with three groups, so that `check` also lists what only describes |
| 5 | A new value `access: function`, needing `OpenRoute` like `public`? | **Yes** |
| 6 | Our own checker for a part of JSON Schema, with the official tests? | **Yes**, and the crate `jsonschema` in tests only. If step 5 takes much longer than expected, the crate behind our list of refused keywords is the way back |
| 7 | Does version 1 end after step 7? | **Yes.** Streaming, WebSockets and the cache follow, and the platform gets used in between |
| 8 | Does gatehouse end TLS itself? | **Not before step 15**, and Caddy stays in trainset. a is cheap; c only for learning |
| 9 | WebSockets as one call for each message? | **Yes** |
| 10 | Did "website" mean WebSockets? | WebSockets are step 11. Static sites are step 14, and can be dropped |
| 11 | `Gatehouse-Trace` and `Gatehouse-Refused` on answers, visible to strangers? | **Yes.** They say hardly more than the status does |
| 12 | The [strategy](gatehouse-strategy.md): strict documents, one trace from answer to log line, events to the browser? | **Yes** |

## Decided on 2026-12-28

All of these stand.

1. **Caddy stays in front in version 1** ([ADR 14](../adr/0014-own-gateway-behind-caddy.md)). gatehouse with
   certificates of its own is a good thing to learn from, but it is most of the work and the riskiest part. It can
   come later without changing a route.
2. **Users of an application wait until after version 1.** Functions check them until then.
3. **Only an admin of the tenant may make a route public,** not a developer.
4. **Paths reach the function whole.** A choice for each route can be added.
5. **A request is not sent again** when roundhouse stops in the middle, not even a `GET`, as the function may have run.
