# gatehouse changes

What changed in gatehouse and why, newest first.

## 2027-01-02: defaults that change during a check

An API whose document was being checked while the file was read again kept the `defaults` from before, such as an old
rate. It now gets those that count when it goes in. [Pull request](https://github.com/marshalyard/gatehouse/pull/14)

## 2027-01-02: requests that are answered later

A route can hand a request [to pointsman](../design/gatehouse.md#requests-that-are-answered-later) with `event` in place
of `to`. The sender of a webhook gets its answer as soon as the event is stored, and a function that fails is tried
again. The event is built from what the route names, and a body that is a CloudEvent itself is refused: pointsman would
take type and source from it, so a stranger could write them. [Pull request](https://github.com/marshalyard/gatehouse/pull/13)

## 2027-01-02: documents are read as signalbox reads them

gatehouse now uses [telegraph's reader](telegraph.md) for OpenAPI documents. A document with YAML aliases (`*name`) is
refused; `$ref` does the same.
[Pull request](https://github.com/marshalyard/gatehouse/pull/12)

## 2027-01-01: reading a document has a memory limit

The process that first reads the document of an API from signalbox gets at most 256 MiB. The largest documents that are
accepted need less than 64 MiB. Needs the crate `rustix`, as goodshed and trainset do.
[Pull request](https://github.com/marshalyard/gatehouse/pull/11)

## 2027-01-01: routes, hosts and APIs from signalbox

The first part of [step 6](../design/gatehouse.md#managed-by-signalbox): with a `signalbox` section, gatehouse takes
them one by one while it runs, and says which it refuses and why. A process of its own reads each API's document first,
so that a document which hangs or crashes that reader does not reach the other tenants. signalbox gets the matching
resources next.
[Pull request](https://github.com/marshalyard/gatehouse/pull/10)

## 2027-01-01: a mistake stays with its route or API

A reload was taken whole or not at all, so a bad document of one tenant held back the changes of all, and after a
restart nothing was served. Now [only that route or API](../design/gatehouse.md#config) stays as it was. A reload
also keeps the answers of authorizers, unless the authorizer's own settings changed.
[Pull request](https://github.com/marshalyard/gatehouse/pull/9)

## 2027-01-01: JSON bodies are checked

Step 5 of the [design](../design/gatehouse.md#what-is-checked): a JSON body is checked against its schema before the
function gets it, by [a checker of our own](../design/gatehouse.md#our-own-checker-for-schemas). The official tests of
JSON Schema run against it, and so does a comparison with the crate `jsonschema`. `publish` gives an API's document to
anyone, without what only gatehouse is to know. Each tenant has its own share of the memory for bodies being checked,
so that the slow uploads of one do not stop the others.
[Pull request](https://github.com/marshalyard/gatehouse/pull/8)

## 2027-01-01: words in a document are words

An OpenAPI document with a parameter named `n`, or a value `yes` or `on`, was refused: these were read as true and
false, as YAML 1.1 did. OpenAPI means YAML 1.2, where only `true` and `false` are. Found by trainset's end-to-end test.
[Pull request](https://github.com/marshalyard/gatehouse/pull/7)

## 2027-01-01: an API from an OpenAPI document

Step 4 of the [design](../design/gatehouse.md#apis-from-an-openapi-document): each operation of an OpenAPI 3.1 document
becomes a route, and its parameters are checked. Bodies with a schema come with step 5. Routes are now matched on the
path as a function reads it, so `%40` fits a route written with `@`.
[Pull request](https://github.com/marshalyard/gatehouse/pull/6)

## 2027-01-01: a function can decide who may call

Step 7a of the [design](../design/gatehouse.md#a-function-that-decides), built ahead of steps 4 to 7: with
`access: { authorizer: … }` one function guards many routes, for session cookies, keys of the application's own and
signed headers. It can name the caller, and its answers can be kept for a short time.
[Pull request](https://github.com/marshalyard/gatehouse/pull/5)

## 2027-01-01: two ways past the rules of a route are closed

A review found that `/%61dmin` or `//admin` matched a public `/*` route although a function reads both as `/admin`,
which another route guarded. Such paths are refused now, and headers that change the path or method are not passed on.
[Pull request](https://github.com/marshalyard/gatehouse/pull/4)

## 2027-01-01: ready for strangers, but for TLS

gatehouse's part of step 3 of the [design](../design/gatehouse.md#delivery-order): rates for each client and route,
`allow_from`, CORS, and `/hosts` for a proxy that gets certificates on demand. The proxy itself comes with trainset.
[Pull request](https://github.com/marshalyard/gatehouse/pull/3)

## 2027-01-01: routes that only some may call

Step 2 of the [design](../design/gatehouse.md#delivery-order). A route with `access: stationmaster` needs a token and
`gatehouse:CallRoute`, and roundhouse is called in the name of the route. Refusals are lines about the route in
logbook, with the trace ID of the answer. [Pull request](https://github.com/marshalyard/gatehouse/pull/2)

One thing differs from the design: at most 60 lines a minute are written about a route, and the next one says how many
were left out. Without a limit, a stranger could use up a tenant's allowance in logbook.

## 2027-01-01: a public route to a function

Step 1 of the [design](../design/gatehouse.md#delivery-order). A route that is open to anyone takes a request to a
function, which gets it as an event. Routes come from a file. What a client may not send is removed, paths that can be
read in two ways are refused, and every answer has a trace ID. [Pull request](https://github.com/marshalyard/gatehouse/pull/1)

Two things differ from the design. The client that passes a body on is in gatehouse and not in telegraph, as nothing
else needs it. The limit on open files is not looked at yet.
