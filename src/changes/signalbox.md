# signalbox changes

What changed in signalbox and why, newest first.

## 2027-01-02: functions in containers

`kind: Function` takes `runtime: container`, which says [what a container needs](../design/functions.md#what-a-container-function-says):
its port, calls at once, times and command. signalbox checks it as roundhouse does, so that whoever declares one hears of
a mistake at once. `code` is what `docker push` put into goodshed. `yard` refuses a file, as it would store that as
WebAssembly. A roundhouse without turntable refuses such a function, says so in `yard get function`, and goes on with the
others. Part of step 6 of [containers](../design/containers.md#delivery-order).
[Pull request](https://github.com/marshalyard/signalbox/pull/19)

## 2027-01-02: routes that are answered later

`kind: Route` takes `event` in place of `to`, so that a webhook [becomes an
event](../design/gatehouse.md#requests-that-are-answered-later). Whoever declares one has to be allowed to send that very
event, or a route could send what its maker may not. [Pull request](https://github.com/marshalyard/signalbox/pull/18)

## 2027-01-02: APIs from OpenAPI documents

`kind: Api` declares many routes at once by a document, which `yard` sends from its file. signalbox reads which functions
it calls and what it opens, with [the reader that gatehouse uses](telegraph.md), and asks for the permissions of each.
It sends gatehouse what it read, and not the text. This is all of signalbox's part in [gatehouse's step
6](../design/gatehouse.md#managed-by-signalbox).
[Pull request](https://github.com/marshalyard/signalbox/pull/17)

## 2027-01-01: routes and hosts

The second part of [gatehouse's step 6](../design/gatehouse.md#managed-by-signalbox): `kind: Route` and `kind: Host`,
which signalbox hands to gatehouse. A route waits for its functions, and they cannot be deleted before it. Opening one
to anyone takes its own permission. `kind: Api` comes next. gatehouse is shown by `yard status` once there is something
of it, as an installation may be without one.
[Pull request](https://github.com/marshalyard/signalbox/pull/16)

## 2026-12-31: lines wait until logbook knows signalbox

Lines that logbook turned away for this are sent again instead of being dropped. [Pull request](https://github.com/marshalyard/signalbox/pull/15)

## 2026-12-31: yard shows the installation's lines

`yard logs --installation` shows what the components say themselves, to operators.
[Pull request](https://github.com/marshalyard/signalbox/pull/14)

## 2026-12-31: signalbox's own lines go to logbook

With `logbook:` in its config, what signalbox says is kept there too. [Pull request](https://github.com/marshalyard/signalbox/pull/13)

## 2026-12-30: yard logs delete

`yard logs delete function/resize --since 10m --until 0s` removes the lines of one function between two times, as
the [logbook design](../design/logbook.md#secrets-in-logs) has it for a secret that was printed.
[Pull request](https://github.com/marshalyard/signalbox/pull/12)

## 2026-12-30: yard status shows logbook

One of the things the [logbook design](../design/logbook.md#what-the-others-need-first) needs from others. A new
setting, `logbook:`, says where it is, and signalbox asks its `/readyz` as it asks goodshed's. It has no default, as an
installation without a logbook is not missing anything. [Pull request](https://github.com/marshalyard/signalbox/pull/11)

## 2026-12-30: yard logs --follow

Step 5 of the [logbook design](../design/logbook.md#delivery-order): lines are shown as they are written, which meets
the goal of the stage. [Pull request](https://github.com/marshalyard/signalbox/pull/10)

## 2026-12-30: yard logs

Ends step 4 of the [logbook design](../design/logbook.md#delivery-order). `yard logs function/resize` shows what a
function printed. [Pull request](https://github.com/marshalyard/signalbox/pull/9)

## 2026-12-30: What a deleted tenant had is removed

Step 3 of [deleting a tenant](../design/tenant-deletion.md#delivery-order): signalbox removes the subscriptions of a
deleted tenant, then its functions, then what was counted of it, and refuses to create anything in it. No released
stationmaster tells of a deletion yet. [Pull request](https://github.com/marshalyard/signalbox/pull/8)

## 2026-12-29: Usage, and `yard usage`

The fourth step of the [health and usage design](../design/health-usage.md): signalbox turns the running totals of
roundhouse and pointsman into a sum for each day, and `yard usage` shows a tenant's. Neither component counts yet. An
older signalbox cannot open the database once this one has. [Pull request](https://github.com/marshalyard/signalbox/pull/7)

## 2026-12-29: Health, and `yard status`

The second step of the [health and usage design](../design/health-usage.md): signalbox shows what a connected component
says of itself, and asks stationmaster and goodshed for `/readyz`. roundhouse and pointsman say nothing yet, so they
show as `unknown`. [Pull request](https://github.com/marshalyard/signalbox/pull/6)

## 2026-12-29: Subscriptions

The third step of the [design](../design/signalbox.md#delivery-order): `kind: Subscription`, which pointsman receives
once roundhouse has its function. A function that a subscription delivers to cannot be deleted. trainset does not
connect pointsman yet. [Pull request](https://github.com/marshalyard/signalbox/pull/5)

## 2026-12-29: `yard` pushes the code

The second step of the [design](../design/signalbox.md#code): `code` can name a `.wasm` file or a tag. `yard` pushes
the file to goodshed, or looks the tag up there, and sends signalbox the digest, so one `yard apply` takes a function
from its file to running. signalbox itself never holds code. [Pull request](https://github.com/marshalyard/signalbox/pull/4)

## 2026-12-29: trainset installs it

[trainset](trainset.md) v0.4.0 installs signalbox and connects roundhouse to it. The README says so.
[Pull request](https://github.com/marshalyard/signalbox/pull/3)

## 2026-12-29: An image

signalbox is released like the other components, as `ghcr.io/marshalyard/signalbox`, with `yard` in the same image.
roundhouse can now [take its functions from it](roundhouse.md). trainset does not install it yet.
[Pull request](https://github.com/marshalyard/signalbox/pull/2)

## 2026-12-28: Functions, as they are declared

The first step of the [design](../design/signalbox.md): `yard apply`, `get` and `delete` for functions, permissions
from stationmaster's policies, and the connection that roundhouse will use. roundhouse cannot connect yet, so no
function runs through it.

A variable that a function's `env` names now gets the tenant in front, which the design did not have. roundhouse fills
`${NAME}` from its own environment, so a tenant could otherwise read what was set for another tenant.
[Pull request](https://github.com/marshalyard/signalbox/pull/1)
