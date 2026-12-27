# signalbox

Status: **proposed, not built**. Every number is a starting guess.

## Purpose

In a rail yard, the signal box is where someone decides how the yard is set and makes it so.
signalbox is the platform's control plane: you tell it what should exist, and it keeps
[pointsman](../components/pointsman/design.md), [roundhouse](functions.md) and later components
matching that. It is [stage 4](../roadmap.md).

**Decided:** we write our own ([ADR 2](../adr/0002-own-control-plane.md)). Components connect to
signalbox and receive changes one at a time, through a shared library named telegraph. Nothing can
be changed while signalbox is down, but what is running continues. Secrets are protected by file
permissions at first, and encrypted before anyone else uses the platform. Everything else here is
a proposal.

**Goals**

- One place to declare functions and subscriptions, with a clear answer to "is it live, and if
  not, why?"
- One tenant's mistake never blocks another's change.
- Events and functions keep working when signalbox is down.
- A component still works alone, from its own file.

**Not goals for stage 4:** more than one signalbox, choosing which machine runs a function,
installing or starting components, a web page, billing.

## The big picture

```
   yard, later yardmaster
            |
            |  "function resize should exist"
            v
   +---------------- signalbox ----------------+
   |  API --> store --> items per component    |
   |          (SQLite)                         |
   +-------------------------------------------+
        ^                          ^
        |  components connect,     |
        |  receive items, report   |
     pointsman                roundhouse
```

Events and HTTP requests never pass through signalbox. It is only involved when something changes.

## Resources and items

A **resource** is what a user declares. An **item** is what one component needs to know. signalbox
turns the first into the second.

```yaml
kind: Function
name: resize
spec:
  runtime: wasm
  code: ./resize.wasm
  timeout: 3s
  allow_http: ["https://api.images.example"]
---
kind: Subscription
name: orders-to-resize
spec:
  match: { type: "order.*", source: "/shop" }
  to: resize
```

| Resource | Item for roundhouse | Item for pointsman |
|---|---|---|
| Function | the function and its code's digest | a destination, once something subscribes |
| Subscription | none | a route to that destination |

Every resource has a tenant, a kind and a name, a `spec` written by the user, a `status` written by
signalbox, and a version that grows with each change. The exact names and API paths follow the
shared conventions, which are written before stage 3.

**One pointsman destination per function, not per subscription.** Several routes can share a
destination. This matters because each destination reads the whole log and reserves open files. It
also means that retry settings belong to the function.

**Order matters across components.** If pointsman learnt of a subscription before roundhouse had
the function, roundhouse would answer `404` and the events would go to dead letters. So signalbox:

- **creates** in order: the function, then the destination and route once roundhouse reports the
  function applied;
- **removes** in reverse: the route, then the destination once it has drained, then the function.

## How changes reach a component

The component opens one HTTP request to signalbox and keeps it open. signalbox answers with a
stream of JSON lines. The component reports back with ordinary requests.

```
component                                   signalbox
   | connect: who I am, last revision 41        |
   |------------------------------------------->|
   |            42  set     function/resize {…} |
   |<-------------------------------------------|
   |            43  remove  function/old        |
   |<-------------------------------------------|
   | 42 applied                                 |
   | 43 refused: "still receiving events"       |
   |------------------------------------------->|
   |            heartbeat, every 15 s           |
   |<-------------------------------------------|
```

- **Revisions.** Each change gets a higher number. After a break the component says how far it had
  come, and receives the items that changed since. signalbox keeps no history for this: the current
  items and the latest removals are enough. If it no longer remembers a removal, it sends the full
  list.
- **Signed.** Each line is signed for this component and this connection, as
  [stationmaster](stationmaster.md#the-copy-in-each-component) explains.
- **Whole items.** A change carries the complete item, so receiving one twice does no harm.
- **Applied alone.** Each item is accepted or refused by itself, with a reason. A refused item
  leaves the previous version running, also after a restart. It is tried again every 30 s, because a
  reason such as "still receiving events" passes by itself.
- **Saved first.** The component writes an accepted item to its own disk before reporting it. After
  a restart it starts from that copy, without waiting for signalbox.
- **Reports** are always complete: how far the component is, what it refuses and why. A lost one is
  made good by the next, 15 s later at most.
- **Checked.** With its reports the component sends a digest of the items it holds. If that does
  not match, signalbox sends the full list. This is the loop that corrects drift.
- **Reconnecting** waits longer after each failure, with a random part, so that components do not
  all return at once.

Envoy's [xDS protocol](https://www.envoyproxy.io/docs/envoy/latest/api-docs/xds_protocol) solves
the same problem with the same ideas: versions, and accepting or refusing each update. We borrow
the ideas, not the protocol, which brings gRPC and Envoy's own resource types.

### An empty signalbox must not erase the yard

If signalbox lost its database, its full list would be empty, and components would obediently
remove everything. So each database has a random identity, sent on connecting. A component that
sees a different identity, or a revision lower than its own, **changes nothing**, keeps running and
reports the mismatch. An operator who meant it, for example after restoring a backup, confirms with
`yard component accept pointsman`.

Restoring a backup gives the database a new identity. Otherwise it would use the same numbers again for
other changes, and could catch up with a component before anyone noticed.

### In the component

```yaml
signalbox:
  url: https://signalbox:8070      # it signs in with its own key, as stationmaster knows it
```

With this section, destinations, routes or functions in the file are an error: a component takes
them from its file or from signalbox, never both. Settings about the process itself, such as the
address and storage, always stay in the file.

This becomes part of **telegraph**, the Rust library that all components share, named after the line
that carried messages between signal boxes. Until then, telegraph holds only the
[basics](../changes/telegraph.md) that they have in common. The protocol is documented, so a component in another
language can implement it.

## Status

| Status | Meaning |
|---|---|
| `pending` | saved, not yet applied by every component that needs it |
| `live` | applied everywhere |
| `refused` | a component refused it; the reason is shown, and the previous version still runs |
| `draining` | being removed, waiting for events already accepted |
| `unknown` | the component is not connected; the last known status is shown with its time |

```
$ yard apply -f resize.yaml
function/resize                 live
subscription/orders-to-resize   refused by pointsman: too many destinations (24 of 24)
```

## Storage

SQLite, in one file next to signalbox. It holds resources, items, the list of changes, component
status and usage. There is nothing extra to install on a Raspberry Pi, and a backup is one file.

SQLite allows [one writer at a time](https://www.sqlite.org/whentouse.html), which suits one
signalbox making small changes. It rules out several signalboxes sharing the file. That is accepted,
because components keep working without it.

**Function code** is not stored here. It is pushed to a registry, by default
[goodshed](../adr/0012-own-registry.md), whatever the runtime. `yard` does that when a resource names a local
file. signalbox keeps only the digest, and roundhouse fetches the code by it and checks it.

## Access

- **People and services** sign in through stationmaster, and each API call is checked against its
  rules, for the tenant concerned.
- **Components** sign their own tokens ([ADR 9](../adr/0009-signed-identities.md)). A component receives only the items meant for it.
- **Secrets** are the weak point. A function's `env` may hold secrets, which would then sit in
  signalbox's database and in roundhouse's saved copy. As a minimum, files are readable only by
  the process, the API never returns a secret's value, and logs never contain one. That is enough
  while the owner is the only user. Encryption comes before other people use the platform, and
  needs a decision on where the key lives.

signalbox can deploy code to every machine, so whoever controls it controls the platform. It should
not be reachable from the internet.

## Health and usage

Components report both over the same connection, which settles an open question in
[observability](../architecture/observability.md).

- **Health:** ready or not, with the reason. A component that is silent for 45 s is shown as
  `unknown`, not `down`, because only the connection is known to be lost.
- **Usage:** running totals per tenant and resource, with an identifier for this run of the
  component. Totals can be sent again without being counted twice, and a lost report is covered by
  the next. A crash loses what was used since the last report, about 10 s. That is enough for seeing
  consumption, and not for billing.

`/metrics` stays for monitoring tools and does not depend on signalbox.

## When things fail

| Failure | What happens |
|---|---|
| signalbox is down | events and functions continue; nothing can be changed or viewed |
| signalbox's disk is lost | components keep running and refuse the empty list; restore the backup, or apply the resource files again |
| A component is down | its changes wait; it starts from its saved copy and catches up |
| A component's disk is lost | it receives the full list; for pointsman, undelivered events are lost with the disk, as today |
| A component refuses an item | the status says why; other items are not affected |
| roundhouse is up and pointsman is not | functions are deployed; their subscriptions stay `pending` |

## What the components need

**pointsman**

- The telegraph client, and a saved copy of its items.
- Applying one item. Its reload already adds and removes destinations one by one, after comparing
  whole configurations, so much of this exists.
- A draining state. Today, removing a destination is refused until its events are gone, so a person
  must reload twice and guess when. With draining, one request is enough. It can take over an hour
  with the default retries, so `yard delete --now` sends what is left to dead letters instead.
- A cap on destinations worked out from its open-file limit, refused with a clear reason.

**roundhouse** should treat each function as a separate item from its first version, even while it
reads them from a file. Then stage 4 adds a source of items and does not restructure it.

## Approaches considered

| | For | Against |
|---|---|---|
| A. signalbox writes config files | no change in components | one bad entry blocks all; needs an agent on every machine; no status for each item |
| B. signalbox calls an API on each component | simple requests | signalbox must reach every component; each needs a protected admin API; a restarted component waits to be told |
| **C. Components connect and listen** | each item stands alone; works across machines; components catch up by themselves | the most work at first; a protocol to keep compatible |

**C** was chosen. Kubernetes operators and etcd were ruled out by ADR 2 and by running on one
Raspberry Pi.

## Testing

- **The protocol**, with a fake component: breaks at every step, repeated and missing changes, a
  full list, a different database identity.
- **Ordering:** a function and its subscription applied together must send no event to dead letters.
- **Failure:** kill signalbox, pointsman and roundhouse during a change, and check that they agree
  in the end.
- **Isolation:** a tenant whose items are all refused must not delay another's.
- **Scale:** measure how long 1,000 changes take, and where pointsman's destinations stop scaling.

## Delivery order

1. **telegraph**: what signalbox needs beyond the connection itself, which
   [stationmaster](stationmaster.md#delivery-order) already brings in stage 3.
2. **signalbox alone:** API, storage and status.
3. **roundhouse connected:** deploy a function, code included, with `yard`.
4. **pointsman connected:** subscriptions, ordering and draining.
5. **Access:** stationmaster's sign-in and rules on every call. This meets the goal of stage 4.
6. **Operating:** health, usage, backup and restore, image and release.

## Open questions

1. Where the key for encrypting secrets lives. Decide before other people use the platform.
2. Is losing up to about 10 s of usage in a crash acceptable?
3. Should deleting a function that still has subscriptions be refused, or remove them too?
   Refusing is proposed.
