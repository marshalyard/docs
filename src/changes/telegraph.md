# telegraph changes

What changed in telegraph and why, newest first.

## 2027-01-02: TLS settings on their own

`client::tls` gives the settings that `client::http` uses, for a connection that is opened in another way. roundhouse needs
this to send a function's request to the very address that [was checked](../design/containers.md#network). [Pull
request](https://github.com/marshalyard/telegraph/pull/30)

## 2027-01-02: where functions may send requests

`outside` looks up the host of an address such as `https://api.example.com`, and refuses it if it is not on the public
internet: this machine, its network, Docker's networks, and where rented servers hand out keys. The caller connects to
the address that was checked, so a name that changes in between does not help. The owner can allow single internal
addresses. This is for [calls out of containers](../design/containers.md#network), and then for functions in
WebAssembly, which until now are not checked in this way. It cannot tell that a public address belongs to a machine of
one's own.

`server::remove_hops` removes the headers that are about one connection only, for whoever passes requests on. [Pull request](https://github.com/marshalyard/telegraph/pull/29)

## 2027-01-02: one request over an open connection

`client::once` sends a request over a connection that the caller opened, such as to a file, and closes it with the
answer. [turntable](../design/containers.md#turntable) is asked this way, and its gate passes calls on over such
connections. Until now each program that did this had its own copy. [Pull
request](https://github.com/marshalyard/telegraph/pull/28)

## 2027-01-02: served on a file, too

`serve` also takes a socket in a folder, with the same limits as on a port. Only programs that can open the file reach
it, which is how [turntable](../design/containers.md#turntable) is asked, without a port or a token. There is no address
at the other end, so a handler gets no `Peer`. [Pull request](https://github.com/marshalyard/telegraph/pull/27)

## 2027-01-02: a route may send events

A route of gatehouse may send events to its own tenant without a policy, as it may already call its function. This is for
[requests that are answered later](../design/gatehouse.md#requests-that-are-answered-later), which go to pointsman. A deny
still holds. [Pull request](https://github.com/marshalyard/telegraph/pull/26)

## 2027-01-02: one reader for the documents of APIs

`openapi` reads a document, and what `x-marshalyard` says about each operation. signalbox is to decide by it who may
declare an API, and [gatehouse](../design/gatehouse.md#managed-by-signalbox) serves it, so both have to read the same.
YAML aliases are refused, as `$ref` is there for what is used twice.
[Pull request](https://github.com/marshalyard/telegraph/pull/25)

## 2027-01-01: who is at the other end

A handler now gets the address of the connection's other end, which `serve` dropped before. [gatehouse](../design/gatehouse.md)
needs it to tell a function where a request came from. [Pull request](https://github.com/marshalyard/telegraph/pull/24)

## 2026-12-31: lines are kept until logbook knows the sender

logbook turns away a component whose key it does not have yet. Its lines now wait and are sent again, instead of being
dropped. [Pull request](https://github.com/marshalyard/telegraph/pull/23)

## 2026-12-30: info!, warn! and error!

The first piece of the components' own lines, step 7 of the [logbook design](../design/logbook.md#sending). They print
what `eprintln!` printed, and send it to logbook as a line about the component, or about a thing that it looks after.
[Pull request](https://github.com/marshalyard/telegraph/pull/22)

## 2026-12-30: an answer can be read as it comes

For `yard logs --follow`. [Pull request](https://github.com/marshalyard/telegraph/pull/21)

## 2026-12-30: an answer comes with its headers

For `yard logs`, which says when logbook left something out. [Pull request](https://github.com/marshalyard/telegraph/pull/20)

## 2026-12-30: Log lines can be sent to logbook

The first part of step 4 of [logbook](../design/logbook.md#sending): a queue that never makes a call wait, with a share
for each thing, sending as OpenTelemetry logs, signed, and a `logbook` config section. No component sends yet.
[Pull request](https://github.com/marshalyard/telegraph/pull/19)

## 2026-12-30: Files of records that survive a crash

The start of step 2 of [logbook](../design/logbook.md#delivery-order): `records` is pointsman's record format and
recovery, moved here so that pointsman and logbook's store share it. The format on disk is unchanged.
[Pull request](https://github.com/marshalyard/telegraph/pull/18)

## 2026-12-30: Log lines with the time and the call

The first part of step 1 of [logbook](../design/logbook.md#delivery-order): `log` writes a line with its time, what it
is about, and the call, trace and event where known. Nothing that comes from outside can start a second line or fake a
field. [Pull request](https://github.com/marshalyard/telegraph/pull/17)

## 2026-12-30: A component learns that a tenant was deleted

Step 2 of [deleting a tenant](../design/tenant-deletion.md#delivery-order): `Deletions` tells a component what to remove
and reports back when it has. A component that does not handle it refuses the item, so that a deletion never counts as
done there. [Pull request](https://github.com/marshalyard/telegraph/pull/16)

## 2026-12-29: Components say how they are and what was used

The first step of the [health and usage design](../design/health-usage.md). A report can carry the health of a component
and running totals of what was used, and a server can read both. Nothing sends them yet. [Pull request](https://github.com/marshalyard/telegraph/pull/15)

## 2026-12-29: The `signalbox` section

A component reads its `signalbox:` section, and connects, with telegraph, so that roundhouse and pointsman do it the
same way. [Pull request](https://github.com/marshalyard/telegraph/pull/14)

## 2026-12-29: A stand-in for any followed server

For the tests of components: `testing::Followed` plays a server such as signalbox and sends any item. pointsman needs it
to take its subscriptions from signalbox. [Pull request](https://github.com/marshalyard/telegraph/pull/13)

## 2026-12-28: The SQLite file of a component is shared

stationmaster and signalbox both keep what was declared in one SQLite file, with a record of every change, and had the
same code for it. It is now in telegraph, behind the feature `store`, so that a component that keeps nothing of this
kind does not get SQLite with it. The files that stationmaster has already written open unchanged.
[Pull request](https://github.com/marshalyard/telegraph/pull/12)

## 2026-12-28: What the command line of an API needs

stationmaster's command line and `yard` of [signalbox](../design/signalbox.md) do the same things: read who runs them,
read files that declare several things, send signed requests and read the answers. That code is now here, once.

A request that is refused for want of a valid token now says `WWW-Authenticate: Bearer`, as the
[API conventions](../architecture/api.md) ask, in every component that takes a bearer token.
[Pull request](https://github.com/marshalyard/telegraph/pull/11)

## 2026-12-28: An item may take long

[signalbox](../design/signalbox.md#what-the-components-need) will tell roundhouse which functions to run, and
fetching the code of one can take minutes. The connection dealt with one item after the other, so a slow registry would
have held up every tenant, and after 45 seconds roundhouse would have been taken for lost.

- **A component can answer "working on it",** with a reason such as "fetching its code". It goes on with the other
  items, and what was there before keeps running, also after a restart.
- **When the work ends, the item is tried again at once,** not at the next try up to 30 seconds later.
- **The server sees what is worked on,** and is told when a report arrives, so it can act on it without looking again
  and again.
- **Work that nobody wants any more can end:** the component is told when an item is replaced or removed meanwhile.

**Old and new versions understand each other.** Reports have one new field, which older servers ignore. Such a server
would show an item as applied while it is still worked on. The only server today is stationmaster, whose policies
never take long.

**Names cannot start or end with `-` any more,** as goodshed can have no repository called `-shop`.
[stationmaster](stationmaster.md) refuses new tenants with such a name. roundhouse and pointsman only warn when they
find one in their config file, for a tenant or a function, because it may be in use: a component must not stop working
because it was updated. A later version will refuse it there too.
[Pull request](https://github.com/marshalyard/telegraph/pull/10)

## 2026-12-28: Signing in for an hour, and functions that have their own code

Two rules that [goodshed](../design/goodshed.md#who-may-do-what) needs, so that `docker login` works with
stationmaster and roundhouse can fetch functions.

- **An account may use one token for an hour,** instead of 60 seconds, but only with a component that asks for it, and
  only if the token is for no other component. All other tokens still end after 60 seconds. A token says who
  someone is and not what they may do, so removing the account or its policy ends its access at once.
- **A function may pull code of its own tenant without a policy.** A deny still holds, and code of another tenant
  needs the policies of both.

Nothing changes for the components that are there.
[Pull request](https://github.com/marshalyard/telegraph/pull/9)

## 2026-12-28: Clients that stop reading are disconnected

A component serves a limited number of connections at once. A client that asked for something and then stopped
reading kept one of them for as long as it liked, so a few such clients could lock everyone else out. Now a
connection ends once its client has taken nothing for 30 seconds. A slow client is fine as long as it reads, and so
is a request that takes long to answer.

goodshed needs it most, as it sends large files. Every component gets it with its next version of telegraph,
without a change of its own.
[Pull request](https://github.com/marshalyard/telegraph/pull/8)

## 2026-12-27: A test that sometimes failed

One test restarted a component without waiting until its last change was saved, and failed when the disk was
slow. It now waits. The library itself did not change: a component that stops too early gets the change from
the server again.
[Pull request](https://github.com/marshalyard/telegraph/pull/7)

## 2026-12-27: Tenants are named and addressed the same everywhere

`tenant` turns a tenant and a name into the key that a component uses inside, `shop/resize`, and finds the
tenant in an address such as `/tenants/shop/functions/resize`. What names no tenant belongs to `default`.
`config` can now check that a name is short and plain enough to be part of an address.

roundhouse already has code like this, and pointsman needs the same for its own
[tenants](../architecture/tenancy.md). pointsman uses it first, and roundhouse then drops its copy.
[Pull request](https://github.com/marshalyard/telegraph/pull/6)

## 2026-12-27: One guard for every component

`guard` puts the last three changes together. It holds a component's copy of what
[stationmaster](../design/stationmaster.md) knows, keeps it up to date, and answers two questions: who sent
this request, and may they do this? If stationmaster is down, it goes on with the copy. Without any copy
it answers `503`, so that events are tried again and not lost.

stationmaster decides about its own API with the same code, so both ends always agree. A component's
delivery may call the target it was made for, in its own tenant, without a policy. A deny still holds.

`config` reads the `stationmaster` section that all components have.
[Pull request](https://github.com/marshalyard/telegraph/pull/5)

## 2026-12-27: Permission checks

`access` decides whether a caller may do something, with policies like those of AWS IAM, as
[ADR 10](../adr/0010-iam-permissions.md) decided. The [rules](../design/stationmaster.md#deciding) are those
of the design. Every answer comes with its reason, for the log and for `explain`.

Policies become Cedar rules, built as data. Any error means that the request is refused. Only the
policies that can apply are evaluated, so a decision takes about 0.02 ms on an x86_64 Mac, with 10 policies
or with 1,000. The answers were compared with a second, simple evaluator, on 24,000 random requests, and
all agreed.

Cedar is the largest dependency so far, with 49 crates. A component's first build takes minutes longer.
With this, step 2 of [stationmaster](../design/stationmaster.md#delivery-order) is done, and no component uses
it yet. [Pull request](https://github.com/marshalyard/telegraph/pull/4)

## 2026-12-27: Signed identities

`identity` lets a component prove who it is, as [ADR 9](../adr/0009-signed-identities.md) decided: names,
private keys, and short-lived tokens that say who is calling and for whom they are meant. The receiver
knows which keys to accept and what each may speak for. A token is always taken out of a request, so
that a function cannot see it by accident.

`connection` now uses this. The component proves who it is, and every line from the server is signed, so
nobody in between can change, repeat or leave out anything. What is sent can still be read without
TLS.

Tokens are made and checked by the `jsonwebtoken` library, with the cryptography of `ring`, which HTTPS
here uses already. On an x86_64 Mac, making one takes about 0.03 ms and checking one 0.07 ms.
Deciding what a caller may do is the next step. No component uses any of this yet.
[Pull request](https://github.com/marshalyard/telegraph/pull/3)

## 2026-12-27: Components connect and listen

`connection` keeps the items that a component holds the same as those on a server. It is the first step
of [stationmaster](../design/stationmaster.md#delivery-order), which will send policies this way, and
signalbox will send functions and subscriptions. It follows the
[design](../design/signalbox.md#how-changes-reach-a-component), which changed in three places while
building it: the server keeps no history of changes, a refused change is tried again by itself, and
restoring a backup gives the server a new identity.

Nothing uses it yet, and **nothing is signed yet**: the server checks callers as it likes, but the
component trusts whoever answers. Signing is the next step. A component writes its whole copy again
after a change, which suits hundreds of items; many thousands are not measured.

`server::serve` can now send an answer bit by bit. Existing components need no change.
[Pull request](https://github.com/marshalyard/telegraph/pull/2)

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
