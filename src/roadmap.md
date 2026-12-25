# Roadmap

One component is in active development at a time. Stages are ordered, not dated, and each gets
its own design before any code.

## Version 1: a small, working cloud

| Stage | Work | Done when | Built on |
|---|---|---|---|
| 1 | **Eventing**: finish pointsman | reload, metrics, clean shutdown, dead-letter limit and an image are released | |
| 2 | **Functions**, a thin slice | an event from pointsman runs one function on one machine, with no control plane or sign-in | Wasmtime |
| 3 | **IAM** | a user or service can sign in, and a request is allowed or refused by a written rule | Dex, Cedar |
| 4 | **Control plane and CLI** | a signed-in user deploys a function and sends it an event; an unauthorised one is refused | |
| 5 | **API gateway** | a function has a public address over TLS, protected by IAM, and the whole set installs with one command | rustls |

Before stage 3, resource names, API conventions and the permissions model are written down.

IAM is one service: it protects the platform, and users can use it for their own applications.

## After version 1

Each is useful on its own, and the order may change.

| Stage | Work | Done when | Built on |
|---|---|---|---|
| 6 | **User and control panels** | a user manages their resources, and an operator the platform, in a browser | |
| 7 | **Queue** | messages are sent, received and acknowledged, and survive a restart | |
| 8 | **Object storage** | existing S3 tools can store and fetch objects | |
| 9 | **NoSQL** | a user creates a key-value table that only permitted callers can use | an embedded store |
| 10 | **SQL** | a user creates a database on demand and connects to it | SQLite or PostgreSQL |

For NoSQL and SQL, the work is the service around an existing database engine, not a new engine.

## Not yet scheduled

Running on several machines, Kubernetes as a place to run, scheduled events (timer) and database
outbox relaying (relay).
