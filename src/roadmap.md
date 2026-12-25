# Roadmap

One component is in active development at a time. Stages are ordered, not dated, and each gets
its own design before any code. A stage is not done until its component reports
[health, metrics, traces and usage](architecture/observability.md).

## Version 1: a small, working cloud

| Stage | Work | Done when | Built on |
|---|---|---|---|
| 1 | **Eventing**: finish pointsman | reload, metrics, clean shutdown, dead-letter limit and an image are released | |
| 2 | **Functions**, a thin slice | an event from pointsman runs one function on one machine, through the runtime interface, with no control plane or sign-in | Wasmtime |
| 3 | **IAM** | a user or service can sign in, and a request is allowed or refused by a written rule, including across tenants | Dex, Cedar |
| 4 | **Control plane and CLI** | a signed-in user deploys a function and sends it an event, and sees its usage and the platform's health in the CLI; an unauthorised one is refused | |
| 5 | **API gateway** | a function has a public address over TLS, protected by IAM, and the whole set installs with one command | rustls |

Before stage 3, resource names, API conventions and the permissions model are written down.
Every resource belongs to a [tenant](architecture/tenancy.md) from the start, because isolation and
private networks are built on that.

IAM is one service: it protects the platform, and users can use it for their own applications.

## After version 1

Each is useful on its own, and the order may change.

| Stage | Work | Done when | Built on |
|---|---|---|---|
| 6 | **User and control panels** | a user manages their resources and sees their usage, and an operator sees all of it, in a browser | |
| 7 | **Queue** | messages are sent, received and acknowledged, and survive a restart | |
| 8 | **Object storage** | existing S3 tools can store and fetch objects | |
| 9 | **NoSQL** | a user creates a key-value table that only permitted callers can use | an embedded store |
| 10 | **SQL** | a user creates a database on demand and connects to it | SQLite or PostgreSQL |

For NoSQL and SQL, the work is the service around an existing database engine, not a new engine.

## Not yet scheduled

| Work | Note |
|---|---|
| More runtimes | containers, then possibly microVMs ([ADR 4](adr/0004-pluggable-runtimes.md)) |
| Networking | private networks (VPC) that separate tenants, and rules for what may reach what |
| Several machines | functions keep running when one is lost |
| Kubernetes | as another place to run |
| Timer and relay | scheduled events, and database outbox rows as events |
