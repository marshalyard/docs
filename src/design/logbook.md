# logbook

Status: **being built**: steps 1 to 6 of the [delivery order](#delivery-order) and the deleting of lines are built, and logbook is in trainset's set; rewritten on 2026-12-30 around a store of our own. Every number is a starting guess, unless it says measured.

## Purpose

A railway keeps a logbook: who passed when, and what went wrong. logbook keeps what functions and components write,
and shows it to those who may read it. It is what CloudWatch Logs is to AWS.

**Goals**

- `yard logs function/resize --follow` shows what that function writes, as it writes it, with the time and the trace.
- Nobody sees another tenant's lines.
- Logging never slows a call or makes one fail. What is lost is counted, and the gap is shown.
- One noisy function cannot fill the disk or push out the lines of others.
- It is small enough for a Raspberry Pi, and the platform works the same without it.
- Its store is fast and takes little room, by [measures](#how-fast-and-how-small) that are tested.
- We learn how a log store works by building one.

**Not goals**

- An audit trail. stationmaster's record of changes may never lose a line, and stays where it is.
- Metrics, usage and storing traces ([observability](../architecture/observability.md)).
- A query language, searching by pattern, or ranking results. Search finds lines that contain a text.
- A store that spans machines. Its layout [leaves room](#more-than-one-machine) for that.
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
    store -------- logbook's own: a folder for each tenant
      |
     logbook ----- may the caller read this?
        |
  yard logs, yardmaster
```

The store is our own, a part of logbook ([ADR 17](../adr/0017-own-log-store.md)). It knows nothing of permissions or
limits: it takes lines of a tenant, finds them and removes them. logbook is what surrounds it: tenants, permissions,
limits, live following and the API.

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

telegraph gets one call that replaces the components' `eprintln!`, about 90 in the six that have it. It writes the
line to standard error as before, and puts it in a queue if logbook is configured.

**The format is [OTLP](https://opentelemetry.io/docs/specs/otlp/) over HTTP as JSON**, at `/v1/logs`. telegraph
already sends traces this way, and so a component used on its own can send its lines to any OpenTelemetry collector.
The fields above become [OpenTelemetry's](https://opentelemetry.io/docs/specs/otel/logs/data-model/) where it has them
(time, body, severity, trace ID), and attributes where it does not.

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

logbook then checks the tenant's limits, leaves out what it already has by `run` and `number`, writes to the store, and
only then answers. It has no queue of its own: while it cannot write it answers `503`, and lines wait in the
components.

## The store

It is a Rust module in the logbook repository with a small interface: add lines of a tenant, read the lines that match,
remove. Nothing else touches its files.

```
logs/
  tenants/
    shop/                    one folder for each tenant
      2026-12-30/            one for each day, in UTC, by the time of the line
        000001.part          sealed: compressed, with an index
        000002.part
        000003.open          lines as they arrive; at most one in a day
  installation/              the same, for lines that belong to no tenant
```

**Writing.** A batch is appended to the day's `.open` file, each line with its length and a checksum, as in pointsman's log. logbook
answers once it is written, and asks the disk to keep it once a second. So lines survive a crash of logbook, and a power
cut loses at most about a second of them. After a crash, what is half written at the end is cut off.

**Sealing.** When an open file reaches 8 MiB, or its day is over, it becomes the part with the same number:

1. The lines are sorted by `about`, then by time.
2. They are cut into blocks of up to 256 KiB. A block has lines of one `about` only.
3. Each block is compressed on its own.
4. An index at the end says for each block its `about`, its first and last time, which levels it has, and a filter.

The part is written under another name, kept by the disk, renamed, and only then the open file is removed. If both
are there after a crash, the part is complete and the open file is removed, so no line is there twice. A crash before
the rename leaves only the open file, and sealing starts again.

**The filter** of a block is a [Bloom filter](https://en.wikipedia.org/wiki/Bloom_filter) over every three characters in
its lines, and over its `call`, `trace` and `event` values. It can say that a block certainly has no such text, so that
the block is not even read. It works for any text of three characters or more, also a part of a word.

**Searching** takes the days of the time asked for, and in their indexes the blocks with the right `about`, time and
level. Those that the filter does not rule out are read, decompressed and searched. An open file is read as it is, up to the
last whole line. It goes from the newest day back, and stops as soon as it has enough.

| | For | Against |
|---|---|---|
| One file of plain lines for each day | a few hundred lines of code | large, and every search reads everything |
| **Compressed blocks with filters** | small, and most blocks are skipped | sealing, and a format of our own to keep readable |
| An index of every word | the fastest search | larger than the lines, far more code, and finds words only |

**Concurrency.** One task for each tenant writes. A part is never changed in place, so any number of readers need no lock; deleting lines
writes it anew and renames it over the old one. Nothing is shared between tenants.

**Memory.** Indexes, filters and blocks are read when asked. Keeping the indexes of recent parts, up to 32 MiB, can
be added if reading them turns out to cost much; so far it takes milliseconds.
It does not keep lines.

### Store format

All numbers are little-endian. A **string** is its length in 2 bytes, then UTF-8; a length of 0 means not there. Times
are nanoseconds since 1970 in UTC, in 8 bytes. Checksums are CRC32C.

**A line** is stored the same way in open files and in blocks:

| Field | Bytes |
|---|---|
| `time` | 8 |
| `number` | 8 |
| `run` | 16 |
| flags: the level in 3 bits (0 unknown, then trace, debug, info, warn, error), one bit for "cut off" | 1 |
| `from`, `call`, `trace`, `event` | a string each |
| `text` | a string, at most 16 KiB |

`about` comes before the line in an open file, as a string. In a part it is in the index, once for each block.

**An open file** has the form of [pointsman's log](../components/pointsman/design.md), whose code moves into telegraph so that both use one
copy. It starts with 16 bytes: the magic `LGOPEN`, the version, a random salt and a checksum. Then one record for each
line: the length with a flag (4), a salted checksum of that word (4), a checksum of the line (4), and the line. The flag
marks the first record after the disk was asked to keep the file. So an unfinished end can be told from later damage.
The salt stops a line's text from posing as a record. If there is damage before the end, the lines before it are
kept, the file is set aside as `.damaged`, and it is counted.

**A part** has four pieces, in this order:

| Piece | Content |
|---|---|
| Header, 16 bytes | magic `LGPART`, version (2), compression (1, where 1 is zstd), 3 zero bytes, checksum (4) |
| Blocks | each one's lines, compressed, one after another |
| Filters | one for each block, one after another |
| Index | see below |
| Footer, 28 bytes | where the index starts (8), its length (4), its checksum (4), the magic again (8), a checksum of the footer (4) |

The index holds:

- for each `run` in the part, the highest `number` (16 + 8 bytes). This is how lines sent twice are found after a
  restart. Deleting lines leaves it as it was.
- the number of blocks, and for each: `about` (string), where it starts (8), its stored and unpacked length (4 + 4),
  its checksum (4), the first and last time (8 + 8), one bit for each level it has (1), the number of lines (4), where
  its filter starts (8), the filter's length (4) and checksum (4).

A reader takes the index, the filters and the blocks from one open file handle, so a part that is written anew while it
reads does no harm. A block that fails its checksum is skipped and reported as missing lines. A damaged index or
footer loses its part, which is set aside and counted. A file with a newer version than logbook knows is left alone.

**The filter** works on bytes, so a search text of three bytes or more can use it, and a shorter one reads every block
that fits otherwise.

| | |
|---|---|
| What goes in | every 3 bytes in a row of each `text`; each `call`, `trace` and `event` value, marked so that it cannot be taken for text |
| Size | 10 bits for each different entry, rounded up to a power of two, at least 512 bytes and at most 16 KiB |
| Hashing | 64-bit FNV-1a with a final mix, written in logbook so that it never changes under us; its two halves give 4 bit positions |

At 10 bits an entry, about 1 search in 100 reads a block for nothing, for each thing looked up. A block with very many
different entries reaches the 16 KiB and does worse. A text of several characters has to pass for all of them, which
helps. A filter can be a large share of its block once that is compressed, so step 3 measures both sizes and may change
these numbers.

### The store in Rust

```rust
impl Store {
    /// Recovers open files and reads what is needed to find duplicates.
    pub fn open(dir: &Path) -> Result<Store>;

    /// Returns once the lines are written. Lines already there are left out.
    pub async fn add(&self, of: &Owner, lines: Vec<Line>) -> Result<Added>;

    /// The newest lines that match, oldest of them first.
    pub async fn search(&self, of: &Owner, query: &Query) -> Result<Found>;

    /// The things that have lines, and since when.
    pub async fn about(&self, of: &Owner) -> Result<Vec<(About, Time)>>;

    pub async fn remove(&self, of: &Owner, about: &About, from: Time, to: Time) -> Result<u64>;
    pub async fn remove_all(&self, of: &Owner) -> Result<()>;

    /// Removes days that are too old, then the oldest until the size fits.
    pub async fn expire(&self, of: &Owner, age: Duration, size: u64) -> Result<Expired>;

    pub fn size(&self, of: &Owner) -> u64;
}

/// A tenant, or the installation. Made only from a valid name, so it is safe as a folder name.
pub enum Owner { Tenant(TenantName), Installation }

pub struct Query {
    /// The things to search, already permitted. Empty finds nothing.
    pub about: Vec<About>,
    pub since: Time,
    pub until: Time,
    pub text: Option<String>,
    pub level: Option<Level>,
    pub call: Option<String>,
    pub trace: Option<String>,
    pub event: Option<String>,
    pub limit: usize,
}

pub struct Found {
    pub lines: Vec<(About, Line)>,
    /// A damaged block or part was skipped.
    pub incomplete: bool,
}
```

- **Writing:** each owner has one writer behind a lock, and `add` waits its turn. logbook answers `503` if that takes
  too long. The writer also seals, so no two tasks ever write in one folder. Disk work runs on threads that may block.
- **Reading:** `search` lists the files, skips an open file whose part is there, and lists again if a file it listed is
  gone. It stops at the query's time limit.
- **Errors** are few: no room on the disk, damaged, and any other error from the system. Permissions, limits and
  allowances are logbook's, not the store's.

### How fast, and how small

Starting guesses, to be measured in the delivery order, on this kind of Mac and on a Raspberry Pi. VictoriaLogs stored
the same 200,000 lines in 12 MB and used 177 MiB afterwards (measured on the Mac,
[ADR 15](../adr/0015-logs-in-victorialogs.md)).

| | Target on the Mac |
|---|---|
| Lines taken in | 50,000 a second |
| Disk for those 200,000 lines, sealed | 15 MB or less |
| Memory at rest, and while taking in and searching | 20 MiB and 100 MiB |
| One function's last day, out of 1 GiB of a tenant's lines | under 0.2 s |
| A rare text in all of that 1 GiB | under 1 s |

A measurement in the repository makes the same lines each time, so that a change that makes it slower or larger is seen.

Measured on the Mac after step 3, with lines like a request log in ten functions:

| | 200,000 lines, 12 MB of text | 7,000,000 lines, 425 MB of text |
|---|---|---|
| Lines taken in | 120,000 a second | 104,000 a second |
| Disk, sealed | 8 MB | 287 MB |
| One function's newest lines | 2 ms | 6 ms |
| A rare text in all of them | 18 ms | 0.65 s |

Memory is not measured yet, nor is anything on a Raspberry Pi.

### More than one machine

Tenants share nothing in the store, so a tenant's folder could live on another machine, with something in front that
knows where each one is. That belongs to [several machines](../plan.md#m10-it-grows), and is not built now.

## Reading, and who may

| Request | |
|---|---|
| `GET /v1/tenants/{tenant}/lines` | the newest lines of the tenant that match, oldest of them first |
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

A time is such as `2026-12-30T15:04:05Z`, and `about` is the whole name or what follows the tenant. The headers
`logbook-left-out` and `logbook-incomplete` say that something is not shown. Pages through `Link` are not built yet.

The answer is one JSON object per line of text (`application/x-ndjson`). The rest follows the [API
conventions](../architecture/api.md). There is no query language: a query from outside would have to be made
safe, and the parameters cover what is needed.

```
$ yard logs function/resize --since 10m
15:04:05.123  9f2c  resized 3 images
15:04:07.801  a01b  error: stopped after 30 s
15:04:07.802        312 lines are missing here
```

**Permission** is `logbook:SearchLines` on the thing itself, such as `roundhouse:shop:function/resize`. So a policy can
allow the logs of one function and not of another, and an explicit deny wins as everywhere.

- **For several things at once**, logbook knows every name that has lines. It decides for each, and reads from the
  store only those that are allowed. A denied function is missing from the result and from `about`. The answer says that
  something was left out, not what.
- **The ready-made policies** `admin` and `developer` get it. `viewer` does not, which is why it is not named `Read…`: a viewer may do every `*:Read*`. Being allowed to *call* a function does not include
  reading its logs.
- **Operators** read lines about the installation. Inside a tenant they see nothing without being in one of its
  groups, as [stationmaster](stationmaster.md) has it. Whoever controls the machine can read everything.
- **The copy of the policies** is telegraph's, as in every component, so reading works while stationmaster is down.

## Following

logbook sees every line, and a line can be read from the store as soon as it is written. So to follow, logbook starts
collecting new lines for the caller, sends what the store has, then what it collected without what was already sent, and
goes on. A line should arrive about 1 s after it was printed, most of it telegraph's pause.

- An empty line every 15 s shows that the connection lives. The permission is checked again each time, so someone who
  loses it stops reading.
- A follower that reads too slowly is told how many lines it missed. It never holds up others.
- At most 10 followers per tenant and 100 in all.
- `yard` connects again by itself, and continues after the last line it has.

## Limits, age and deletion

| Limit | Default | |
|---|---|---|
| Age | 7 days | each tenant can have its own; whole days are removed |
| Size on disk for each tenant | 1 GiB | its oldest day goes first |
| Allowance for each tenant | 100 MiB of text a day | so that a flood does not push out the history |
| Share of one thing | half of its tenant's allowance | one function cannot use up the day for the others |
| All logs on disk | 5 GiB | the oldest day of all goes first |
| Things with lines, per tenant | 1,000 | further names are refused and counted |

- **What was used** is at `lines/usage`, for those with `logbook:SearchLines` on `logbook:<tenant>:usage`. The bytes of
  a day are read from its files after a restart; the counts of dropped lines start again.
- **An operator sets** another age, size or allowance for a tenant in logbook's config.
- **Above the allowance**, lines are dropped and counted until midnight UTC, and one line says so. Lines of level
  `error` have a tenth of the allowance kept for them, because they matter most when something goes wrong.
- **The size of all logs is a safety net.** If all tenants' sizes together could pass it, logbook warns at its start.
- **A deleted tenant** loses its folder. logbook is one of the components that stationmaster tells of a
  [deletion](tenant-deletion.md), and waits for. It refuses lines of that tenant from then on, also late ones. A name is
  used only once, so no new tenant gets the old lines.

## Secrets in logs

A function can print a password. No program can find that reliably, so there is no filter that promises to.

- **Components never log** tokens, keys, bodies of requests, or the values of a function's `env`. A test in each looks
  for them.
- **roundhouse knows the values** that it put into a function's environment from `${NAME}`. It could replace them in
  the function's output. That catches the most common accident, printing the environment, and no more ([open
  question](#decided-on-2026-12-28)).
- **Lines are not public to the tenant:** reading them is a permission of its own.
- **Deleting:** `logbook:DeleteLines`, for `admin` only, removes the lines about one thing between two times. The
  thing and both times have to be said. The
  store first seals what is open, then writes the parts that have such lines anew, without them, so they are no longer
  on the disk, and they are not taken again if resent. A damaged part stops it, as it cannot be said to be without them. Each use is itself
  written down, with who did it. With `yard` it is `yard logs delete function/resize --since 10m --until 0s`. The secret must still be changed, as someone may have read it, and it can be in
  Docker's own log.

## When things fail

| What | Then |
|---|---|
| logbook is down or slow | calls go on. Components keep up to 4 MiB of lines, then drop and count. Everything is still in `docker logs` |
| The disk is nearly full | logbook stops taking lines in before that and answers `503`. Reading goes on |
| stationmaster is down | reading and writing go on with the copy of the policies |
| An answer is lost, so lines are sent twice | logbook keeps the highest `number` it has stored of each `run`, also from the files after a restart, and takes no line twice |
| logbook crashes while writing or sealing | what is half written is cut off, and sealing starts again |
| A part is damaged | the blocks that fail their checksum are skipped, the answer says that lines are missing, and it is counted |
| A component's clock is wrong | a time more than 10 minutes in the future, or older than the age, is replaced by the time of arrival |
| A query is too large | stopped after 10 s, with a hint to choose a shorter time |

## Threats

| Threat | Answer |
|---|---|
| A tenant reads another's lines | the tenant comes from the checked path, never from a parameter or a line; one function speaks to the store; tests for each request |
| Lines that are made to confuse the store, or a damaged file | every length in a file is checked before it is used, and reading files is tested with random bytes |
| A function forges lines, or hides something with control characters | it controls only `text`. The API returns that as it is, inside JSON; `yard` and yardmaster escape it |
| A text that is expensive to search for | it is taken as it is, with no patterns, and a query has a time limit |
| A flood of lines | a share in the queue, an allowance per day, and the output limit per call that roundhouse has today (64 KiB) |
| Heavy queries | at most 4 at once, 2 for each tenant, with a time limit |
| A component is broken into | it can write only about its own things, and read nothing |
| A stolen backup | logs are not in it, unless the owner wants that |

## On one machine

trainset adds one container. logbook listens on port 8030, bound to this machine like the others.

- **`docker logs` stays**, with Docker's own limit on size. It is where to look when logbook itself is what is broken,
  and it keeps the lines of a deleted tenant until Docker drops them.
- **Backups** leave the lines out. `backup: { logs: true }` includes them; as trainset stops everything for a backup,
  copying the folder is enough.
- **Turning it off:** `logbook: { enabled: false }`. Components then write to standard error only, as today.

## What the others need first

- **telegraph:** the log call, the queue, and the record files that pointsman
  has today, so that pointsman and the store share them.
- **roundhouse:** an ID and a trace ID for every call, and the event's ID from the request.
- **stationmaster:** the actions `logbook:SearchLines` and `logbook:DeleteLines`, in the ready-made policies `admin` and
  `developer`, and logbook among those that keep something of a tenant.
- **signalbox:** asking logbook's `/readyz`, so that `yard status` shows it with the others.
- **`yard`:** it asks logbook directly and not through signalbox, so logs can be read while signalbox is down.

## Metrics

Lines and bytes accepted; dropped, by reason (queue, allowance, not allowed, disk full); time to write a batch; followers; queries and their time; blocks read and skipped; disk used. Each component also counts what it sent and dropped. Tenants
are not labels, as in the other components: a tenant sees its own numbers under `usage`.

logbook sends its own lines to itself, except those about writing lines, which go to standard error only. Otherwise
one failure would cause the next.

## Testing

- **Tenants:** two tenants with things of the same names, and names made to confuse. Every request is tried as the
  other. Deleting one leaves the other's files as they were.
- **Permissions:** a denied function is missing from lists, searches, `about` and following. Losing the permission
  ends a follow.
- **The store:** what a search finds is compared with a plain list in memory, for many random lines and questions, also
  across sealing. The filter never rules out a block that has the text.
- **Crashes:** logbook is killed while it writes and while it seals, also between the rename and the removal. Every line that was answered is there, once.
- **Damaged files:** random bytes and lengths in a file lead to an error, never to a crash.
- **Loss:** stop logbook while lines arrive. Afterwards, stored and counted as dropped add up to what was written.
- **Speed:** a function that prints without end slows no other call. The [measures](#how-fast-and-how-small) of the
  store, on x86_64 and ARM.

## Delivery order

Each is usable and can be measured on its own.

1. **telegraph and roundhouse:** lines with time, call and trace, on standard error. *Useful at once:* `docker logs`
   can be searched for one call.
2. **logbook, the store:** record files moved to telegraph, then writing, reading open files, and age. A command that reads the files, and the measurement.
3. **logbook, parts:** sealing, compression, filters. Measured against step 2 and the targets.
4. **telegraph sends lines** by OTLP, and logbook takes them in and answers for one function, with tenants and
   permissions. *Useful:* `yard logs function/resize`.
5. **Following.** This meets the goal of the stage.
6. **Limits per tenant**, `usage`, removed tenants, and the lines that say what is missing. In trainset's set only from
   here on, as a flood could fill the disk before.
7. **The other components' lines**, those for operators, and deleting lines.

yardmaster reads the same API in stage 6.

## Decided on 2026-12-28

1. **The store:** our own, since 2026-12-30 ([ADR 17](../adr/0017-own-log-store.md)). Before, VictoriaLogs
   ([ADR 15](../adr/0015-logs-in-victorialogs.md)).
2. **How to limit a tenant:** an allowance a day, and a size and an age of its own, which our store can keep exactly.
3. **Default age and allowance:** 7 days and 100 MiB per day. Enough to look into last week's failure.
4. **Logs in backups:** no, unless asked for.
5. **Lines also in Docker's log:** yes. It costs a second copy, which Docker limits, and works when logbook does not.
   But whoever may use Docker reads all tenants' lines there, as today.
6. **Who reads by default:** `admin` and `developer` in a tenant; operators only lines about the installation.
7. **Replacing known secret values in a function's output:** yes, in step 1, for values of at least 8 characters. The
   documentation must say that it is no protection against a function that prints them in another form.
8. **Compression:** zstd at level 1, decided on 2026-12-30. On log lines it made parts a little over half the size
   that LZ4 did, and higher levels were slower without making them smaller.

## Open questions

- **Levels** inside a function's own text, such as JSON with a `level`: later, when a function of ours needs it.
