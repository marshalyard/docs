# Long-term plan

The [roadmap](roadmap.md) says what each stage is and when it is done. This page says how to get there: the steps,
what depends on what, and what has to be decided when. The designs say how each thing works, and are linked instead of
repeated.

**Nothing here has a date or an estimated duration.** The further down, the less certain. Written on 2026-12-28;
correct it at each milestone.

## On one screen

| | Milestone | Shown by | Main work | Owner decides before it |
|---|---|---|---|---|
| M1 | **It runs** | one command on a fresh machine, then an event that a function answers | [trainset](#m1-it-runs) | done |
| M2 | **It is useful** | our own function has worked every day for a while | [a real function](#m2-it-is-useful) | which function |
| M3 | **It is a cloud** | from a `.wasm` file to a function that gets events, with one command | [signalbox and `yard`](#m3-it-is-a-cloud) | how secrets are named |
| M4 | **One can see inside** | `yard logs --follow` while it runs | [logbook](#m4-one-can-see-inside) | done |
| M5 | **It is reachable** | a browser calls a function at its own name, over TLS | [gatehouse](#m5-it-is-reachable) | a name on the internet, or not |
| M6 | **It runs anything** | an ordinary web application sleeps, wakes up and answers | [containers](#m6-it-runs-anything) | what may control containers |
| M7 | **Others can use it: version 1** | a second person signs in and sees only their tenant | [people](#m7-others-can-use-it) | Dex or not; where the key for secrets lives |
| M8 | **It has a face** | the same without a terminal | [yardmaster](#m8-it-has-a-face) | framework |
| M9 | **It remembers** | a function keeps something, and finds it at the next call | [functions with an identity, then storage](#m9-it-remembers) | the order of the four |
| M10 | **It grows** | a machine is switched off, and nothing stops | [several machines](#m10-it-grows) | whether it is wanted at all |

```
 trainset -----> real function
    |                 |  (shows what is missing)
    v                 v
 signalbox + yard ----+----> timetable
    |        |
    |        +--> logbook ------------+
    |                                 |
    +--> gatehouse --> people --------+--> yardmaster
    |                    ^            |
    +--> containers      '-- secrets encrypted
    |        |
    |        +--> language packages
    |
    +--> functions with an identity --> lockers, depot, siding, ledger
    |
    +--> private networks --> several machines --> placing tenants, Kubernetes
```

An arrow leads to what needs it. What has no arrow between it can be built in either order. gatehouse needs signalbox only for
managing routes with `yard`.

**The order was changed on 2026-12-28** as a result of writing this down. The main ones are here, all of them
with their reasons [below](#changes-to-the-order):

1. trainset's backup and update come **before** the platform holds anything of value.
2. Functions that can prove who they are to the platform become a stage of their own. Without it, no function can use
   storage or a queue.
3. After version 1, storage comes before the queue: lockers, depot, siding, ledger.

## How the work is done

- **A step is one pull request** in one repository, with its entry in these docs. Steps that need a new telegraph wait
  for its release.
- **What limits the speed** is one owner who reads and approves, and one small computer that carries two Rust builds
  at a time. So at most two components are built at once, while designs and documents are written beside them.
- **Good pairs:** two components that share no unreleased telegraph change. **Bad pairs:** two changes of telegraph,
  or a component and the trainset test that waits for its release.
- **A design is ready when its stage begins,** not much earlier: it should use what the stage before taught.
- **trainset's end-to-end test grows with each milestone.** The demo in the table becomes a test there, so it stays
  true.

Each stage is finished only when these are too, for every new component:

| | |
|---|---|
| Runs alone | its own config file, an example, `check`, an image and binaries for x86_64 and ARM |
| Seen | health, metrics, traces and usage as in [observability](architecture/observability.md) |
| Kept | trainset backs it up and restores it, tested with data in it |
| Updated | starts with data written by the release before; tested, not assumed |
| Safe | names its threats; tests that try to get around each rule; tenants cannot see each other |
| Measured | memory at rest and one number that matters, written into its design |
| Ruled | follows the [API conventions](architecture/api.md) |

## M1: It runs

[trainset design](design/trainset.md). Needed first: an empty start of pointsman and roundhouse, which is released.

| Step | Repository |
|---|---|
| 1. `up` and `plan`, with the end-to-end test | trainset |
| 2. `install.sh`, installing Docker, releases | trainset |
| 3. `status`, `down`, `remove` | trainset |
| 4. The page that leads to the first function | docs |
| 5. Backup and restore | trainset |
| 6. `update` | trainset |
| 7. `open`, with Caddy | trainset |

- **Parallel:** 4 beside 2 and 3. Also what [signalbox](design/signalbox.md#what-the-components-need) needs from the
  components, since that is a different set of repositories.
- **Risks:** Docker differs between distributions; memory on a small machine. Both are measured in step 1 and 2.
- **Proven by:** the end-to-end test on fresh x86_64 and ARM machines, and by hand on a real one that is restarted,
  put to sleep and moved.

## M2: It is useful

The first **stop**. One function that is worth having every day, on the owner's machine, left alone for a while.

- **Pick one that fits what exists:** it is started by an event, calls one or two HTTP APIs, and keeps nothing. A
  function has no memory between calls until M9; what it must remember has to live in the API that it calls.
- **If it has to run on a schedule,** a timer of the machine that sends the event is enough until timetable exists.
- **If it has to be called from the internet,** gatehouse's steps 1 to 3 move before signalbox. They work from a file.

| Step | Repository |
|---|---|
| 1. The function, and what was awkward, written down as a list | its own |
| 2. The worst things on that list | wherever they are |
| 3. Replaying dead letters, as soon as one event was lost ([brief](#replaying-dead-letters)) | pointsman |

- **Risk:** skipping this, because building is more fun. Everything after it is guided by guesses if it is skipped.
- **Proven by:** it kept running unattended, through an update and a restored backup.

## M3: It is a cloud

[signalbox design](design/signalbox.md), with its [delivery order](design/signalbox.md#delivery-order). The largest
stage of version 1.

| Step | Repository |
|---|---|
| 1. "Working on it", reports with health and usage, known names | telegraph |
| 2. Policies for signalbox, new actions | stationmaster |
| 3. Loading one function at a time, a fixed limit on memory | roundhouse |
| 4. API, storage and access; `yard apply`, `get`, `delete` | signalbox |
| 5. Functions as items | roundhouse |
| 6. `yard` pushes code | signalbox |
| 7. Starting from a saved copy, waiting for the first list, removing in one step | pointsman |
| 8. Subscriptions and their order | signalbox |
| 9. Destinations outside, `yard import` | signalbox |
| 10. signalbox in the set, and moving over | trainset |
| 11. Health, usage, quotas, `yard status` | signalbox |
| 12. Backup, restore and `accept` | signalbox, then trainset |

- **Parallel:** 1 and 3; then 2 beside 3; 7 beside 4 to 6. Step 8 needs 5 and 7.
- **Decision: how a secret is named.** Today `${NAME}` in a function's `env` is filled in by roundhouse from its own
  environment. In signalbox, only that name would be known, and `yard import` cannot translate it. Decided: signalbox
  keeps **the name**, and the value stays on the machine, as now. Then no secret enters its database in version 1, and
  storing encrypted values can wait for M7.
- **Risks:** pointsman losing or repeating events while it moves over (step 7 is the most delicate change in this
  plan); a protocol that has to stay compatible with released components.
- **Proven by:** the function of M2 moves over without losing an event. A tenant whose changes are all refused delays
  nobody.
- **Stop here** and manage the function of M2 with `yard` only.

## M4: One can see inside

Goal: [roadmap](roadmap.md#stage-4b-logbook-logs). The [design](design/logbook.md) is decided.

| Step | Repository |
|---|---|
| 1. Lines with tenant, function, call and trace, sent without ever waiting | telegraph |
| 2. What a function writes, marked and sent | roundhouse |
| 3. Taking lines in, limits for each tenant, the store | logbook |
| 4. Reading, with permissions; `yard logs` and `--follow` | logbook, signalbox |
| 5. The other components send theirs; logbook in the set | each, trainset |

- **Parallel:** 1 and 2 beside the last steps of M3, as they work without a store.
- **Risks:** the store's memory on a small machine; secrets that a function prints.
- **Proven by:** another tenant sees nothing, a flood of lines slows no call, and lost lines are counted.
- **Then:** alarms are a small addition ([brief](#alarms)).

## M5: It is reachable

[gatehouse design](design/gatehouse.md), with its [delivery order](design/gatehouse.md#delivery-order).

| Step | Repository |
|---|---|
| 1. Marking its own answers | roundhouse |
| 2. A public route | gatehouse |
| 3. Signing for routes, `access: stationmaster`, tenants | stationmaster, gatehouse |
| 4. Rates, `cors`, `/hosts` | gatehouse |
| 5. Caddy in front, end to end | trainset |
| 6. APIs from an OpenAPI document: routes, access, parameters | gatehouse |
| 7. JSON bodies checked by their schema | gatehouse |
| 8. `Route`, `Host` and `Api` as resources | signalbox, gatehouse |
| 9. Answer later | telegraph, gatehouse |

- **M5 is reached after 5;** 6 to 9 make it complete for version 1. What follows after version 1 is in the
  [design](design/gatehouse.md#delivery-order).
- **Parallel:** 2 to 4 beside M4. Only step 8 needs signalbox. Step 5 builds on [trainset's `open`](#m1-it-runs).
- **Decision:** a machine at home has to be reached from the internet by an open port, or by a server outside that
  passes traffic on. Or it is not reached at all, and M5 is shown inside a private network.
- **Risk:** this is the first part that strangers can talk to. A [security review](#work-across-all-stages) comes
  before it is opened.
- **Risk:** the checker for schemas takes longer than it is worth. A library is the [way
  back](adr/0018-openapi-read-by-gatehouse.md).
- **Proven by:** a browser, a slow client, a flood, requests made to confuse a proxy, and the official tests for JSON Schema.

## M6: It runs anything

Goal: [roadmap](roadmap.md#stage-2b-roundhouse-functions-in-containers). Its fields are
[outlined](design/functions.md#what-a-container-function-says); the engine and its security need a design.

| Step | Repository |
|---|---|
| 1. A throwaway test: starting, stopping and memory, with the two best engines | none |
| 2. The runtime behind the interface: start, wait until ready, call, stop | roundhouse |
| 3. Keeping warm, several calls at once, stopping when idle, a bounded queue | roundhouse |
| 4. Outgoing traffic only to the allowed hosts | roundhouse |
| 5. Images from goodshed, in the name of the function | roundhouse |
| 6. The engine in the set | trainset |

- **Decision:** what may control containers. Whoever controls Docker
  [controls the machine](https://docs.docker.com/engine/security/), and roundhouse is what runs code of others.
  Decided: roundhouse never gets Docker's socket; a small separate helper, turntable, does.
- **Risk:** step 4 is hard. An application in a container does not ask roundhouse before it opens a connection.
- **Proven by:** an application that was not written for the platform, and functions that try to break out.

## M7: Others can use it

Goal: [roadmap](roadmap.md#stage-3-stationmaster-identity-and-permissions), the rest of stage 3.

| Step | Repository |
|---|---|
| 1. Measure Dex on a small machine; decide its store | none |
| 2. Signing in, a person's token, users and groups | stationmaster |
| 3. `yard login` | signalbox |
| 4. Assuming a role | stationmaster |
| 5. Dex in the set | trainset |
| 6. Secret values kept encrypted ([brief](#secrets)) | signalbox, roundhouse |
| 7. Review of everything that tenants share | all |

- **Parallel:** 6 beside 2 to 5. All of M7 beside M6.
- **Decision:** a second person means that their data and secrets are in our care. If nobody else will use it, 1 to 5
  can wait until yardmaster, which needs them for its own sign-in.
- **Proven by:** two people in two tenants who try to see each other's functions, logs, events and code.
- **Version 1 is done here. Stop** and use it before starting anything new. Go through the list of M2 again.

## M8: It has a face

Goal: [roadmap](roadmap.md#stage-6-yardmaster-control-panel).

| Step | Repository |
|---|---|
| 1. A drawing of the five most used pages, tried with the owner | docs |
| 2. Signing in, and keeping the session safe in a browser | yardmaster |
| 3. Reading only: functions, health, logs | yardmaster |
| 4. Changing: apply, delete, with `If-Match` | yardmaster, stationmaster |
| 5. People, policies, and "why was I refused" | yardmaster |
| 6. The operator's view: tenants, components, usage | yardmaster |

- **Decision:** the framework. Three to compare: pages made on the server with
  [htmx](https://github.com/bigskysoftware/htmx), [Svelte](https://github.com/sveltejs/svelte) (MIT), and
  [Leptos](https://github.com/leptos-rs/leptos) (MIT, Rust; still before 1.0). Pages made on the server fit "it can do
  nothing that `yard` cannot" best, and keep tokens out of the browser.
- **Risk:** it finds gaps in every API. Those are fixed in the APIs, never by a way around them.

## M9: It remembers

First the stage that is missing today, then four services in an order that is still open.

**Functions with an identity.** A function that wants to use storage has to prove who it is, and must not hold a key
that could leak. Planned as the [last step of stationmaster](design/stationmaster.md#delivery-order).

| Step | Repository |
|---|---|
| 1. A design: roundhouse adds the token to calls that the function makes to the platform, so that the function never sees one | docs |
| 2. Policies for functions: "`resize` may read this table" | stationmaster |
| 3. Signing outgoing calls, only to components that were named | roundhouse |

- **Risk:** a function may already [read its tenant's code](design/goodshed.md#who-may-do-what) once it can call the
  platform. The design has to settle that.
- Useful at once, before any storage: a function can send events to pointsman, so functions can start each other.

Then [lockers](#lockers-key-value-tables), [depot](#depot-object-storage), [siding](#siding-a-queue) and
[ledger](#ledger-sql-on-demand), one at a time. Each follows the same steps: design with a comparison, API alone,
tenants and policies, limits and usage, a resource in signalbox, backup and the set, a page in yardmaster. **Stop
after each** and use it in a real function.

## M10: It grows

Several machines, private networks, placing tenants, Kubernetes. See the [briefs](#several-machines). None is needed
for a useful platform on one machine, and each makes everything before it harder. Start only for a reason that has
been felt: work that does not fit on one machine, or one that failed.

## Changes to the order

Decided on 2026-12-28, except where it says "if".

| Before | Now | Why |
|---|---|---|
| the platform is used after trainset's step 3; backup is step 4 | backup and update first, then real use | the first update is the likeliest moment to lose something, and real use brings updates |
| "functions that call the platform" is a last step of stationmaster, without a stage | a stage of its own, before any storage | siding, depot, lockers and ledger are for functions. None can be used by one without it |
| siding, depot, lockers, ledger | lockers, depot, siding, ledger | a function cannot keep anything today, so state is the largest gap. pointsman already stores, retries and limits deliveries, so a queue adds the least |
| timetable is not scheduled | a small stage right after signalbox, if the function of M2 runs on a schedule | many useful functions run "every morning", and it needs only signalbox and pointsman |
| gatehouse after logbook | leave it, but swap if the function of M2 needs the internet | gatehouse works from a file, so nothing forces the order |

## Briefs

These are **thoughts, not designs**. Licences and builds for ARM were looked up on 2026-12-28 in each project's own
repository. Each gets a design with measurements before anything is chosen.

### lockers: key-value tables

- **Like** DynamoDB, in small.
- **Idea:** tables of items with a key and an optional sort key; read, write, delete, list a range, write only if
  unchanged, and expiry. Permissions for each table. No secondary indexes at first.
- **Build** the service, **reuse** the engine:

| Engine | Licence | |
|---|---|---|
| [SQLite](https://www.sqlite.org/whentouse.html) | public domain | known here already; one file for each tenant; one writer at a time |
| [redb](https://github.com/cberner/redb) | MIT or Apache-2.0 | Rust, transactions, one file; built like LMDB, so better for reading |
| [fjall](https://github.com/fjall-rs/fjall) | MIT or Apache-2.0 | Rust, built for many writes, compresses |

- **Leaning** to SQLite, since goodshed and stationmaster have shown how to run and back it up. The others only if it
  is measured as too slow.
- **Open:** does it speak DynamoDB's API, for its tools, or a smaller one of ours? Do changes become events, which
  would make functions react to data?

### depot: object storage

- **Like** S3.
- **Idea:** a subset of S3's API, so that existing tools work: put, get, list, delete, uploads in parts, signed
  addresses. An event for each new object.
- **MinIO is no longer an option:** its repository says that it is
  [no longer maintained](https://github.com/minio/minio).

| | Licence | |
|---|---|---|
| Build on [s3s](https://github.com/s3s-project/s3s), a Rust library for S3's protocol | Apache-2.0 | calls itself experimental; the protocol is the hard part, and goodshed's way of keeping files fits |
| [Garage](https://garagehq.deuxfleurs.fr/documentation/reference-manual/s3-compatibility/) behind our permissions | AGPL-3.0 | made for small machines at several places; no versioning |
| [RustFS](https://github.com/rustfs/rustfs) behind our permissions | Apache-2.0 | version 1.x is recent; far more than one machine needs |

- **Leaning** to build with s3s: keeping files is learnt already, and permissions stay in one place.
- **Open:** S3 signs requests with a shared secret, and our components with keys. How do ordinary S3 tools sign in?
  Does goodshed move onto it, or is that a dependency without a benefit on one machine?

### siding: a queue

- **Like** SQS.
- **Idea:** send, receive, acknowledge. What is not acknowledged in time
  [appears again](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html).
  For work that a consumer fetches at its own speed, while pointsman sends.
- **Candidates:** pointsman's log as a library with a state for each message; a table in SQLite;
  [NATS](https://github.com/nats-io/nats-server) (Apache-2.0, builds for ARM) behind our API.
- **Leaning** to SQLite first: messages are acknowledged in any order, which a log is bad at.
- **Open:** is it needed at all, once a subscription has its own retries and limits? Look for a use that pointsman
  cannot serve before building it.

### ledger: SQL on demand

- **Like** RDS, or Aurora Serverless if it sleeps.
- **Idea:** "give me a database": create, credentials, limits, backups, delete.

| | Licence | |
|---|---|---|
| [PostgreSQL](https://www.postgresql.org/about/licence/), one server, a database and a role for each | PostgreSQL | what applications expect; one server is shared by all tenants |
| PostgreSQL in a container for each tenant | PostgreSQL | well separated; memory for each; needs M6 |
| SQLite over HTTP, or [Turso](https://github.com/tursodatabase/turso) | public domain; MIT | tiny and can sleep; applications need another driver |

- **Leaning** to PostgreSQL in a container for each tenant. The protocol is not HTTP, so gatehouse and tokens do not
  help: access is the hard question.
- **Open:** how a WebAssembly function reaches it, as it can only send HTTP requests today.

### Replaying dead letters

- **Like** the redrive of SQS. **Idea:** `yard replay <subscription>` sends dead letters again, all or by time; each
  keeps its ID.
- **Build**, in pointsman. **Open:** what becomes of one that fails again, and doing it while pointsman runs.

### timetable

- **Like** EventBridge Scheduler. **Idea:** a resource with a time pattern and an event; pointsman receives the event
  at that time.
- **Build:** small. Either a component of its own, or a part of signalbox, which knows the resources. The rule that
  events go on while signalbox is down speaks for its own.
- **Open:** time zones and summer time; what was missed while the machine slept: once, each, or not at all.

### coupler

- **Like** DynamoDB Streams, or Debezium. **Idea:** an application writes a row in the same transaction as its data,
  and coupler makes it an event.
- **Candidates:** read an outbox table regularly (simple, any database); PostgreSQL's logical replication;
  [Debezium](https://github.com/debezium/debezium) (Apache-2.0, Java, heavy for one machine). **Leaning** to the
  first. After ledger, or for someone's existing database.

### Alarms

- **Like** CloudWatch Alarms. **Idea:** a rule over logs, metrics or usage sends an event, and a function decides whom
  to tell.
- **Open:** who watches the platform itself. If pointsman is down, an event about it goes nowhere, so at least one
  check has to come from outside.

### Usage

- Counted by each component and collected by signalbox ([design](design/signalbox.md#health-and-usage)). Later: shown
  in yardmaster, limits for each tenant on everything counted, how long it is kept. **Not** billing.

### Secrets

- **Like** Secrets Manager. **Idea:** a `Secret` is written once and never read back. A function's description names
  it, and only roundhouse gets the value.

| | Licence | |
|---|---|---|
| Encrypted in signalbox's database, the key in a file that is not in the backup | | little to run; whoever has the machine has the key |
| [age](https://github.com/FiloSottile/age) as the format | BSD-3-Clause | the same, with a format that others know |
| [OpenBao](https://github.com/openbao/openbao) | MPL-2.0 | made for this; one more server that must be unlocked after each restart |

- **Leaning** to the first. **Open:** where the key lives, and changing it.

### Language packages

- **Like** a Lambda function uploaded as source. The third runtime of [ADR 4](adr/0004-pluggable-runtimes.md), after
  M6.
- **Candidates:** [buildpacks](https://github.com/buildpacks/pack) (Apache-2.0, ARM) make an image from source, so
  nothing new has to run; a ready image for each language with the code added; WebAssembly from other languages, such
  as with [componentize-py](https://github.com/bytecodealliance/componentize-py).
- **Leaning** to buildpacks, run by `yard` on the developer's machine. Building on the platform means running
  untrusted builds.
- **MicroVMs** ([Firecracker](https://github.com/firecracker-microvm/firecracker), Apache-2.0, ARM) separate better
  than containers, but need KVM, which not every rented server offers.

### Private networks

- **Like** a VPC with security groups. **Idea:** first between functions and what they may reach; a tenant's
  containers and databases see each other, and nobody else.
- **On one machine:** a [Docker network](https://docs.docker.com/engine/network/drivers/bridge/) for each tenant, and
  rules for what leaves it. **Across machines:** WireGuard, or [Nebula](https://github.com/slackhq/nebula) (MIT, ARM),
  whose groups in certificates resemble security groups.
- WebAssembly functions need none of it: they have no network but `allow_http`. So it starts to matter with M6 and
  ledger.

### Several machines

- **Idea, in three sizes:** a second machine that only runs functions; then a scheduler in signalbox that places them;
  then a copy of the state, so that any machine may fail. The first is useful, and the last is a different kind of
  project.
- **What helps already:** components connect to signalbox and stationmaster by themselves, and code is fetched by
  digest.
- **What stands in the way:** pointsman, goodshed, signalbox and stationmaster each keep state on one disk.
- **Open:** is a warm copy with a restore by hand enough? It costs a small part of real replication.

### Placing tenants

- [ADR 11](adr/0011-shared-pointsman.md) keeps this open. A tenant gets its own pointsman when it disturbs others in
  spite of limits. Needs the first size of several machines, or several pointsmen on one.

### Kubernetes

- **Another place to run**, not a goal of its own. The images work there today. What is missing is a chart that does
  what trainset does.
- **Leaning** to wait until someone asks. Tested with [k3s](https://github.com/k3s-io/k3s) (Apache-2.0, ARM).

## Work across all stages

| Work | When |
|---|---|
| **A Raspberry Pi**, overdue since stage 2a | with M1: someone who has one runs the end-to-end test. Tests on ARM servers say nothing about its memory and SD card |
| **[Security review](roadmap.md#security-review-of-every-component)** of every component and of the whole, by reading and by attacking | before M5 is opened and version 1 is done, before M7, and before M10 |
| **Updates:** each release starts with the data of the one before | from M1, in trainset's test |
| **Old and new together:** telegraph's protocol between releases | from M3, for the last released version |
| **Backup and restore** of each new component | part of its stage, never after it |
| **Performance:** events a second, time to start a function, memory at rest, on the same machine each time | at M1, M3, M6; written down, so that a loss is seen |
| **Dependencies and licences** | each week, as `cargo deny` runs already |
| **Signed releases** | before others install it, at M7 at the latest |
| **The docs** followed from the start by someone new | at M1, M3 and version 1 |

## What we do not do

- **Match AWS.** Each service does the few things that a small installation needs.
- **Write our own** database engine, cryptography, TLS, container runtime or consensus.
- **Bill** anyone, or host the platform for others.
- **Promise that nothing is ever lost** on one disk. Backups are the answer until M10, if ever.
- **Start a stage because it is interesting** while the one before is not in use.

## Decisions for the owner

| Decide | Before | Proposed or decided |
|---|---|---|
| Backup and update before real use | M2 | **decided:** yes |
| Which function is the real one | M2 | one that calls one or two APIs and keeps nothing |
| How secrets are named in signalbox | M3, step 9 | **decided:** the name in signalbox, the value on the machine |
| timetable after signalbox | the end of M3 | **decided:** yes, if the real function runs on a schedule |
| How a machine at home is reached, or whether | M5, step 5 | inside a private network first |
| What may control containers | M6, step 2 | **decided:** not roundhouse itself, but a helper named turntable |
| Whether other people will use it | M7 | if not, move people next to yardmaster |
| Functions with an identity as a stage | M9 | **decided:** yes, first |
| The order of storage and queue | M9 | **decided:** lockers, depot, siding, ledger |
| Several machines | after M9 | only for a reason that was felt |
