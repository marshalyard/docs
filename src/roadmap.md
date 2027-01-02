# Roadmap

One component is in active development at a time. Stages are ordered, not dated, and each gets
its own design before any code. A stage is not done until its component reports
[health, metrics, traces and usage](architecture/observability.md).

Technical details below are the intended direction. Each stage's design may change them.

## Overview

| Stage | Component | What it is | State |
|---|---|---|---|
| 1 | **pointsman** | event router | released |
| 2a | **roundhouse** | functions in WebAssembly | built, not tested on a Raspberry Pi |
| 2b | **roundhouse** | functions in containers | [designed](design/containers.md) and [tried out](design/containers.md#what-the-experiment-showed); an image runs as a function, with as many instances as its calls need and none when nobody calls; calls out are next; see the [order](#order-from-here) |
| 3 | **stationmaster** | identity and permissions | decides for every component that is built; people cannot sign in yet |
| 3b | **goodshed** | registry for the code of functions | built; roundhouse runs functions from it |
| 3c | **trainset** | the whole platform on one machine, with one command | built, and can be opened to other machines with TLS |
| 4 | **signalbox** and the `yard` CLI | control plane | functions, subscriptions, health and usage work; destinations outside, `import` and quotas still to come |
| 4b | **logbook** | logs of functions and components | built |
| 5 | **gatehouse** | API gateway | [designed](design/gatehouse.md); steps 1 to 7 and authorizers are built, which is its version 1; no full security review yet |
| | **security review** | every component, in depth | [planned](#security-review-of-every-component); only gatehouse's request handling has been looked at |
| | | **version 1: a small, working cloud** | |
| 6 | **yardmaster** | control panel in the browser, for operators and tenants | not designed |
| 6b | Terraform provider | the platform's resources as code | not designed |
| 6c | MCP server | AI assistants look after the platform | not designed |
| 7 | **siding** | queue | not designed |
| 8 | **depot** | object storage | not designed |
| 9 | **lockers** | key-value tables (NoSQL) | not designed |
| 10 | **ledger** | SQL databases on demand | not designed |
| 11 | **ticketoffice** | user pools: the users of the applications built on the platform | not designed |

## Order from here

Decided on 2026-12-28. Events, functions, permissions and the registry work, each set up by hand and changed in a
file. What is missing for version 1 is setting up, deploying, seeing and reaching them. Stage numbers stay as they
are, as other documents use them.

trainset, then **something real on it**, signalbox with `yard`, logbook, gatehouse, containers, and people who sign in: that is
version 1. yardmaster and the later stages follow. The [long-term plan](plan.md) has the steps of each, what depends on what, and
what has to be decided when.

**What changed then, and why:**

- **Containers move behind gatehouse.** They were to come first, as a second runtime tests the runtime interface. But
  signalbox only passes on a function's description and never sees that interface. Outlining containers before
  signalbox is built is enough to get the description right. Until then, WebAssembly functions can do everything the
  other stages need.
- **People move behind gatehouse.** Signing in happens in a browser, over TLS, at a fixed address, which gatehouse
  brings. Until then, accounts with keys do the same for `yard`. Nobody but the owner uses the platform before that.
- **signalbox moves up** as a result. It is what makes this a cloud and not four programs.

## Version 1

### Stage 1: pointsman, events

- **Built:** CloudEvents over HTTP, stored on disk before they are acknowledged, routed by
  attributes and delivered at least once, with retries and dead letters. Tenants with their own limits,
  signed deliveries and checked senders. Reload, metrics, traces,
  binaries and an image for `x86_64` and `aarch64`.
- **Known limits:** one machine, configuration replaced as a whole file, and nothing replays dead
  letters.
- **More:** [pointsman design](components/pointsman/design.md).

### Stage 2a: roundhouse, functions in WebAssembly

- **Done when:** an event from pointsman runs one function on one machine, through the runtime
  interface, without signalbox or sign-in.
- **How:** a function receives an HTTP request carrying a CloudEvent and answers with an HTTP
  response. WebAssembly components (`wasi:http` 0.2) run in Wasmtime, a fresh instance for each
  call, with limits on time, memory, concurrency and which hosts it may call.
- **First step:** a throwaway test on a Raspberry Pi, to measure start time and memory.
- **More:** [functions design](design/functions.md).

### Stage 2b: roundhouse, functions in containers

- **Done when:** an existing web application in a container image runs as a function without
  changes, stops when idle, and starts again on the next request without losing it.
- **How:** the same runtime interface and the same HTTP contract. roundhouse starts the container,
  keeps it warm, reuses it and stops it when idle. Requests wait in a bounded queue while it
  starts.
- **After gatehouse:** see the [order](#order-from-here). goodshed holds the images.
- A second runtime is the only real test of the runtime interface, which may change then.
- **To design:** what runs the containers (Docker, Podman or containerd). Access to a container
  engine usually means control of the whole machine, so this is a security decision too. Also how
  a container's outgoing traffic is limited to the allowed hosts.

### Before stage 4: shared conventions

Written down once, because every later component depends on them. Resource names and the permissions
model are in the [stationmaster design](design/stationmaster.md); [API conventions](architecture/api.md) and
versioning are written down too. Every resource belongs to a
[tenant](architecture/tenancy.md) from the start.

### Stage 3: stationmaster, identity and permissions

- **Done when:** a user or service can sign in, and a request is allowed or refused by a written
  rule, including across tenants.
- **How:** sign-in with OpenID Connect through Dex; rules evaluated by Cedar
  ([ADR 3](adr/0003-existing-security-components.md)). Users, service accounts, tenants and roles
  are its resources.
- Permissions work like AWS IAM: users, groups, roles, and policies that allow or deny.
- Components sign their own tokens and hold a copy of the policies, so they keep working when
  stationmaster is down. The connection that brings changes to them is built here, and stage 4
  reuses it.
- **More:** [stationmaster design](design/stationmaster.md).
- It protects the platform first. Accounts for the users of applications built on it come later.

### Stage 3b: goodshed, registry

- **Done when:** `docker push` stores an image, a WebAssembly function is pushed the same way, roundhouse
  runs that function by its digest, and another tenant can neither push nor pull it.
- **How:** the OCI distribution API, as in AWS's ECR. Files are kept under their digest on local disk, and
  uploads can continue after an interruption. The standard's own tests run in CI.
- Each tenant has a limit on space, and stationmaster decides who may push and pull.
- roundhouse keeps what it has fetched, so functions start while goodshed is down.
- **Built:** reading, pushing, deleting, cleaning up what nothing uses, permissions, limits on space, and roundhouse
  fetching functions from it, a config for a proxy with TLS, and a script for backups.
- `docker login` takes a signed token that is valid for an hour. Tenants never share files.
- **More:** [goodshed design](design/goodshed.md) and [ADR 12](adr/0012-own-registry.md).

### Stage 3c: trainset, the platform on one machine

- **Done when:** one command on a fresh Linux machine, such as an old laptop, a Raspberry Pi or a rented server,
  ends with a running platform: a pushed function answers an event, and it still does after a restart of the
  machine.
- **Why now:** four components work together already, and connecting them by hand takes many steps: a config each,
  keys, and telling stationmaster about every component. Each later component is then added to a setup that works,
  and is tested as part of it.
- **One file** says what this installation is like: which components, their addresses, folders and limits, and the
  first operator. Without the file, defaults that work are used. Any setting of a component can be set there
  too, so nothing is out of reach.
- **The same command again** changes only what is different. So it also updates to a newer tested set, and repairs.
- **Before it changes something, it can show what.** Another command removes the platform, and asks before it deletes
  data.
- **Safe from the start:** keys are made on the machine, everything it downloads is checked, and only this machine can
  reach the platform until someone opens it.
- It pins a [set of versions tested together](adr/0006-versions-and-releases.md), and holds the end-to-end tests.
- **How:** containers with Docker Compose ([ADR 13](adr/0013-trainset-uses-compose.md)). Backups of all components
  together, and TLS for other machines, come after the first working version.
- signalbox, gatehouse, logbook and yardmaster join it when they are built.
- **More:** [trainset design](design/trainset.md).

### Stage 4: signalbox, control plane

- **Done when:** an account, or later a person who signed in, deploys a function with `yard`, sends it an event, and
  sees its usage and the platform's health; an unauthorised user is refused.
- **How:** an API stores what should exist (functions, subscriptions, routes). A loop compares that
  with what is running and corrects the difference.
- Changes go to components **one resource at a time**, so one tenant's mistake cannot block
  another's. pointsman and roundhouse need a way to receive them.
- Components keep running on their last known configuration when signalbox is down.
- It also collects health and usage from every component.
- Components connect to signalbox and listen, and its state is kept in SQLite.
- **More:** [signalbox design](design/signalbox.md).

### Stage 4b: logbook, logs

- **Done when:** a developer runs `yard logs function/resize --follow` and sees what that function wrote,
  with the time and the trace, and cannot see another tenant's lines.
- **How:** roundhouse and the other components mark each line with its tenant, function, call and trace
  ID, and telegraph sends them, as it does traces. Calls never wait for a log: if logbook is down,
  lines are dropped and counted.
- logbook stores and searches them itself, in compressed blocks, with tenants, permissions through
  stationmaster, and the API that `yard` and yardmaster read from ([ADR 17](adr/0017-own-log-store.md)).
- Each tenant has a limit on size and age, so that one noisy function cannot fill the disk.
- stationmaster's record of changes stays separate, as it may never lose a line.
- Alarms come later, as events that a function can receive.
- **More:** [logbook design](design/logbook.md).

### Stage 5: gatehouse, API gateway

- **Done when:** a function has a public address over TLS, protected by stationmaster.
- **How:** a normal HTTP API from outside. gatehouse matches routes, checks identity, adds the event headers and calls
  roundhouse directly. It is ours, and Caddy ends TLS in front of it ([ADR 14](adr/0014-own-gateway-behind-caddy.md)).
- Limits for each client, route and tenant. Routes that answer later go through pointsman.
- **APIs from a document:** a tenant describes its API in OpenAPI 3.1. gatehouse makes the routes, checks requests
  against it, and refuses a document that it cannot enforce ([ADR 18](adr/0018-openapi-read-by-gatehouse.md)).
- **In small steps,** each usable alone. Steps 1 to 3 meet the goal above, and 4 to 7 complete it for version 1.
- **After version 1:** answers bit by bit, users of an application, a cache, WebSockets, events to the browser, API
  keys and static websites. TLS of its own is last, and may never come.
- **What it is for,** next to existing gateways: [strategy](design/gatehouse-strategy.md).
- **More:** [gatehouse design](design/gatehouse.md), decided on 2027-01-01.

### Security review of every component

- **Done when:** each part below has been reviewed by reading and by attacking it, every finding is fixed or written
  down with why it is accepted, and each fix has a test that tries to get around it.
- **When:** before version 1 is called done, and before anyone but the owner can reach the platform. It is repeated
  for what has changed at the later points in the [plan](plan.md#work-across-all-stages).
- **How:** one component at a time, each with its list of who can reach it, what they may do, and what they must not.
  The review is done by someone who did not write the code, or in a fresh session that only sees the code and the
  design. Inputs from strangers are fuzzed. A weakness is not written down in public before it is fixed.

| Part | Above all |
|---|---|
| **telegraph** | tokens and signatures, permission checks, what every server does with hostile requests |
| **stationmaster** | who may change permissions, tenants kept apart, revoked keys, the record of changes |
| **roundhouse** | a function that tries to leave its sandbox, reach the network or other tenants, or use up the machine |
| **pointsman** | forged and replayed events, where deliveries may be sent, limits per tenant |
| **goodshed** | access across tenants, digests, uploads that break off or never end, space |
| **signalbox** and `yard` | making what one may not, what a resource can hide in it, keys on the user's machine |
| **logbook** | reading another tenant's lines, forged lines, secrets in logs, space |
| **gatehouse** | request handling, paths, slow clients, authorizers, what is sent on to functions |
| **trainset** | the install script, file permissions, keys and backups, what is opened to other machines, the proxy |
| **Releases and dependencies** | CI permissions, who can publish, pinned and checked downloads, known weaknesses |
| **The whole** | one part taken over: what it can do to the others; one tenant's change, fault or load: whether the others notice |

## After version 1

Each is useful on its own, and the order may change.

### Stage 6: yardmaster, control panel

- **Done when:** a tenant manages its resources and an operator manages the installation, each in a
  browser, without the command line.
- **How:** one web application with two views. What someone sees depends on their permissions in
  stationmaster. It uses only the public APIs, so it can do nothing that `yard` cannot.

| | A tenant's view | The operator's view |
|---|---|---|
| Resources | its functions, subscriptions, routes, and later queues and storage | every tenant: make, limit and delete |
| People | its groups, roles, policies and accounts, and why something was refused | users and operators |
| What happened | its logs, traces, dead letters and changes | the health of each component and machine, and the installation's changes |
| Usage | its own | all tenants, side by side |

- **After version 1,** because it shows what signalbox, logbook and gatehouse know. Built earlier, it would have to ask
  each component in its own way, and be written twice.
- trainset installs it with the rest, so a new platform has it from the first start.
- An operator does not see inside a tenant without being in one of its groups, as in stationmaster.

### Stage 6b: Terraform provider

- **Done when:** `terraform apply` creates a tenant's functions, subscriptions, routes and permissions, a second run
  changes nothing, and `terraform destroy` removes them.
- **How:** a provider that uses only the public APIs, as `yard` does. It works with OpenTofu too.
- **To design:** it is written in Go, as HashiCorp's [framework](https://developer.hashicorp.com/terraform/plugin/framework)
  is, which is a new language here, in a repository of its own; and which resources have an API that can be read,
  changed and deleted, which a provider needs. Routes have one in signalbox.

### Stage 6c: MCP server

- **Done when:** an AI assistant can be asked why a function failed, and answers from its logs, and can deploy a fix
  after its user agrees.
- **How:** a [Model Context Protocol](https://modelcontextprotocol.io) server that offers what `yard` does as tools.
  It uses only the public APIs.
- **To design:** it signs in as an account of its own, so that stationmaster decides what an assistant may do;
  reading only by default, and nothing is deleted without a person agreeing; logs hold text from strangers, which an
  assistant must not take for instructions.

### Later stages

| Stage | Done when | How |
|---|---|---|
| 7. **siding**, queue | messages are sent, received and acknowledged, and survive a restart | consumers fetch messages, with a time limit to acknowledge each; reuses what pointsman's log taught us |
| 8. **depot**, object storage | existing S3 tools can store and fetch objects | a subset of the S3 API over local disks; goodshed can then keep its files here |
| 9. **lockers**, NoSQL | a user creates a key-value table that only permitted callers can use | an API with tenants, permissions and expiry around an embedded store |
| 10. **ledger**, SQL | a user creates a database on demand and connects to it | creates, isolates and backs up SQLite or PostgreSQL databases |

### Stage 11: ticketoffice, user pools

- **Done when:** someone signs up for an application that a tenant built on the platform, signs in, and calls a route of
  it that gatehouse refuses to anyone else.
- **Like** Amazon Cognito user pools. A tenant makes a pool, and the pool holds its application's users: sign-up,
  sign-in, resetting a password, and tokens that the application and gatehouse can check.
- **Not stationmaster.** stationmaster says who may run and manage the platform. These users never get into it, and a
  tenant has as many as its application has customers. AWS separates IAM and Cognito for the same reason.
- **How, as first thoughts:** an OpenID Connect provider for each pool, so that ordinary libraries work with it.
  gatehouse checks its tokens on the routes that ask for them.
- **After gatehouse,** as signing in happens in a browser, over TLS, at a fixed address.
- **To design:** what is built and what is reused, as a mistake here hands out other people's accounts
  ([ADR 3](adr/0003-existing-security-components.md)); how mail is sent for sign-up and password resets; and where the
  pools are kept.

Stages 7 to 10 are built in the order lockers, depot, siding, ledger, after functions can prove who they are to the platform
([why](plan.md#changes-to-the-order)). For lockers and ledger, the work is the service around an existing database engine, not a new
engine. First thoughts on each are in the [plan](plan.md#briefs). Where ticketoffice comes among them is not decided.

## Not yet scheduled

| Work | Thoughts |
|---|---|
| Replaying dead letters, **timetable**, **coupler**, alarms | [events](plan.md#replaying-dead-letters) |
| Functions that call the platform; secrets | [identity](plan.md#m9-it-remembers), [secrets](plan.md#secrets) |
| Language packages in roundhouse | [the third runtime](plan.md#language-packages) |
| Private networks, several machines, placing tenants, Kubernetes | [growing](plan.md#private-networks) |
