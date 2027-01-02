# trainset changes

What changed in trainset and why, newest first.

## 2027-01-02: nothing restarts because of an order

trainset restarts a component when its settings or its container differ, and it compared them as text. The same things
in another order then looked like a change. With 0.21.0 this restarted components that had not changed. Names are now
sorted before they are compared. **The first update to this version restarts every component once,** as the old
comparison was made without that. [Pull request](https://github.com/marshalyard/trainset/pull/27)

## 2027-01-02: functions behind gVisor, where it is installed

With `components.turntable.config.engine.runtime: runsc`, functions in containers talk to [gVisor](https://gvisor.dev/) and not to
the machine's kernel. The [README](https://github.com/marshalyard/trainset#functions-in-containers) says how to install it. runc stays the
default, as [step 7](../design/containers.md#what-is-open) is not decided. trainset installs turntable 0.3.1.
[Pull request](https://github.com/marshalyard/trainset/pull/26)

## 2027-01-02: functions in containers, if you ask for them

`components.turntable.enabled: true` sets up [turntable](turntable.md) and its gate. Then an image that was pushed with
`docker push` can be a function. This ends step 6 of [containers](../design/containers.md#delivery-order).

- **It is off by default,** and each `up` says why: a mistake in the kernel is enough to get out of a container, so this is only for
  code that you trust.
- **Only turntable gets Docker,** and it has no network. [How they are set up](../design/trainset.md#functions-in-containers).
- **The update changes WebAssembly functions too:** they [call only the public internet](roundhouse.md) now. If one calls
  something in your network, name that in `components.roundhouse.config.server.allow_internal` before you update.

trainset installs roundhouse 0.21.0, signalbox 0.16.0 and, if enabled, turntable 0.3.0.
[Pull request](https://github.com/marshalyard/trainset/pull/25)

## 2027-01-02: webhooks are answered at once

gatehouse now hands requests over to pointsman, for routes with `event` in place of `to`. So a webhook gets its answer at once, and a
[function gets the event](../design/gatehouse.md#requests-that-are-answered-later) as soon as it can, also if it is down for a
while. pointsman takes events up to 1 MiB, as a request can be larger than an event was so far. This ends step 7 of the [delivery
order](../design/gatehouse.md#delivery-order), and with it gatehouse's version 1. trainset installs pointsman 0.13.0, signalbox
0.15.0 and gatehouse 0.9.1. [Pull request](https://github.com/marshalyard/trainset/pull/24)

## 2027-01-02: routes are declared with yard

gatehouse now takes hosts, routes and APIs from [signalbox](../design/gatehouse.md#managed-by-signalbox), unless
`trainset.yaml` has `hosts` or `tenants` for it, which stay in use with a warning. So a tenant puts an API online with
`yard apply`, as it does a function, and nobody else notices, even if it is wrong. This ends step 6 of the [delivery
order](../design/gatehouse.md#delivery-order). trainset installs signalbox 0.14.0 and gatehouse 0.8.2. The update
restarts gatehouse once. [Pull request](https://github.com/marshalyard/trainset/pull/23)

## 2027-01-01: one tenant's API does not interrupt the others

Each change of a route or an API document restarted gatehouse, and for a moment nobody was served. Now it [reads them
again while it runs](../design/trainset.md#changing-something). trainset installs gatehouse 0.7.0, which also checks
[JSON bodies](gatehouse.md). The update to this version restarts gatehouse once.
[Pull request](https://github.com/marshalyard/trainset/pull/22)

## 2027-01-01: APIs from a document

trainset installs gatehouse 0.5.1, which makes the routes of an API from an [OpenAPI
document](../design/gatehouse.md#apis-from-an-openapi-document). `spec` in `trainset.yaml` names a file of the machine.
gatehouse gets a copy, as its container sees nothing else of the machine, and the next `up` restarts it when the file has
changed. [Pull request](https://github.com/marshalyard/trainset/pull/21)

## 2027-01-01: gatehouse with authorizers

trainset installs gatehouse 0.4.0, in which a [function can decide who may call a route](gatehouse.md).
[Pull request](https://github.com/marshalyard/trainset/pull/20)

## 2027-01-01: the API gateway is part of the platform

trainset installs gatehouse, and `open` can put it behind the proxy, so a browser reaches a function over TLS at its
own name. It is opened only when named. Trying it with the real Docker found that settings of gatehouse and of the proxy
could not be checked while they ran, because the check asked for the same fixed address. The stand-in Docker of the
tests knows about that now. [Pull request](https://github.com/marshalyard/trainset/pull/19)

## 2027-01-01: the platform can be opened to other machines

`open` starts Caddy in front of goodshed and pointsman, and stationmaster if named, with TLS: certificates of its own,
from Let's Encrypt, or from elsewhere. Only the paths that others need get through. Trying it with the real Docker
showed that `up` waited for the proxy to connect to stationmaster, which it never does.
[Pull request](https://github.com/marshalyard/trainset/pull/18)

## 2026-12-31: fewer lines are lost at the start

The set has the releases that keep their lines until logbook knows them. [Pull request](https://github.com/marshalyard/trainset/pull/17)

## 2026-12-31: every component's lines are kept

trainset tells each component where logbook is, so what they say can be searched too. [Pull request](https://github.com/marshalyard/trainset/pull/16)

## 2026-12-30: Lines can be deleted

The set moves to logbook 0.7.0 and signalbox 0.10.0, so `yard logs delete` removes the lines of a function. The
end-to-end test deletes one and checks that it is gone. [Pull request](https://github.com/marshalyard/trainset/pull/15)

## 2026-12-30: yard status shows logbook

The set moves to signalbox 0.9.0, and signalbox is told where logbook is, so that it can ask how it is.
[Pull request](https://github.com/marshalyard/trainset/pull/14)

## 2026-12-30: Logs

Step 6 of the [logbook design](../design/logbook.md#delivery-order) ends with logbook in the set, as it now limits what
a flood can fill. roundhouse sends it what functions print, and `yard logs` reads it. Backups leave the lines out unless
`backup: { logs: true }`. The set moves to stationmaster 0.7.0, signalbox 0.8.0, roundhouse 0.16.0 and pointsman
0.11.1. The end-to-end test reads the line of a failed call, and checks that it is gone after its tenant is deleted.
[Pull request](https://github.com/marshalyard/trainset/pull/13)

## 2026-12-30: A tenant can be deleted

The last step of [deleting a tenant](../design/tenant-deletion.md#delivery-order): the set moves to stationmaster 0.5.0,
goodshed 0.7.0, signalbox 0.6.0 and pointsman 0.11.0, and the end-to-end test deletes a tenant that has a function, a
subscription and waiting events. `update` makes a backup first, as before; the older stationmaster cannot open the
database that the new one has written. [Pull request](https://github.com/marshalyard/trainset/pull/12)

## 2026-12-29: `yard status` and `yard usage`

The last step of the [health and usage design](../design/health-usage.md): a set with signalbox 0.5.0, roundhouse 0.14.0
and pointsman 0.10.0. The end-to-end test checks that every component is ready and that a call and an event are counted,
also the first of these after an update. [Pull request](https://github.com/marshalyard/trainset/pull/11)

## 2026-12-29: Room for more connections

Running trainset on a laptop showed pointsman warning that it serves at most 480 connections, as Docker gives a
container 1024 open files. trainset now gives each component 65536. The update restarts every component once.

[A first function](../first-function.md) also says what to do without `rustup`, or without `sudo`.
[Pull request](https://github.com/marshalyard/trainset/pull/10)

## 2026-12-29: trainset update

`sudo trainset update` gets the newest trainset and brings the platform to its set. It backs up first, so that there is
a way back before the platform holds anything of value.

- The backup holds everything. The [design](../design/trainset.md) had it leave out goodshed's files, but it could not
  have been restored then, so the design is changed.
- With nothing to change, nothing is backed up or restarted.
- The end-to-end test updates an installation of v0.5.0 with a function in it.
  [Pull request](https://github.com/marshalyard/trainset/pull/9)

## 2026-12-29: The first function is declared with yard

The page [A first function](../first-function.md) declares the function and its subscription with `yard`, which pushes
the code too. It no longer pushes with ORAS or edits `trainset.yaml`, and nothing is restarted.

- The page names the version of `yard`, and the end-to-end test fails if it is not the one trainset installs.
  [Pull request](https://github.com/marshalyard/trainset/pull/8)

## 2026-12-29: Subscriptions declared with yard reach functions

trainset installs signalbox 0.3.0 and pointsman 0.8.0, and tells pointsman to take its destinations from
[signalbox](../design/signalbox.md). A function and the events it gets can now both be declared with `yard`, on a
platform whose `trainset.yaml` names neither.

- What someone wrote stays in use. With `destinations`, `routes` or `tenants` for pointsman in `trainset.yaml`, it is
  not told of signalbox, and `up` says that the subscriptions of `yard` do not deliver.
- A new platform answers an event that matches nothing with `422`, as before, until a subscription matches it.
  [Pull request](https://github.com/marshalyard/trainset/pull/7)

## 2026-12-29: `yard` pushes the code

trainset installs signalbox 0.2.0, so one `yard apply` takes a function from its `.wasm` file to running, without a
separate push to goodshed. [Pull request](https://github.com/marshalyard/trainset/pull/6)

## 2026-12-29: signalbox is installed

trainset installs [signalbox](signalbox.md) and connects roundhouse to it, so that a function can be declared with
`yard`. It also moves to stationmaster 0.4.1, roundhouse 0.12.0 and pointsman 0.7.1.

An installation whose `trainset.yaml` writes functions for roundhouse keeps running those, and none from `yard`, as
roundhouse takes them from one place. Upgrading an installation with data in it has still not been tried.
[Pull request](https://github.com/marshalyard/trainset/pull/5)

## 2026-12-28: Backup and restore

`trainset backup` stops the components for a moment and copies what they store into one file. `trainset restore <file>`
brings it back where there is no data yet, such as on a new machine. The newest 5 backups are kept.

The file holds private keys, is not encrypted and is on the same disk, so copy it somewhere safe.
[Pull request](https://github.com/marshalyard/trainset/pull/3)

## 2026-12-28: Newer components

trainset now installs stationmaster 0.4.0, goodshed 0.6.1, roundhouse 0.11.0 and pointsman 0.7.0.

An existing installation gets them when the installer runs again. That has not been tested with data in it, and there
is no backup yet. [Pull request](https://github.com/marshalyard/trainset/pull/4)

## 2026-12-28: Installed with one command

```sh
curl -fsSL https://github.com/marshalyard/trainset/releases/latest/download/install.sh | sh
```

This works on a fresh machine, for x86_64 and ARM, and [a first function](../first-function.md) is a few commands away.

- **Docker** is installed if it is missing and you say yes, on Arch, Debian, Ubuntu and Fedora. You see the commands
  first. Nobody is added to the group `docker`.
- **`status`** shows version, space and health of each component, **`down`** stops everything, and **`token`** signs in
  the owner at a component.
- **`remove`** keeps the data. With `--data` it goes too, after you type the installation's name.
- `max_age`, how long a component may work without news from stationmaster, can be set.
- trainset now has releases, one for each merge: one file that needs no other, and its checksum.
- Still missing: a warning about a laptop that sleeps when its lid is closed, backups, updates, and access from other
  machines. [Pull request](https://github.com/marshalyard/trainset/pull/2)

## 2026-12-28: One command connects everything

`trainset up` sets the platform up on a Linux machine that has Docker, as the [design](../design/trainset.md) says: it
makes all keys, connects the components, and waits until each is ready. Run again, it changes only what is
different, or repairs what is broken. `trainset plan` shows that first. One file, `trainset.yaml`, takes any setting of
any component.

- Components check their new settings before any is changed. Only roundhouse's check waits when goodshed or roundhouse
  isn't running yet, because it fetches its functions from goodshed.
- An `up` that is cut off at any point is finished by the next one. A test cuts it off after every call of `docker`.
- Only the machine itself can reach the platform.
  [Pull request](https://github.com/marshalyard/trainset/pull/1)
