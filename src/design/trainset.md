# trainset

Status: **being built**. Every number is a starting guess.

## Purpose

A train set comes in one box: put the track together, and it runs. trainset puts marshalyard on one Linux machine with
one command, keeps it up to date, and lets its owner change anything about it in one file.

**Goals**

- One command on a fresh machine ends with a running platform: a pushed function answers an event, and still does
  after the machine restarts.
- No question has to be answered first, and nothing is out of reach later.
- Running it again is always safe: it changes only what is different.
- Safe from the start: nobody else can reach the platform until its owner opens it.

**Not goals:** several machines, Kubernetes, other systems than Linux, deploying functions
([signalbox](signalbox.md) does that), or changing how the machine itself is set up, except for installing Docker
if its owner agrees.

## How it looks

```
$ curl -fsSL https://github.com/marshalyard/trainset/releases/latest/download/install.sh | sh
trainset 0.1.0 for x86_64, checksum ok
Docker is missing. These commands install it and start it with the machine:

  pacman -S --needed --noconfirm docker docker-compose
  systemctl enable --now docker.service

Run them? [y/N] y

  stationmaster  0.3.0  ready
  goodshed       0.6.0  ready
  roundhouse     0.9.0  ready
  pointsman      0.6.0  ready

Only this machine can reach it. Your key: ~/.config/marshalyard/operator.key
Settings: /etc/marshalyard/trainset.yaml. Next: https://marshalyard.github.io/docs/first-function.html
```

**Docker** comes from its own packages on Debian, Ubuntu and Fedora, with the commands of
[its documentation](https://docs.docker.com/engine/install/), as those of the systems differ in names and age. Arch has
current ones. trainset shows all commands before it asks. Without a terminal, or as anyone but root, it only
shows them.

The script does two things: it puts the program `trainset` in place after comparing its checksum, and runs
`trainset up`. Whoever does not want to run a script from the internet downloads the program and does the same by hand.

| Command | |
|---|---|
| `trainset up` | make the platform as the file says; the same command installs, changes and repairs |
| `trainset plan` | show what `up` would change, and change nothing |
| `trainset status` | each component: version, health, connected to stationmaster, space used |
| `trainset update` | get the newest trainset, which brings a newer tested set; if that changes something, back up, then `up` |
| `trainset backup`, `trainset restore <file>` | all components together |
| `trainset token --for goodshed` | a token of the owner, for `docker login` or ORAS |
| `trainset stationmaster <arguments>` | its command line, such as `apply -f shop.yaml`, with the owner's key |
| `trainset down` | stop everything; data stays |
| `trainset remove` | also remove the containers and generated files. Data only with `--data`, after typing the installation's name |

`remove` leaves `trainset.yaml` if someone changed it, as only its owner could write it again; `--data` removes it too. Both
leave the owner's key, which may open another installation. In the installation's folder, only what trainset
made is deleted. If a component's data is a link to another disk, only the link is.

## One file

`/etc/marshalyard/trainset.yaml` is made by the first `up`, with everything in it as a comment. An empty file is
a valid one.

```yaml
name: home
folder: /var/lib/marshalyard      # everything the components store
open:                             # without this section, only this machine can reach the platform
  address: yard.example
  tls: own                        # or acme, or { cert: /path, key: /path }
  components: [goodshed, pointsman]
backup: { keep: 5 }
components:
  goodshed:
    config:                       # any setting of goodshed's own file
      limits: { tenant: 20GiB }
  roundhouse:
    memory: 2GiB                  # of the container; default none
    env_file: /etc/marshalyard/roundhouse.env
    config:
      functions:
        resize:
          runtime: wasm
          component: "goodshed:8070/default/resize@sha256:4b1d…"
  pointsman:
    config:
      destinations:
        resize: { url: "http://roundhouse:8090/functions/resize", sign_for: roundhouse }
      routes: [{ match: { type: "image.*" }, to: [resize] }]
```

- **`config` is the component's own file.** trainset does not know its settings, so a new one works at once, and the
  component's documentation applies as it is. trainset adds what connects the components.
- **Merging is simple:** sections are merged, and anything else, lists included, replaces the default.
- **What trainset must decide itself is refused** with the reason: `server.listen`, `storage.path` and
  `stationmaster`, except for `stationmaster.max_age`. The counterparts here are `port`, `folder` and `open`.
- **`enabled: false`** leaves a component out, and `version` picks another one than the tested, with a warning.
- **Secrets** go in an `env_file`, and `config` names them as `${NAME}`. trainset refuses such a file if others can
  read it.
- signalbox is installed now. roundhouse takes its functions from it, unless `trainset.yaml` writes them.
- **Functions, subscriptions and routes are declared with `yard`,** and [signalbox](signalbox.md) tells roundhouse,
  pointsman and gatehouse of them. What is written here instead stays in use: a component with its own `functions`,
  `destinations` or `hosts` in this file does not take them from signalbox, and `up` says so.

## What it sets up

```
  owner's commands, docker push, events
                 |
     127.0.0.1, or TLS once opened
                 |
  +------------- one Docker network -------------+
  |  pointsman  -->  roundhouse  -->  goodshed   |
  |       \              |              /        |
  |        '------ stationmaster ------'         |
  +----------------------------------------------+
        /var/lib/marshalyard/data/<component>
```

```
/etc/marshalyard/trainset.yaml            yours
/var/lib/marshalyard/generated/           compose.yaml and a file for each component; made again by each `up`
/var/lib/marshalyard/data/<component>/    what a component stores, with its private key
/var/lib/marshalyard/backups/
~/.config/marshalyard/operator.key        who you are to the platform
```

[logbook](logbook.md#on-one-machine) is in the set too, and roundhouse sends it the lines of functions. So is
[gatehouse](gatehouse.md), on port 8040, with 8041 for what only this machine may ask. With it, roundhouse takes requests
of 1 MiB and gives answers of 10 MiB.

**Docker Compose** runs the containers ([ADR 13](../adr/0013-trainset-uses-compose.md)). The generated
files are JSON, which is YAML too, so writing them needs no library. `compose.yaml` is an ordinary one, so Docker's own commands show and explain everything, and the platform does not depend
on trainset to keep running.

Each container runs as user 65532, without capabilities and with a read-only file system, as the components' own
image tests do. Images are named by digest. Logs use Docker's `local` driver, because the default one
[never deletes anything](https://docs.docker.com/engine/logging/configure/).

### Functions in containers

[turntable](containers.md) starts them, for which it needs Docker. Whoever has Docker has the machine, so trainset sets it
up only if `components.turntable.enabled` is `true`, and each `up` then warns.

```
                     one Docker network            a network of its own
  roundhouse ----------------------------          with a way out
      |                                                 |
      |  files in /var/lib/marshalyard/run/             |
      +-----------> turntable-gate ---------------------+---> what functions may call
      |                   |
      +-----> turntable   +--- each function's network, without a way out
                  |
            Docker's socket
```

- **turntable has Docker and no network. Its gate has networks and no Docker.** The network with a way out has nothing else on
  it, least of all the platform. Neither has a port.
- **A folder in place of ports.** Only the components' user can open it. roundhouse gets it, and no other component.
- **Both start before roundhouse,** which is not ready without them. turntable checks its settings and Docker's version
  before anything is changed.
- **What functions leave behind** is ended by `down`, `remove` and when it is turned off, as nobody else would then do it. It is found by the
  label with this installation's name.

### Keys without going back and forth

By hand, connecting a component takes five steps: start stationmaster, copy its key from the log, start the component, copy
its key, and register it. All of these keys are files that telegraph makes. So trainset makes them **before** anything runs:

1. Make the key of stationmaster, of each component, and of the owner, unless they are there.
2. Write each component's config, with stationmaster's public key in it.
3. Add the owner as an operator, and start stationmaster.
4. As the owner, make the tenant `default` and register the components, through stationmaster's API. Its command
   `apply` would have to run in a container, whose user cannot read the owner's key. Whoever makes a tenant is its first
   admin, so the owner can push code and send events.
5. Start the rest, and wait until each says that it is ready and connected.

Each step looks at what is there first. So after an interruption, or if someone deleted something, the same steps
finish or repair the work. This order was tried by hand with stationmaster 0.3 and goodshed: goodshed connected at once,
and the owner could push.

### Changing something

`up` compares the new files with those that run. If a component's file or version differs, then:

1. The component's own `check` reads the new file. If it refuses, nothing is changed anywhere. There is one exception:
   roundhouse's check fetches its functions from goodshed, which must run and know roundhouse by then, and turntable
   if it is enabled. If one of them does not run yet, roundhouse is checked just before it starts, and the components before it have changed by then.
2. Only that component is restarted, and `up` waits until it is ready, for up to 60 s.

**gatehouse reads its settings again instead,** if only `hosts`, `domain`, `defaults`, `tenants` or a document of an API
changed. These are the tenants', and one tenant's change must not cut off the others. `up` sends it `SIGHUP` and waits
until `gatehouse_reloads_total` says that it took them all. Its files are in a folder of their own, because a
container keeps seeing the old file where a single one is mounted and then replaced.

For the others a restart is simpler than a reload, which some settings do not allow. pointsman stores events before it answers, and
tries deliveries again, so a short stop of another component loses none. A sender must try again while pointsman itself
restarts, as with any HTTP service.

## Opening it to other machines

Every port is bound to `127.0.0.1` at first. That matters more than usual, because ports that Docker publishes
[pass by the `ufw` firewall](https://docs.docker.com/engine/network/packet-filtering-firewalls/).

`open` starts a proxy, [Caddy](https://caddyserver.com), which adds TLS on ports of its own: 443 for pointsman, 8443 for
goodshed and 8444 for stationmaster. The components stay bound to this machine. Of each, only the paths that others
need get through: `/events` and `/tenants/<tenant>/events`, `/v2/`, and `/v1/`. `/metrics` and the health pages stay
on this machine. The proxy speaks HTTP/1.1 and HTTP/2, as HTTP/3 would need UDP ports too. In stage 5, gatehouse
comes [behind the same proxy](gatehouse.md#tls).

| `tls` | For | What it needs |
|---|---|---|
| `own` | a home network | each other machine trusts the certificate once; Docker reads it from [`/etc/docker/certs.d`](https://docs.docker.com/engine/security/certificates/) |
| `acme` | a server with a public name | port 443 reachable from the internet; nothing to do on other machines |
| `cert`, `key` | certificates from elsewhere, such as a private network like [Tailscale](https://tailscale.com/kb/1153/enabling-https) | renewing them; trainset only watches the files |

- `up` prints the command that makes another machine trust an `own` certificate. It copies the certificate to
  `ca.crt` for that, and copies nothing that is not a certificate: the proxy can write where it comes from, and `up`
  runs as root.
- **gatehouse** is opened only if `components` names it, so an update opens nothing new. It shares port 443 with
  pointsman, which keeps the installation's own name there. Certificates for its names are made [when a name is first
  used](gatehouse.md#tls), and only for names that it serves.
- **gatehouse has to know who calls,** for rates and `allow_from`. The proxy reaches it over a network of their own,
  and that one address is all that gatehouse believes about `X-Forwarded-For`. Trusting all of Docker's addresses would
  let anyone on the machine name themselves.
- **goodshed and pointsman** are opened unless `components` says otherwise. stationmaster is worth opening only to manage it from
  elsewhere. roundhouse need not be: events reach it through pointsman.
- The proxy must let large layers through, and pass them on as they arrive. That is part of the tests.

### A laptop as a server

- **A changing address:** certificates and settings contain a name, never an IP address. Something has to turn the name into the
  address: the router, or a private network, which also works away from home.
- **Sleeping:** by default, Linux [suspends when the lid closes](https://www.freedesktop.org/software/systemd/man/latest/logind.conf.html).
  `status` warns if this is on, and says which setting to change. trainset does not change it by itself.
- **After sleep or a restart:** events that were stored are delivered then. Components connect to stationmaster again
  within about a minute, and work with their copy of the policies until then.
- **Docker must start with the machine.** Some systems can start it on first use instead (`docker.socket`), and then
  nothing runs after a restart until someone types a `docker` command. `up` checks this.

## Versions and updates

A release of trainset contains one [set](../adr/0006-versions-and-releases.md): a version and an image digest for
each component, which have passed the end-to-end tests together. So the version of trainset is the version of the platform.

`trainset update` replaces the program, after comparing its checksum and checking that it says it is that version. The
new program then makes a backup, if anything differs, and updates stationmaster first and then the others one by one.
If one does not become ready, it stops there, shows that component's log, and leaves the others as they are.

**It does not go back by itself.** An older version may not read what a newer one wrote, and restoring the backup would lose the
events accepted since. That is for the owner to decide, with `trainset restore`.

## Backup and restore

A backup stops the components, copies, and starts them again. That is simple and always consistent, and it costs a
short stop. On file systems that can share blocks, such as Btrfs, the copy takes a moment whatever its size.

| Kept | Left out |
|---|---|
| stationmaster's database and key | compiled functions and fetched code, which roundhouse makes again |
| goodshed's database and files | |
| pointsman's events | |
| the key of each component, `trainset.yaml`, and the versions | |

- A backup holds private keys. The file is readable only by root and is **not encrypted**, so take care where it is copied.
- It is on the same disk. trainset says so, and copying it elsewhere is left to tools such as restic.
- The backup before an update holds everything, as any other. Leaving out goodshed's files, which are large and only
  added and deleted, would save space, but such a backup could not be restored: a restore needs a place without data.
- **A restore replaces nothing.** It puts data only where there is none.
- **All components go back together,** so none has seen a newer state than stationmaster, and `stationmaster restored`
  and `accept` are not needed. The end-to-end test proves it: a permission changed after the backup is taken back in a
  component that keeps its own copy, and it hears of later changes.
- **The newest 5 backups are kept,** or as many as `backup.keep` says.
- **Events can arrive twice after a restore:** those delivered since the backup are in it as not yet delivered.

## When things fail

| What | Then |
|---|---|
| No network during `up` | nothing is changed; images are fetched before anything stops |
| `up` is interrupted | run it again |
| A port is taken | `up` says which, and by what if it can tell; `port` of the component chooses another |
| The disk is nearly full | `up` refuses below 2 GiB; goodshed refuses pushes at its own limit |
| Someone edited a generated file | `plan` shows it, and `up` writes it again |
| `trainset.yaml` is lost | the platform runs on; the last one is in every backup |
| Two `trainset` run at once | the second one stops at once |

## Threats

| Threat | Answer |
|---|---|
| The download was changed on the way | HTTPS, a checksum for the program, and digests for images. Neither helps if our GitHub account is taken over; signed releases would |
| Another machine in the network | nothing is reachable until `open`, and then only over TLS, with stationmaster deciding |
| Another user of the same machine | private files are readable only by their owner. The ports on `127.0.0.1` are open to them, so tokens are needed there too |
| Whoever may use Docker | is [as good as root](https://docs.docker.com/engine/security/). trainset runs with `sudo` and adds nobody to the group `docker` |
| A component is broken into | it has its own folder and key, and no capabilities. It can reach the other components, as in any single network |

## What the components need first

- **A test with a proxy** in goodshed for large layers, which its delivery order lists already.

## How it is written

A program in Rust, like the components. It shares keys, tokens and reading configs with them through telegraph, and is one file
without anything else to install. A shell script would be shorter at first, but merging settings, showing differences and going
on after an interruption are hard to do well in one. Only `install.sh` is a script, and it stays small enough to read
first. trainset calls the command `docker`, so it needs no library for that.

## Testing

- **End to end**, on fresh GitHub machines for x86_64 and ARM: install, push a function, send an event, see the answer. Then restart
  Docker, and see it again. This also tests every new set before its release.
- **Twice:** a second `up` changes nothing. An `up` stopped after each step is finished by the next.
- **Changes:** one setting restarts one component, and one of gatehouse's tenants none. A bad one changes nothing.
- **Updates:** from the previous release, with data and events in it.
- **Backup:** restore on another machine, and the function still answers.
- **Installing Docker** on Arch, Debian and Fedora. What GitHub cannot show, a real restart, sleep and a changing address,
  is tried by hand on a laptop.
- **Measured:** memory of the whole platform at rest, with and without Docker's own; and the time from the command to the
  first event.

## Delivery order

1. **Empty start** in pointsman and roundhouse. Done.
2. **`up` and `plan`** on a machine that has Docker, reachable only from itself. The end-to-end test. Done.
3. **`install.sh`**, installing Docker, `status`, `down`, `remove` and `token`. This meets the goal of stage 3c, together
   with [a page that leads to the first function](../first-function.md). Done, but `status` says nothing about sleeping yet.
4. **Backup, restore and update.** Done.
5. **`open`** with TLS, and what this needs in goodshed's documents.

After step 4 the platform is used for something real, before more is built.

## Decided on 2026-12-28

1. `up` may install Docker after asking. Without a terminal it only says which command is missing.
2. `own` is the first choice for `tls`: it suits a home network and depends on nobody. A private network such as Tailscale
   works through `cert` and `key`.
3. Backups are not encrypted at first, and only root can read them.
