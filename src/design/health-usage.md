# Health and usage

Status: **built**, in the order [below](#delivery-order). Every number is a starting guess.

It fills in [signalbox's short section](signalbox.md#health-and-usage) and is most of its delivery step 5.

## Purpose

Whoever runs the platform sees in one place whether it works. A tenant sees how much it used what it declared, and
whether something is failing. Today both mean reading `/metrics` of each component on the machine.

```
$ yard status
component       health      for      version
roundhouse      ready       2 h      0.13.0
pointsman       not ready   3 min    0.9.0     waiting for signalbox to say where events go
stationmaster   ready       2 h      -
goodshed        unknown     1 min    -         does not answer

$ yard usage --tenant shop --since 7d
function/resize           1204 calls, 3 failed, 0 throttled, 41 s of run time
subscription/orders       1198 delivered, 5 failed attempts, 0 dead-lettered
events received           1210
```

**Goals**

- One command for the health of every component, with the reason when something is wrong.
- Usage for each tenant, function and subscription, over a chosen time.
- Nothing is counted twice, whatever is restarted or lost on the way.
- No call or delivery waits for any of it, and the platform works as before while signalbox is down.

**Not goals:** billing, quotas, charts or alarms, the memory a function used, how many events wait now, and a
history of health. `/metrics` stays as it is for monitoring tools.

## Approaches

How usage and health get to signalbox:

| | For | Against |
|---|---|---|
| **A. In the reports that components already send** | no new connection, key or address; works across machines; a lost report is made good by the next | telegraph's report grows, and every component that reports needs a new release |
| B. signalbox reads each component's `/metrics` | components do not change | signalbox must reach every component; destinations carry no tenant; parsing a text format |
| C. Components send usage as CloudEvents through pointsman | usage can also feed functions | pointsman counts its own traffic about itself; delivery and dead letters for what may be lost anyway |

**A**, as the signalbox design proposed. It settles the open question in [observability](../architecture/observability.md).

stationmaster and goodshed are not told what to run, so they do not connect. signalbox **asks their `/readyz`** every
15 s, at addresses in its file: that of stationmaster, which it has already, and `goodshed`, which is
`http://goodshed:8070` unless it says another, as in trainset. Connecting them only to report would give stationmaster, which
everything depends on, a dependency on signalbox. The price is that their version is not shown; `trainset status`
shows it.

[logbook](logbook.md) does not connect either. It is asked in the same way, where the config says where it is.

## What a component reports

The report gets three new fields. Older servers ignore them, and older components leave them out.

| Field | Holds |
|---|---|
| `health` | ready or not, the reason, and the version: the same answer as `/readyz` |
| `run` | a random name for this run of the process |
| `usage` | running totals since the run began, each with tenant, resource, measure and number |

- A report carries only the totals that **changed since the last report that arrived**. That keeps it small, and a
  lost one loses nothing.
- Health that changes is told with the next report, so `yard status` can be up to 15 s behind.
- Reports already go out every 15 s. A crash loses what was used since the last one. That was
  [accepted](signalbox.md#decided-on-2026-12-28).
- Totals are counted apart from `/metrics`, so that removing a function does not take back what it used.

| Component | Resource | Measures |
|---|---|---|
| roundhouse | function | calls, failed, throttled, run time in milliseconds |
| pointsman | subscription | delivered, failed attempts, dead-lettered |
| pointsman | tenant | events received |

In reports the measures are `calls`, `failed`, `throttled` and `run_ms` of `function/<name>`; `delivered`,
`failed_attempts` and `dead_lettered` of `subscription/<name>`; and `received` of the tenant, whose resource is empty.

An event is `received` when it was accepted, not when it was refused or matched nothing.

`failed` is a call that answered with a server error, crashed, ran too long or answered too much.

## What signalbox keeps

For each run it keeps the last total it saw, and adds the difference to the **day's** sum, in one transaction. So a
total that is sent again adds nothing, also after signalbox restarts.

- Days are in UTC, and kept for **90 days**.
- A new run starts from zero, so its first totals are added whole. The last totals of the run before are let go once
  it has been quiet for a day.
- A resource that is deleted keeps its usage until the days pass. A later one of the same name is shown together with
  it.
- A tenant with 100 functions and subscriptions makes about 40,000 rows in 90 days.

## Who may see what

| To | the caller needs |
|---|---|
| see the health of components | `signalbox:ReadComponent`, for operators |
| see a tenant's usage | `signalbox:ReadUsage` on `signalbox:<tenant>:usage`, which `admin`, `developer` and `viewer` cover |

A component can report usage only of its own resources: signalbox drops a measure or a resource kind that is not that
component's. It trusts the tenant named, as it trusts the component to run that tenant's code.

## When things fail

| What | Then |
|---|---|
| signalbox is down | nothing is shown; components send their changed totals when it is back |
| A component is silent for 45 s | it is `unknown`, not `down`, because only the connection is known to be lost |
| A component is of a version that says nothing of its health | it is `unknown`, and `does not say how it is` |
| A component restarts | a new run; what it had not reported is lost |
| signalbox is restored from a backup | what was added since is lost, except what running components report again |
| A report is larger than 4 MiB | the totals are sent in several reports |
| stationmaster or goodshed does not answer | it is `unknown`, with the reason |

## Testing

- The same report twice adds nothing, and so does the first report after signalbox restarts.
- A lost report is made good by the next; a new run adds from zero.
- A component that reports another's kind or measure is ignored.
- Each permission, with and without it, and one tenant asking for another's usage.
- An old component with a new signalbox, and a new component with an old one.
- End to end: send events, and see them in `yard usage`.

## Delivery order

Each is a pull request of its own.

1. **telegraph:** the three fields, and what a server reads from them.
2. **signalbox:** health of the connected components and of those it asks, and `yard status`.
3. **roundhouse** and **pointsman:** report their health. *`yard status` is complete.*
4. **signalbox:** keep usage, and `yard usage`.
5. **roundhouse** and **pointsman:** report their usage. *`yard usage` shows numbers.*
6. **trainset:** the new versions, and the end-to-end test.

## Decided on 2026-12-29

1. **signalbox asks stationmaster and goodshed for `/readyz`,** and does not show their version.
2. **Usage is kept as one sum for each day, for 90 days.**
3. **Quotas wait** until a second person uses the platform, as there is nobody to limit.
