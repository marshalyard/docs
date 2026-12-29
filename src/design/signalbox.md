# signalbox

Status: **being built**, and reviewed on 2026-12-28 against the components as they are. Every number is a
starting guess.

## Purpose

In a rail yard, the signal box is where someone decides how the yard is set and makes it so.
signalbox is the platform's control plane: you tell it what should exist, and it keeps
[pointsman](../components/pointsman/design.md), [roundhouse](functions.md) and later components
matching that. It is [stage 4](../roadmap.md).

**Decided:** we write our own ([ADR 2](../adr/0002-own-control-plane.md)). Components connect to
signalbox and receive changes one at a time, through telegraph. Nothing can
be changed while signalbox is down, but what is running continues. Secrets are protected by file
permissions at first, and encrypted before anyone else uses the platform. What was decided later is
[at the end](#decided-on-2026-12-28).

**Goals**

- One place to declare functions and subscriptions, with a clear answer to "is it live, and if
  not, why?"
- One tenant's mistake never blocks another's change.
- Events and functions keep working when signalbox is down.
- A component still works alone, from its own file.

**Not goals for stage 4:** more than one signalbox, choosing which machine runs a function,
installing or starting components ([trainset](trainset.md) does that), a web page, billing, functions with a
[role](stationmaster.md#identities).

**What exists already:** the connection, in telegraph, which carries stationmaster's policies today; tenants and
permissions in every component; goodshed for the code; and actions such as `roundhouse:PutFunction`, which policies
can name, although nothing checks them yet.

## The big picture

```
   yard, later yardmaster ---- code ----> goodshed, where roundhouse fetches it
            |
            |  "function resize should exist"
            v
   +---------------- signalbox ----------------+
   |  API --> store --> items per component    | <---- policies ---- stationmaster
   |          (SQLite)                         |
   +-------------------------------------------+
        ^                          ^
        |  components connect,     |
        |  receive items, report   |
     pointsman                roundhouse
```

Events and HTTP requests never pass through signalbox. It is only involved when something changes.

## Resources

A **resource** is what a user declares, in the form that the [API conventions](../architecture/api.md#things) describe
for all components.

```yaml
kind: Function
tenant: shop
name: resize
runtime: wasm
code: ./resize.wasm            # `yard` pushes it, and sends its digest
timeout: 3s
allow_http: ["https://api.images.example"]
---
kind: Subscription
tenant: shop
name: orders-to-resize
match: { type: "order.*", source: "/shop" }
to: resize
```

| Resource | Owned by, as in names and actions | Fields |
|---|---|---|
| `Function` | roundhouse | those of a function in roundhouse's file. `code` replaces `component`. For containers, see [functions](functions.md#what-a-container-function-says) |
| `Subscription` | pointsman | `match`, `to`, and how to deliver: `concurrency`, `timeout`, `retry`, `dead_letter_max_size` |
| `Destination` | pointsman | the address of a webhook outside, and its `headers`. A subscription can name it in place of a function, as `to: { destination: billing }` |
| `Quota` | the installation | what one tenant may use: functions, memory, events, disk. Set by an operator |

- **`Destination` is needed to move over.** A pointsman takes everything from its file or everything from signalbox,
  and files today can name any address. It comes [after functions](#delivery-order), and only for operators at first:
  a tenant that may choose any address could make pointsman call stationmaster, or the owner's router.
- **`match` can be a list.** An event that fits several entries is still delivered once.
- **How to deliver belongs to the subscription,** not to the function, because pointsman does it. Two subscriptions to
  one function are two destinations then, and each has its own retries. So rare, important events are not
  held up by many others. It costs more in pointsman ([limits](#what-the-components-need)), and an event that fits both
  subscriptions runs the function twice. Use one subscription with a list where that is not wanted.
- **A function that a subscription names cannot be deleted**, as in stationmaster.

### Items

An **item** is what one component needs to know. signalbox turns resources into items.

| Item | For | Holds |
|---|---|---|
| `function` | roundhouse | the function, with the whole address of its code |
| `subscription` | pointsman | a destination **together with what it matches** |

The first design had two items for pointsman, a destination and a route. The review showed why it must be one. A new
pointsman receives a full list in the order of the last change. A route can then come before its destination, would be
refused, and would wait 30 s for the next try. One item is right or wrong as a whole.

**Order still matters across components.** If pointsman learnt of a subscription before roundhouse had
the function, roundhouse would answer `404` and the events would go to dead letters. So signalbox:

- **makes** the function first, and sends the subscription once roundhouse reports the function applied;
- **deletes** the subscription first. pointsman stops matching, delivers what waits and lets go; only then is the
  function's item removed.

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

This is built, and works between stationmaster and the components:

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
- **Working on it.** An item that takes long, such as one whose code is fetched, holds up no other. The component says
  so with a reason, and tries it again as soon as the work is done.
- **Reports** are always complete: how far the component is, what it refuses or still works on, and why. A lost one is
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
  url: https://signalbox:8050
  public_key: "77ab…"            # as for stationmaster; trainset makes and fills in both
```

It needs the `stationmaster` section too, and the component signs in with the same key. The copies are two files, so
each server can be down or restored without the other.

With this section, destinations, routes, functions or tenants in the file are an error: a component takes
them from its file or from signalbox, never both. Settings about the process itself, such as the
address, storage and registries, always stay in the file. For now a change of roundhouse's file needs a restart
with this section.

## Status

| Status | Meaning |
|---|---|
| `pending` | saved, not yet applied by every component that needs it; with the reason, such as "fetching its code" |
| `live` | applied everywhere |
| `refused` | a component refused it; the reason is shown, and the previous version still runs |
| `draining` | being deleted, waiting for events already accepted |
| `unknown` | the component is not connected; the last known status is shown with its time |

```
$ yard apply -f resize.yaml
function/resize                 live
subscription/orders-to-resize   refused by pointsman: 13 destinations can need 520 open files, 480 are left
```

A `PUT` answers as soon as the resource is saved, with `pending`. `yard` then asks until every one is `live` or
refused, for up to a minute, and its exit code says which.

## Code

`yard` does the pushing, so signalbox never holds code, and needs no permission for goodshed:

1. `code: ./resize.wasm` names a file. `yard` pushes it to the repository `<tenant>/<name>` with **the caller's own
   token**, which needs `goodshed:PushImage`. It skips what is there already.
2. It sends `code: resize@sha256:…` to signalbox. Without a host this means the tenant's own code in the platform's
   registry.
3. signalbox adds the registry's address, from its config, for roundhouse. The two addresses differ: people reach
   goodshed from outside, and roundhouse inside the platform's network.

A tag, as in `code: resize:v1`, is turned into a digest by `yard` before it is sent. A reference with a host is
another registry, which roundhouse's file must know.

goodshed does not know what is deployed, so someone can delete an image that a function runs. `yard` asks signalbox
before it deletes one. Whoever uses another tool is not stopped; running functions go on from roundhouse's copy.

## Storage

SQLite, in one file next to signalbox. It holds resources, items, the record of changes, component
status and usage. There is nothing extra to install on a Raspberry Pi, and a backup is one file.

SQLite allows [one writer at a time](https://www.sqlite.org/whentouse.html), which suits one
signalbox making small changes. It rules out several signalboxes sharing the file. That is accepted,
because components keep working without it.

A resource and its items are saved together. So a crash never leaves one without the other, and what still has to be
done follows from what is saved.

## Access

signalbox checks each request with its own copy of the policies, like every component.

| To | the caller needs |
|---|---|
| make, read or delete a function | `roundhouse:PutFunction`, `ReadFunction`, `DeleteFunction` on it |
| make a subscription | `pointsman:PutSubscription` on it, **and** `roundhouse:CallFunction` on its target ([why](stationmaster.md#giving-away-more-than-you-have)) |
| read or delete one | `pointsman:ReadSubscription`, `DeleteSubscription` |
| make a destination outside | `pointsman:PutDestination` on it, **and** `signalbox:OpenOutside` in the installation, which only operators have |
| set a quota; see and `accept` components | `signalbox:PutQuota`, `signalbox:ReadComponent`, `AcceptComponent`, for operators |
| see usage and the record of changes | `signalbox:ReadUsage`, `ReadChanges` in the tenant |

- A tenant's ready-made policy `admin` covers all but the operator's; `developer` covers functions and subscriptions;
  `viewer` covers reading.
- The second permission for destinations outside is needed because `admin` and `developer` cover every action of
  pointsman in their tenant, also new ones.
- **Components** sign their own tokens ([ADR 9](../adr/0009-signed-identities.md)). A component receives only the
  items meant for it.
- **A function gets only its tenant's variables.** roundhouse fills `${NAME}` in `env` from its own environment, so
  signalbox puts the tenant in front: `${API_KEY}` in tenant `my-shop` becomes `${TENANT_MY_SHOP__API_KEY}`. A name
  cannot hold `__` or start with `_`, so it cannot spell another tenant's.
- **Secrets** are the weak point. A function's `env` may hold secrets, which would then sit in
  signalbox's database and in roundhouse's saved copy. As a minimum, files are readable only by
  the process, the API never returns a secret's value, and logs never contain one. That is enough
  while the owner is the only user. Encryption comes before other people use the platform, and
  needs a decision on where the key lives.

signalbox can deploy code to every machine, so whoever controls it controls the platform. It should
not be reachable from the internet.

## Health and usage

The [design of health and usage](health-usage.md) says more.

Components report both over the same connection, which settles an open question in
[observability](../architecture/observability.md). Today's reports hold neither, so telegraph gets new fields for them.

- **Health:** ready or not, with the reason, and the component's version. A component that is silent for 45 s is shown
  as `unknown`, not `down`, because only the connection is known to be lost.
- **Usage:** running totals per tenant and resource, with an identifier for this run of the
  component. Totals can be sent again without being counted twice, and a lost report is covered by
  the next. A crash loses what was used since the last report, about 15 s. That is enough for seeing
  consumption, and not for billing.

`/metrics` stays for monitoring tools and does not depend on signalbox.

## When things fail

| Failure | What happens |
|---|---|
| signalbox is down | events and functions continue; nothing can be changed or viewed |
| signalbox's disk is lost | components keep running and refuse the empty list; restore the backup, or apply the resource files again and accept |
| stationmaster is down | changes are still possible, with signalbox's copy of the policies |
| goodshed is down | functions that need new code stay `pending`; everything else can change |
| A component is down | its changes wait; it starts from its saved copy and catches up |
| A component's disk is lost | it receives the full list; for pointsman, undelivered events are lost with the disk, as today |
| A component refuses an item | the status says why; other items are not affected |
| roundhouse is up and pointsman is not | functions are deployed; their subscriptions stay `pending` |

## What the components need

Found by reading them. Without the parts in bold, the goals above are not met.

**telegraph**

- **An answer besides "applied" and "refused": "working on it".** [Built](../changes/telegraph.md). Items are applied
  one after the other, and nothing else is sent meanwhile. Fetching code can take minutes, so one tenant's slow registry
  would hold up everyone, and after 45 s the component would seem lost.
- Trying again at once when the work is done, not only every 30 s. Built.
- Telling the server that a report has arrived. Built.
- Fields for health, version and usage in reports. These come with [step 5](#delivery-order), which shows them.

**stationmaster**

[All of this is built.](../changes/stationmaster.md)

- signalbox as a component that connects, and that tokens can be meant for.
- **Which policies signalbox receives.** A component gets the policies that name its own actions. signalbox checks
  actions of roundhouse and pointsman, and would receive none of them, and refuse everyone. So it also gets those about
  roundhouse, pointsman, gatehouse and `stationmaster:PassRole`.
- The new actions.

**pointsman**

- **Starting from the saved copy.** It must know all its destinations before it starts to deliver. If they were added
  one by one after the start, each would begin with *new* events and skip those that waited for it.
- **Waiting for the first list.** If it is connected for the first time and events wait for a destination, it refuses
  to start today, because the destination is missing. It must answer `503` until the list is there, and then deliver.
- Applying one item: a changed copy of the config, given to the reload that exists.
- Deleting in one step: stop matching, and let go once nothing waits. The two steps exist, but a person has to do
  them. It can take over an hour with the default retries, so `yard delete --now` sends what is left to dead letters.
- A cap on destinations, worked out at the start from the limit on open files, and refused with a clear reason.
  [Built](../changes/pointsman.md). It counts files and not destinations, as each needs as many as its `concurrency` says.

**roundhouse**

- (built) **Preparing one function at a time.** A reload keeps the engine and every function that did not change.
- (built) A fixed limit on memory for one call, `server.max_memory`. The engine reserves this room when it is made, and
  a function that wants more is refused. Another limit in the file makes a new engine, without a restart.
- Fetching code beside the connection, with "working on it" until it is there.

An [explicitly empty](trainset.md#what-the-components-need-first) config, which pointsman and roundhouse accept, is
what they start with.

## Moving from a file

Functions and routes that were written into `trainset.yaml` move once:

1. `yard import trainset.yaml` prints them as resources, to be read and kept. It names what it cannot translate, such
   as `${NAME}`, whose value only the component knows, routes with `fallback`, and addresses that are not a function.
2. `yard apply` sends them. They stay `pending`, as no component is connected.
3. `trainset up` with the functions removed and signalbox on. The components connect and get the items.

Destinations keep their names. pointsman stores what waits by that name, so nothing is lost or sent twice more than
usual. For this, a subscription's destination is called what the subscription is called, and `import` names
subscriptions after today's destinations.

trainset then installs signalbox by default. An installation without it goes on with the file.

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
  full list, a different database identity. Built, in telegraph.
- **Ordering:** a function and its subscription applied together must send no event to dead letters.
- **Failure:** kill signalbox, pointsman and roundhouse during a change, and check that they agree
  in the end.
- **Isolation:** a tenant whose items are all refused, or whose registry never answers, must not delay another's.
- **Access:** each row of the table, once with and once without the permission, and across tenants.
- **Moving:** events that wait while a pointsman moves from its file to signalbox arrive once.
- **Scale:** measure how long 1,000 changes take, and where pointsman's destinations stop scaling.

## Delivery order

Each step ends with something that can be used, and permissions are there from the first.

1. **Functions.** The API, storage and access; roundhouse connected; `yard apply`, `get`, `delete`. *A function whose
   code was pushed before is live after one command, and can be called.*
2. **Code.** `yard` pushes it. *From a `.wasm` file to a running function with one command.*
3. **Subscriptions.** pointsman connected, the order between the two, and draining. *An event reaches a function that
   nobody wrote into a file.*
4. **Moving over.** `import`, destinations outside, trainset installs signalbox. *The platform at home is managed with
   `yard`, and files are no longer edited.*
5. **Seeing.** Health, usage, quotas, `yard status`, and restoring a backup. *This meets the goal of stage 4.*

`yard` is a second program in signalbox's repository, as they share the resources and change together. It also applies
stationmaster's kinds, so that one file and one command are enough. trainset writes the file with the addresses that
`yard` needs.

## Decided on 2026-12-28

1. **Each subscription has its own retries and its own place in the events.** So rare events do not wait behind
   busy ones. An event that matches two subscriptions runs the function twice.
2. **Only operators may make webhooks to addresses outside the platform,** until addresses can be checked. A tenant
   could otherwise point pointsman at the internal network.
3. **Errors are one line of text** with a status code. JSON can be added later.
4. **The last change wins** when two people change the same thing. `If-Match` lets a client check first.
5. **`yard` lives in signalbox's repository,** as the two change together.
6. **Losing up to about 15 s of usage in a crash is accepted.** Usage is not for billing.

## Open questions

1. Where the key for encrypting secrets lives. Decide before other people use the platform.
