# logbook

Status: **decided, not built**. Every number is a starting guess, unless it says measured.

## Purpose

A railway keeps a logbook: who passed when, and what went wrong. logbook keeps what functions and components write,
and shows it to those who may read it. It is what CloudWatch Logs is to AWS.

**Goals**

- `yard logs function/resize --follow` shows what that function writes, as it writes it, with the time and the trace.
- Nobody sees another tenant's lines.
- Logging never slows a call or makes one fail. What is lost is counted, and the gap is shown.
- One noisy function cannot fill the disk or push out the lines of others.
- It is small enough for a Raspberry Pi, and the platform works the same without it.

**Not goals**

- An audit trail. stationmaster's record of changes may never lose a line, and stays where it is.
- Metrics, usage and storing traces ([observability](../architecture/observability.md)).
- A search engine of our own, or a query language for users.
- Alarms. They come later, as events that a function can receive.

## How it works

```
 function prints a line
        |
   roundhouse ---- adds time, function, call, trace
        |          (other components do the same with their own lines)
   telegraph ----- a queue in memory; calls never wait for it
        |  OTLP over HTTP
     logbook ----- who sent it? which tenant? within its limits?
      |     \
      |      '---> those who follow right now
 VictoriaLogs ---- stores and searches; only logbook can reach it
      |
     logbook ----- may the caller read this?
        |
  yard logs, yardmaster
```

The store is VictoriaLogs, an existing program ([ADR 15](../adr/0015-logs-in-victorialogs.md)). It knows nothing about
our permissions and sets no limits per tenant. logbook is what surrounds it: tenants, permissions, limits, live
following and the API. Nothing else speaks to the store, so it can be replaced without anyone else noticing.

## A line

| Field | Example | |
|---|---|---|
| `time` | `2026-12-28T15:04:05.123Z` | when it was written, by the component's clock |
| `about` | `roundhouse:shop:function/resize` | the thing it concerns. Tenant and permission both follow from this one name |
| `text` | `resized 3 images` | as printed, up to 16 KiB; the rest is cut off, and the line says so |
| `level` | `error` | only if known |
| `call` | `9f2c…` | one call of a function |
| `trace` | `4bf9…` | leads to the trace, and to lines of other components |
| `event` | `A-1042` | the event that caused the call, if any |
| `from` | `roundhouse` | the component that sent it |
| `run`, `number` | `71c0…`, `5121` | the start of that component and a counter: keeps the order, and finds duplicates |

- **What a function prints is only ever `text`.** It cannot set another field, so it cannot pretend to be another
  function.
- **roundhouse gives every call an ID and a trace ID**, also when tracing is off. Today its lines have neither.
- **The level is not guessed.** Many programs write ordinary messages to standard error. roundhouse's own lines about
  a function, such as "stopped after 30 s", are `error`.
- **A component writes about what the line concerns.** When pointsman gives up on a destination of `shop`, the line
  has that destination's name, so the tenant sees why its events do not arrive. A line about the component itself,
  such as "connected to stationmaster", has the name of the component, and belongs to no tenant.

## Sending

telegraph gets one call that replaces the components' `eprintln!`, about 58 in the four that have it. It writes the
line to standard error as before, and puts it in a queue if logbook is configured.

**The format is [OTLP](https://opentelemetry.io/docs/specs/otlp/) over HTTP as JSON**, at `/v1/logs`. telegraph
already sends traces this way, and so a component used on its own can send its lines to any OpenTelemetry collector.
The fields above become [OpenTelemetry's](https://opentelemetry.io/docs/specs/otel/logs/data-model/) where it has them
(time, body, severity, trace ID), and attributes where it does not. logbook translates them for the store, as
VictoriaLogs refuses OTLP as JSON (tried with 1.57.0).

**The queue** works as for traces, but has a share for each thing, because here one can flood it:

| | |
|---|---|
| Size | 4 MiB for each component, of which one `about` may use a quarter |
| Sent | every second, or at 512 lines |
| No answer, or `429` or `5xx` | tried again with growing pauses, while the lines stay in the queue |
| Another `4xx` | not tried again: dropped and counted, and reported once |
| Queue or share is full | new lines are dropped and counted for that `about` |

When there is space again, the first thing sent is a line such as `312 lines are missing here`. So whoever reads the
log knows that it has a gap, and does not conclude that nothing happened.

A line is lost if its component crashes before sending it, at most about a second's worth. On an ordinary stop the
queue is sent first, for up to 5 s. Writing to the disk first would avoid this, but costs a write per line, and
standard error still has it.

## Writing, and who may

Only components write. They sign each request as they do everywhere ([ADR 9](../adr/0009-signed-identities.md)), and a
rule that needs no policy says what about:

| Component | May write about |
|---|---|
| each | itself |
| roundhouse | any `roundhouse:*:function/*` |
| pointsman, goodshed, gatehouse, signalbox | the things that they own, by the same pattern |

So a component that is broken into can forge lines about its own things, and not about others. A line that breaks the
rule is dropped and counted, and the rest of the request is kept.

logbook then checks the tenant's limits, removes what it already has by `run` and `number`, writes to the store, and
only then answers. It has no queue of its own: while the store is down it answers `503`, and lines wait in the
components.

**Tenants in the store.** VictoriaLogs separates tenants by [two 32-bit
numbers](https://docs.victoriametrics.com/victorialogs/#multitenancy) in the headers `AccountID` and `ProjectID`. Two
rules follow:

- **A request without them silently means tenant 0**, for writing and reading (tried). logbook has one function that
  makes requests to the store, which cannot be called without a tenant, and 0 is never used.
- **The numbers are random, not counted.** logbook keeps the list of names and numbers. If it is restored from an
  older backup, counting on would give a new tenant the number, and the lines, of another. Lines about the
  installation have a number too.

A tenant that is removed and made again gets a new number, so it does not see the old lines.

## Reading, and who may

| Request | |
|---|---|
| `GET /v1/tenants/{tenant}/lines` | lines of the tenant, oldest first |
| `GET /v1/lines` | lines about the installation |
| `GET /v1/tenants/{tenant}/lines/about` | what has lines, and since when |
| `GET /v1/tenants/{tenant}/lines/usage` | used today, the allowance, and lines dropped |
| `POST /v1/tenants/{tenant}/lines/delete` | remove lines, see [below](#secrets-in-logs) |

| Parameter | Example | |
|---|---|---|
| `about` | `function/resize` | one thing; `*` at the end is allowed |
| `since`, `until` | `1h`, or a time | default: the last hour |
| `text` | `timeout` | lines that contain this, as it is; no patterns |
| `level`, `call`, `trace`, `event` | | exactly this |
| `limit` | `200` | at most 1,000; more through the `Link` header |
| `follow` | | keep the connection open for new lines |

The answer is one JSON object per line of text (`application/x-ndjson`). The rest follows the [API
conventions](../architecture/api.md). LogsQL, the store's own language, is not offered: a query from outside would
then have to be made safe, and the store could no longer be replaced.

```
$ yard logs function/resize --since 10m
15:04:05.123  9f2c  resized 3 images
15:04:07.801  a01b  error: stopped after 30 s
15:04:07.802        312 lines are missing here
```

**Permission** is `logbook:ReadLines` on the thing itself, such as `roundhouse:shop:function/resize`. So a policy can
allow the logs of one function and not of another, and an explicit deny wins as everywhere.

- **For several things at once**, logbook knows every name that has lines. It decides for each, and asks the store
  only for those that are allowed. A denied function is missing from the result and from `about`. The answer says that
  something was left out, not what.
- **The ready-made policies** `admin` and `developer` get it. Being allowed to *call* a function does not include
  reading its logs.
- **Operators** read lines about the installation. Inside a tenant they see nothing without being in one of its
  groups, as [stationmaster](stationmaster.md) has it. Whoever controls the machine can read everything.
- **The copy of the policies** is telegraph's, as in every component, so reading works while stationmaster is down.

## Following

VictoriaLogs can follow by itself, but [waits 5 s by
default](https://docs.victoriametrics.com/victorialogs/querying/#live-tailing) so that late lines come in order, and
6.0 s were measured. For someone waiting for a line, that feels broken. logbook sees every line anyway, so it passes
them on itself:

1. It starts collecting new lines for the caller.
2. It asks the store for the past, and sends that.
3. It sends what it collected, without what was already sent, and goes on.

A new line can be found in the store only after about a second. logbook therefore keeps the last 10 s in memory, up to
8 MiB, and adds them in step 2. A line should arrive about 1 s after it was printed, most of it telegraph's pause.

- An empty line every 15 s shows that the connection lives. The permission is checked again each time, so someone who
  loses it stops reading.
- A follower that reads too slowly is told how many lines it missed. It never holds up others.
- At most 10 followers per tenant and 100 in all.
- `yard` connects again by itself, and continues after the last line it has.

## Limits, age and deletion

The store has one age for everything and [no limits per
tenant](https://docs.victoriametrics.com/victorialogs/#retention). Deleting is possible, but its documentation says
that it is [for rare cases, not for frequent use](https://docs.victoriametrics.com/victorialogs/#how-to-delete-logs).
So keeping each tenant under a size by deleting its oldest lines would work against the store. **logbook limits what
comes in instead:**

| Limit | Default | |
|---|---|---|
| Age | 7 days, for the installation | the store drops whole days, which costs almost nothing |
| Allowance for each tenant | 100 MiB of text per day | an operator can change it for one tenant |
| Share of one thing | half of its tenant's | one function cannot use up the day for the others |
| All logs on disk | 5 GiB | the store then drops its oldest day, for all tenants |
| Things with lines, per tenant | 1,000 | further names are refused and counted |

- **So a tenant's size is bounded:** its allowance times the days, here 700 MiB of text. In the trial, 46 MB took 12
  MB on disk.
- **Above the allowance**, lines are dropped and counted until midnight UTC, and one line says so. Lines of level
  `error` have a tenth of the allowance kept for them, because they matter most when something goes wrong.
- **The limit on the disk is a safety net.** If all allowances together could pass it, logbook warns at its start, as
  one tenant could then shorten the history of others.
- **A shorter age for one tenant** can hide older lines when reading. They would still be on the disk until the common
  age, and the documentation has to say that. It is left out at first.
- **A removed tenant** is one of the rare cases: its lines are deleted at once.

## Secrets in logs

A function can print a password. No program can find that reliably, so there is no filter that promises to.

- **Components never log** tokens, keys, bodies of requests, or the values of a function's `env`. A test in each looks
  for them.
- **roundhouse knows the values** that it put into a function's environment from `${NAME}`. It could replace them in
  the function's output. That catches the most common accident, printing the environment, and no more ([open
  question](#decided-on-2026-12-28)).
- **Lines are not public to the tenant:** reading them is a permission of its own.
- **Deleting:** `logbook:DeleteLines`, for `admin` only, removes the lines about one thing between two times. The
  store does it in the background, and logbook hides them at once. Each use is itself written down, with who did it.
  The secret must still be changed, as someone may have read it, and it can be in Docker's own log.

## When things fail

| What | Then |
|---|---|
| logbook is down or slow | calls go on. Components keep up to 4 MiB of lines, then drop and count. Everything is still in `docker logs` |
| The store is down | the same, as logbook answers `503`. Followers still connected see no new lines, and are told why |
| The disk is full | the store stops accepting lines before that. Dropped and counted |
| stationmaster is down | reading and writing go on with the copy of the policies |
| An answer is lost, so lines are sent twice | removed by `run` and `number`; after a restart of logbook, removed when reading |
| A component's clock is wrong | a time more than 10 minutes in the future, or older than the age, is replaced by the time of arrival |
| logbook's database is lost | the old lines have no names any more and disappear with age. New ones work |
| A query is too large | stopped after 10 s, with a hint to choose a shorter time |

## Threats

| Threat | Answer |
|---|---|
| A tenant reads another's lines | the tenant comes from the checked path, never from a parameter or a line; one function speaks to the store; tests for each request |
| Something else in the network asks the store directly | the store has no permissions of its own, so it is in a Docker network with logbook only |
| A function forges lines, or hides something with control characters | it controls only `text`. The API returns that as it is, inside JSON; `yard` and yardmaster escape it |
| Search text that changes the query | quoted in one place, and tested with random input |
| A flood of lines | a share in the queue, an allowance per day, and the output limit per call that roundhouse has today (64 KiB) |
| Heavy queries | at most 4 at once, 2 for each tenant, with a time limit |
| A component is broken into | it can write only about its own things, and read nothing |
| A stolen backup | logs are not in it, unless the owner wants that |

## On one machine

trainset adds two containers. logbook listens on port 8030, bound to this machine like the others. The store has no
port outside, and its own network with logbook.

- **Memory, measured** on a Mac with an Intel processor, not yet on ARM: the store uses 8 MiB at rest, and 177 MiB
  after 200,000 lines. trainset gives its container a limit of 256 MiB, and tells the store to stay below it.
- **`docker logs` stays**, with Docker's own limit on size. It is where to look when logbook itself is what is broken.
- **Backups** leave the lines out and keep logbook's database, with the tenants' numbers and limits. Lines are many,
  change all the time, and are gone after a week anyway. `backup: { logs: true }` includes them; as trainset stops
  everything for a backup, copying the folder is enough.
- **Turning it off:** `logbook: { enabled: false }`. Components then write to standard error only, as today.

## What the others need first

- **telegraph:** the log call, the queue, and the rule about who may write about what.
- **roundhouse:** an ID and a trace ID for every call, and the event's ID from the request.
- **stationmaster:** the actions `logbook:ReadLines` and `logbook:DeleteLines`, and telling components that a tenant
  was removed.
- **`yard`:** it asks logbook directly and not through signalbox, so logs can be read while signalbox is down.

## Metrics

Lines and bytes accepted; dropped, by reason (queue, allowance, not allowed, store down); time until the store
answered; followers; queries and their time; disk used. Each component also counts what it sent and dropped. Tenants
are not labels, as in the other components: a tenant sees its own numbers under `usage`.

logbook sends its own lines to itself, except those about writing lines, which go to standard error only. Otherwise
one failure would cause the next.

## Testing

- **Tenants:** two tenants with things of the same names. Every request is tried as the other, and with names made to
  confuse. A stand-in for the store fails the test if a request arrives without a tenant's number, or with 0.
- **Permissions:** a denied function is missing from lists, searches, `about` and following. Losing the permission
  ends a follow.
- **Loss:** stop logbook and the store while lines arrive. Afterwards, stored and counted as dropped add up to what
  was written, and nothing is there twice.
- **Speed:** a function that prints without end slows no other call. Compared with logging off.
- **Following:** no line is missing or doubled where the past meets the present, tried with many starts at random
  moments.
- **The real store**, in the version that trainset ships, on x86_64 and ARM, with its memory measured on a Raspberry
  Pi.

## Delivery order

1. **telegraph and roundhouse:** lines with time, call and trace, on standard error. *Useful at once:* `docker logs`
   can be searched for one call.
2. **telegraph sends them** by OTLP, with the queue and the counts. *Useful:* they can go to any OpenTelemetry
   collector.
3. **logbook takes lines in and answers queries** for one function, with tenants and permissions. *Useful:* `yard logs
   function/resize`.
4. **Following.** This meets the goal of the stage.
5. **Limits per tenant**, `usage`, and the lines that say what is missing. In trainset's set only from here on, as a
   flood could fill the disk before.
6. **The other components' lines**, and those for operators.
7. **Deleting**, and removed tenants.

yardmaster reads the same API in stage 6.

## Decided on 2026-12-28

1. **The store:** VictoriaLogs behind logbook, rather than Loki or our own ([ADR
   15](../adr/0015-logs-in-victorialogs.md)).
2. **How to limit a tenant:** an allowance per day and one age for all, rather than an exact size for each. It fits
   the store and is easy to explain. The price: a tenant cannot keep a little for a long time.
3. **Default age and allowance:** 7 days and 100 MiB per day. Enough to look into last week's failure.
4. **Logs in backups:** no, unless asked for.
5. **Lines also in Docker's log:** yes. It costs a second copy, which Docker limits, and works when logbook does not.
   But whoever may use Docker reads all tenants' lines there, as today.
6. **Who reads by default:** `admin` and `developer` in a tenant; operators only lines about the installation.
7. **Replacing known secret values in a function's output:** yes, in step 1, for values of at least 8 characters. The
   documentation must say that it is no protection against a function that prints them in another form.

## Open question

Levels inside a function's own text, such as JSON with a `level`: later, when a function of ours needs it.
