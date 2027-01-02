# Functions in containers

Status: **steps 1 to 4 of the [delivery order](#delivery-order) are built**. This is the design for [stage
2b](../roadmap.md#stage-2b-roundhouse-functions-in-containers). The [experiment](#what-the-experiment-showed) of step 1
showed that it holds, with a few corrections. Numbers that are not from there are starting guesses.

## Purpose

A WebAssembly function has to be written for WebAssembly. Much software is not, and comes as a container image that
answers HTTP. This stage lets such an image be a function: it is started when it is needed, called like any other
function, and stopped when nobody uses it.

**Goals**

- An ordinary image that listens on `PORT` works unchanged. To pointsman, gatehouse and signalbox it is a function
  like every other.
- A function that nobody calls uses no memory and no processor time, only disk space for its image.
- A function cannot reach the machine, another function, another tenant or the platform. It reaches the hosts in its
  `allow_http`, and nothing else.
- Whoever takes over roundhouse does not get the machine with it.
- roundhouse without containers stays as it is: one program, no engine needed.

**Not goals for version 1:** files that last, building images, choosing a user or privileges, graphics processors,
several machines, WebSockets and answers bit by bit, or running code from people who do not trust each other
([tenancy](../architecture/tenancy.md)) on the default engine.

[What a container function says](functions.md#what-a-container-function-says) is decided already. This design says how
it is done.

## The big picture

```
              one directory with two sockets
             .-------------------------------.
roundhouse --+--> turntable -----------------+--> container engine --> starts and stops instances
  (tokens,   |    (holds the engine's socket)|
   policies, |                               |          function's own network, no way out
   the queue)|                               |         .---------------------------------.
             '--> turntable gate ------------+---------+--> instance  instance  instance |
                  (no engine, no tokens) <---+---------+--- outgoing calls by proxy      |
                    |                                  '---------------------------------'
                    '--> the hosts in allow_http
```

In a rail yard, a turntable stands outside the roundhouse and brings locomotives in and out. **turntable** is a small
program of its own that does this for containers. It runs in two parts, from one image:

- **turntable** alone may talk to the container engine. It offers a handful of requests and decides itself what a
  container looks like. It reads nothing that comes from a function, except its output.
- **The gate** is on the functions' networks. It passes calls in and lets allowed calls out. It has no access to the
  engine and holds no token.

roundhouse keeps everything it does today: tokens, policies, limits, the queue, status codes, metrics and traces. It
decides *when* an instance starts or stops. turntable decides *what* may be started at all.

### One call

1. roundhouse checks the call and takes a place in the function's `concurrency`, as today.
2. If a warm instance has a free place, the call goes there through the gate.
3. If not, it waits while an instance starts: in order, for at most `start_timeout`, with at most `max_waiting` calls.
4. The answer goes back, and the instance keeps running for the next call.
5. After `idle_after` without a call, roundhouse has the instance stopped.

## The engine, and who may use it

This is the most important decision of this stage. A container engine starts programs with any rights on the machine,
so whoever may use it freely owns the machine. Docker says that [only trusted users should be allowed to control the
daemon](https://docs.docker.com/engine/security/#docker-daemon-attack-surface), as they can start a container that
sees the machine's whole disk. Podman says the same of [its
API](https://docs.podman.io/en/latest/markdown/podman-system-service.1.html): it allows running any code as the user
who runs it.

There are two separate questions, and they are often mixed up:

- **Who holds the engine?** It decides what someone gets who takes over *roundhouse*.
- **What is around the function's code?** It decides what someone gets who breaks out of a *function*.

### Who holds the engine

| | Whoever takes over roundhouse gets | Work | Memory |
|---|---|---|---|
| A. roundhouse has Docker's socket | **the machine**, with one request | least | none more |
| B. A proxy in front of the socket with a list of allowed requests | with [one that allows whole sections](https://github.com/Tecnativa/docker-socket-proxy): **the machine**, as creating a container is one of them. With [one that also reads the settings](https://github.com/wollomatic/socket-proxy#setting-up-bind-mount-restrictions): no folders of the machine, but every other setting has to be thought of, such as privileges, devices and the machine's network | little | little |
| C. An [authorization plugin](https://docs.docker.com/engine/extend/plugins_authorization/) in Docker | what the plugin does not think of; it sees the same requests as B | medium; changes the engine for everything on the machine | little |
| **D. turntable, a small program of our own** | restricted containers within turntable's limits, and what roundhouse has anyway | medium | a few MiB, to be measured |
| E. roundhouse starts containers itself, with [runc](https://github.com/opencontainers/runc) or [youki](https://github.com/youki-dev/youki) | the rights it needs for that, which are close to root; without root, those of its user | most: images, layers, networks and cleaning up are ours | least |

All of these run on ARM64 as well. Docker, runc, youki and the first proxy are under Apache 2.0, the second under MIT.

B and D look alike, but turn the question around. B gets a full description of a container and looks for what is wrong
with it. Whatever it does not know, or a new version of Docker adds, gets through. **D is never sent such a
description.** Its request has no field for a folder, a privilege or a network, so there is nothing to check and
nothing to forget.

### What is around the code

| | Breaking out needs | It then gets | Runs on | Costs | Licence |
|---|---|---|---|---|---|
| **1. runc**, Docker's default | a mistake in the kernel or in runc. They happen: [three in November 2025](https://github.com/opencontainers/runc/security/advisories) alone were rated high | the machine as root, or as an ordinary user with 2 | everything Docker runs on | nothing more | Apache 2.0 |
| **2. A second engine without root** ([rootless Docker](https://docs.docker.com/engine/security/rootless/)), only for functions | the same mistake, where being in a user namespace often stops it: runc's authors [strongly recommend one](https://github.com/opencontainers/runc/security/advisories/GHSA-9493-h29p-rfm2) | one ordinary user without data; to get further, another mistake | cgroup v2 with systemd, else [limits do not work](https://docs.docker.com/engine/security/rootless/troubleshoot/) | a second Docker service, [about 220 MiB](#what-the-experiment-showed); [no AppArmor](https://docs.docker.com/engine/security/rootless/troubleshoot/) | Apache 2.0 |
| **3. [gVisor](https://gvisor.dev/docs/)**, a kernel in a program, between the code and the real kernel | a mistake in gVisor, and then one in the few things it may still ask the kernel for | as with 1 or 2 | x86-64 and ARM64, [also without virtualization](https://gvisor.dev/docs/architecture_guide/platforms/) | [memory for each instance, slower system calls and network](https://gvisor.dev/docs/architecture_guide/performance/); [not every program works](https://gvisor.dev/docs/user_guide/compatibility/) | Apache 2.0 |
| 4. **[Firecracker](https://github.com/firecracker-microvm/firecracker)**, a small virtual machine for each instance | a mistake in KVM or Firecracker | an ordinary user in Firecracker's own cage | `/dev/kvm`; the [tested machines](https://github.com/firecracker-microvm/firecracker#tested-platforms) are servers at AWS, none is a laptop or a Raspberry Pi | [at most 5 MiB](https://github.com/firecracker-microvm/firecracker/blob/main/SPECIFICATION.md) and a second kernel for each; making images start, their kernel and network are ours to build | Apache 2.0 |

Three more were looked at:

- **[containerd](https://github.com/containerd/containerd) directly** (Apache 2.0) is what Docker itself uses. Its
  socket is worth as much to an attacker, it needs our own networks and logs, and trainset has Docker anyway.
- **[Podman](https://podman.io/)** (Apache 2.0) without root is as good as 2 and offers Docker's API, so turntable may
  work with it unchanged. It would be a second engine to install and test beside Docker.
- **[Kata Containers](https://github.com/kata-containers/kata-containers)** (Apache 2.0) puts ordinary images into
  small virtual machines. If microVMs come, this is to be looked at before building on Firecracker ourselves.

### Recommendation

**D, with 1 at first, and 3 as the step that follows.** ([ADR 16](../adr/0016-turntable-holds-the-engine.md).)

- turntable speaks [Docker's API](https://docs.docker.com/reference/api/engine/) on a socket named in its config.
  Which engine is behind that socket, and whether it uses runc or gVisor's `runsc`, are two lines for the owner.
  Nothing else changes, not even in roundhouse.
- With 1, a break-out gives the machine. That is acceptable only for **code that the owner trusts**, which is what
  version 1 promises. The documents and `turntable check` say so.
- **Before tenants who do not trust each other share a machine**, 3 is the least, and the tests below have to pass. This
  keeps the promise of [tenancy](../architecture/tenancy.md). 2 and 3 together would be stronger, but the experiment could
  not combine them with working limits, [so it is 3 alone](#why-gvisor-in-the-ordinary-engine).
- Docker can also [map users for the whole engine](https://docs.docker.com/engine/security/userns-remap/). It is not
  recommended here, as it changes who owns the files of every other container on the machine, including the platform's
  data.

## turntable

### What it offers

HTTP with JSON on a Unix socket. There is no port and no token: whoever can open the file may use it, and only
roundhouse's container has it.

| Request | Does |
|---|---|
| `POST /v1/session` | begins a [session](#reload-and-restart); answers with architecture, engine, runtime and limits |
| `PUT /v1/images` | fetch this image by digest with this token; answers `fetching`, `ready` or `failed`, and is asked again until it is done |
| `POST /v1/instances` | start one instance; answers with its ID and its address for the gate, as soon as the container runs |
| `GET /v1/instances` | all instances with state, memory and processor time |
| `GET /v1/instances/{id}/output` | its output as it comes; the last line says how it ended, such as exit code or out of memory |
| `DELETE /v1/instances/{id}` | stop it: ask first, end it after 10 s |
| `DELETE /v1/images/{digest}` | remove an image that nothing uses |

Every request about images and instances names its session in the header `Session`. turntable keeps nothing else in
memory: what an instance is for is in the labels of its container. So it has nothing to lose when it is restarted.

Starting an instance says only this:

```json
{ "tenant": "shop", "function": "shop-api", "image": "sha256:9c1e…", "command": ["serve"],
  "env": { "MODE": "live" }, "port": 8080, "memory": 268435456,
  "allow_http": ["https://api.example.com"] }
```

### What it always does

Everything else is fixed in turntable, for every instance:

| | Setting | Why |
|---|---|---|
| Rights | no capabilities, no new privileges, Docker's own [seccomp profile](https://docs.docker.com/engine/security/seccomp/) and AppArmor | the less the code may ask of the kernel, the fewer mistakes it can use. Some engines run without a profile, so turntable asks the engine and refuses one that reports `unconfined` |
| User | a number from a range of its own, a different one for each function | **never 65532**, which the platform's own containers use and which owns their data |
| Files | read-only; `/tmp` in memory, up to 64 MiB, which counts as the instance's memory | nothing lasts, and nothing fills the disk |
| Memory | `memory`, and [no swap](https://docs.docker.com/engine/containers/resource_constraints/#--memory-swap-details) | swapping would slow down the whole machine |
| Processor | 1 core, set by the owner | |
| First process | Docker's small `init`, which starts the application | as the first process of a container, a program that does not handle `SIGTERM` never sees it, and each stop would take the full 10 s |
| Processes | 256 | stops a program that only starts copies of itself |
| Network | the function's own, and only that | [below](#network) |
| Output | Docker's `local` log driver, one file of 1 MiB for each instance, not compressed, as Docker refuses to compress a single file | the disk; output survives a restart of turntable |
| Restart | never by the engine | only roundhouse knows whether it is needed |
| Labels | that it is ours, tenant, function and session | to [find leftovers](#reload-and-restart) |

**Images that expect more are refused,** not run differently, with a reason in `check` and `/readyz`. An image that
declares a volume is refused, as Docker would otherwise create one on the disk, without a limit. An image that only
works as root fails at its start, and the message says which user it runs as.

### Its config

```yaml
listen: /run/turntable/turntable.sock
engine:
  socket: /var/run/docker.sock
  runtime: runc                    # or runsc
registries: { "goodshed:8070": "127.0.0.1:8070" }  # where the engine finds each; images from elsewhere are refused
gate: { container: turntable-gate, listen: /run/turntable/gate.sock, allow_internal: [] }  # single exceptions
limits: { memory: 2GiB, instances: 32, memory_per_instance: 1GiB, processors: 1, image: 1GiB, images: 10GiB }
users: 20000-29999                 # not used by anyone on the machine; below 65536, as an engine without root has no more
networks: 10.213.0.0/16            # one small part of it for each function
```

These limits hold against roundhouse too. If someone takes it over, they cannot use up the machine, nor start images
from their own registry.

It is a new repository in Rust on telegraph. The one new dependency is a client for Docker's API: either
[bollard](https://github.com/fussybeaver/bollard) (Apache 2.0) or about ten requests of our own on hyper, which
telegraph has. **Our own is recommended**, as the program that holds the engine should be short enough to be read in
one sitting.

## Instances

All of this is in roundhouse, in the container runtime behind `call`.

### Starting

- The number of instances wanted is the number of calls, running and waiting, divided by `per_instance` and rounded
  up. It is never more than `concurrency` divided by `per_instance`. Instances that are starting count, so ten calls
  at once do not start ten instances where two are enough.
- **Ready** means that the instance accepts a connection on its port. The gate tries this every 20 ms. The instance
  must listen on all addresses, not only on `127.0.0.1`. This is the most common mistake with such images, so the
  error message mentions it.
- **`timeout` starts when the call is sent to the instance.** Waiting is counted separately. In the worst case a
  caller waits for both.
- **pointsman waits 5 s by default,** which is less than `start_timeout`. A destination that is a container function
  needs a longer timeout, and signalbox can set it.
- **If an instance ends before it is ready,** the calls that wait get `503`. The next try comes after 1 s, then 2 s,
  up to 60 s. Until then, calls get `503` with `Retry-After` at once, rather than waiting for something that is known
  to fail.
- **If memory is short,** roundhouse stops another function's idle instance, the one unused for longest, before it
  answers `503`.

### Waiting

- A waiting call already has its place in `concurrency`. So for every waiting call there is an instance that may be
  started, and none waits for something that cannot happen.
- One more than `max_waiting` gets `429` with `Retry-After`. All functions together have a limit as well, because each
  waiting call keeps its body in memory. roundhouse's `max_concurrency` of 16 today is that limit, and has to be
  raised for containers.
- First come, first served. If the caller goes away while waiting, its place is free at once.

### Using an instance again

- An instance takes up to `per_instance` calls at once. A call goes to the **busiest instance that has a free place**,
  so that the others become idle and can be stopped.
- **Each call gets its own connection.** Keeping connections open would save little on one machine, and brings a
  well-known race: the application closes an idle connection in the moment a call is sent on it. This is measured
  before it is changed.
- A call that could not connect is tried once on another instance. **A call that was sent is never tried again,** as
  it may have done something.
- **After a timeout the instance is not trusted.** A WebAssembly call can be stopped, but a call in a container
  cannot: the application may go on with it. So this instance gets no new calls, finishes the others and is replaced.
- If a caller goes away, the call goes on, and keeps its place until the answer comes or the time is up. Otherwise a
  caller who gives up often could make an instance do more than `per_instance` at once.
- Memory survives between calls, unlike with WebAssembly. Functions of one tenant may see their own earlier calls; two
  functions never share an instance.

### Stopping without losing a call

A call must not go to an instance that is just being stopped. This is avoided by letting one place decide both:

```
starting --> ready --> leaving --> gone
    \                     ^
     '--- failed          '-- idle, timed out, replaced, or roundhouse ends
```

- Each function has one list of its instances, behind one lock. Choosing an instance and adding one to its calls is a
  single step under that lock. So is changing `ready` to `leaving`, **which is only allowed for idleness while the
  instance has no calls.**
- So either the call comes first, and the instance is no longer idle, or `leaving` comes first, and the call does not
  see it and starts another one.
- Only then is the instance stopped: `SIGTERM`, 10 s, `SIGKILL`, as in [Cloud
  Run](https://cloud.google.com/run/docs/container-contract#instance-shutdown). As it has no calls, nothing is lost.
- An instance can still end by itself. Its calls get `500`, and pointsman tries its events again. **roundhouse learns
  this from turntable, not from the connection.** With gVisor the connection belongs to the instance's own kernel. When
  that is killed, nobody closes it, and the caller would wait for the whole `timeout`. So roundhouse follows the output
  of each instance, whose last line says how it ended, and then ends its calls.

## Network

**Each function has its own network,** made with its first instance and removed after the last. It is an [internal
one](https://docs.docker.com/reference/cli/docker/network/create/#internal) in the mode
[`isolated`](https://docs.docker.com/engine/network/port-publishing/#gateway-modes): it has no route out, and the
machine itself has no address on it. Without that mode, an instance could reach whatever listens on all addresses of
the machine. Only the function's own instances and the gate are on it. The mode needs Docker 28, so turntable refuses an
older engine.

**Calls in.** roundhouse opens the gate's socket and names an instance. The gate connects, and passes bytes from then
on. It does not read the request. roundhouse is on none of these networks, so a function cannot even try to reach it.
The gate accepts only addresses in functions' networks, so this is no way to anywhere else. As it is on the networks of all
functions, it refuses to start where the kernel would pass packets between them, which containers often have from the machine.

**Calls out.** For these the gate has one more network, with a way out, on which nothing else is. The platform's own
network is not connected to it, so even a mistake in the gate's checks does not lead there directly.

`HTTP_PROXY` and `HTTPS_PROXY` point to the gate, in both spellings, and
[`NODE_USE_ENV_PROXY=1`](https://nodejs.org/api/cli.html#node_use_env_proxy1) is set for Node.js. The gate knows which
function is calling by the network the call came in on, which the caller cannot fake. `NO_PROXY` keeps calls within the instance away from the gate.

**How the gate learns what a function may call:** turntable writes it to a file next to the gate's socket before it
starts an instance, and removes the file with the function's network. The gate reads it for each request. So neither has
to ask the other, a restart loses nothing, and a missing file allows nothing.

1. The scheme, host and port must be one of the function's `allow_http`. Otherwise the answer is `403`, and the
   function's log says which host was refused. The gate has no way to logbook, so roundhouse listens to its refusals
   on the socket and writes them.
2. The gate looks up the name, once. **If any address is not a public one, the call is refused:** this machine, the
   local network, Docker's networks and `169.254.169.254`, where rented servers hand out keys. It connects to the
   address it checked, so a name that changes in between does not help.
3. For `https` it passes bytes and cannot read them. For `http` it passes the request on. Redirects go back to the
   function, whose next call is checked again.
4. What is open ends within seconds when it is no longer allowed.

**One function cannot take the gate from the others.** Each has up to 64 connections and 8 lookups at once. A lookup
takes a thread for as long as the name's server does not answer, and that can be the function's own.

| What follows from it | |
|---|---|
| A program that ignores the proxy variables | reaches nothing. That is safe, but has to be explained; the log cannot show it. If it is common, the gate can later take connections directly |
| DNS | instances have none, as the gate looks up names. A program that asks anyway may wait 5 s for the error, as an image based on Alpine did. Docker's own DNS would otherwise be a way out: [older versions passed questions on](https://github.com/moby/moby/security/advisories/GHSA-mq39-4gv4-mvpx) even from internal networks, so turntable requires a version with the correction |
| Other protocols, such as a database | not possible in version 1 |
| Another site behind the same address | with `https`, a function can name an allowed host to the gate and ask for another one inside the encrypted connection, if one provider serves both. Only opening the encryption would prevent that, and this is not worth it |
| Calling another function or the platform | by its public address through gatehouse, if that is public. Inside the platform it is refused; the owner can allow single addresses in turntable's config, but a function's description cannot |

**The same holds for WebAssembly.** Before step 5, `allow_http` there compared only scheme, host and port. Now roundhouse
checks the address too, with the same code from telegraph. Its owner makes exceptions in `server.allow_internal`.

## Images

1. roundhouse asks the registry for the image's description, by digest and **with the function's own token**, as it
   does for WebAssembly today. This proves, for each tenant, that it may read the image.
2. If it is a list for several processors, roundhouse takes the one for the engine's architecture and keeps its
   digest. If there is none, the function is refused, and the message says which there are.
3. It checks the size and passes the digest and token to turntable, which has the engine fetch the image. goodshed
   takes a token [as a password](goodshed.md#docker-login), which is what Docker sends. The engine checks every
   digest.
4. Images are fetched **when the function is prepared, not at its first call**, so that call only waits for the start.
   Until then the function is "not ready", which signalbox shows as working on it.

**One tenant must not run another's image** just because it is on the disk. Docker has one store for all. So
roundhouse remembers which tenant was shown which digest by the registry, and does step 1 for each. turntable cannot
check this, and does not need to: whoever takes over roundhouse has the key for every function's token anyway.

**Cleaning up.** roundhouse knows which images are used, and has others removed after 7 days, like its compiled
WebAssembly. turntable removes only images that it fetched, and never one that a container uses. At its limit for all
images it refuses new ones.

**Where goodshed is, seen from the engine.** The engine is not on the platform's network, so it does not know the name
`goodshed`. trainset opens goodshed on `127.0.0.1`, and Docker [allows plain HTTP
there](https://docs.docker.com/reference/cli/dockerd/#insecure-registries), though it warns that this may change.
turntable's config therefore maps a registry's name to an address. For an engine without root, whether it reaches that
address has to be tried first.

## Logs, metrics and traces

- **Output** becomes roundhouse's log, line by line, with function, tenant and instance. With several calls at once, a
  line cannot be given to one call. The request has a `traceparent` header, and an application that writes it into its
  line can be followed. There is a limit for each instance and minute, and the log says when lines were left out.
- **Metrics,** in addition to today's: instances by state, starts by result, time to start, calls waiting, time
  waited, and image bytes on the disk. Instance IDs are not labels, as there would be ever more of them.
- **Usage** needs more than the peak memory of today: processor time, and how long instances ran with how much memory.
  A warm instance costs something without being called, so it is counted for each function, not for each call.
- **Traces:** one span for waiting and one for the call, so a slow start is visible.

## Reload and restart

| What happens | Then |
|---|---|
| Reload, function unchanged | its instances stay, and nothing starts again |
| Reload, function changed | new calls go to new instances; the old ones finish their calls and stop |
| roundhouse ends properly | it finishes its calls within its 25 s, and has all instances stopped |
| roundhouse is killed | the instances go on without calls. When it is back, it begins a new **session**, and turntable stops all instances of older ones |
| roundhouse does not come back | turntable stops everything after 60 s without hearing from it |
| turntable restarts | instances and calls go on. It finds its instances by their labels; meanwhile none can be started |
| The gate restarts | running calls fail with `500`, and new ones wait until it is back. turntable connects it to the networks again |
| Docker or the machine restarts | instances are gone, and the next call starts one. turntable removes networks and containers that are left |

**Removing leftovers is recommended over adopting them.** Adopting would save one start for each function after an
update. But roundhouse would have to know how many calls each instance still has, with which settings it was started
and what it did meanwhile. It can come later if starts turn out to be slow.

## Changes to the runtime interface

The [interface](functions.md#runtime-interface) was left open for this stage. Read against roundhouse's code, it needs
little:

| | Today | Change |
|---|---|---|
| Stopping a function | no method | **none needed.** roundhouse keeps a replaced function until its last call ends, and then drops it. For a container function, being dropped means that its instances are stopped |
| Keeping instances over a reload | `prepare` is called again | the reload keeps functions whose description is the same. This is being built for WebAssembly already |
| Ending | the program just ends | `Runtime` gets `close()`, which waits until instances are stopped. WebAssembly does nothing there |
| Errors of a call | crashed, timed out, answer too large | two more: **busy** (`429`) and **not started** (`503`), both with a time for `Retry-After` |
| Time limit | the call's whole time | the runtime starts it when the call is sent |
| A call whose caller has gone | dropping the future stops the work | for a container it only stops waiting for the answer. The contract says so |
| What a function says | name, code, environment, hosts, limits | the `container` section |
| Code | a WebAssembly file | or an image, which is not a file in roundhouse |
| Usage | peak memory | processor time as well; time of instances comes from the runtime, not from a call |

## When things fail

| What fails | What happens |
|---|---|
| turntable or the engine is not there | WebAssembly functions go on. Container functions answer `503`, and `/readyz` names the reason |
| The image cannot be fetched | the function is not ready and is tried again; an earlier version goes on, if there is one |
| The instance does not start in time | `503` with `Retry-After`; the log has its last output |
| It ends during a call | `500` for its calls, and a new one starts for the next |
| It uses too much memory | the kernel ends it; `500`, and the log says "out of memory", or "perhaps" if the engine did not notice |
| It does not answer | `504`; the instance is replaced |
| It ignores `SIGTERM` | it is killed after 10 s |
| The answer is too large | `502`; roundhouse stops reading at its limit |
| It fills `/tmp` | writing fails inside the function, and nobody else notices |
| It starts endless processes | the limit stops it |
| It writes endless output | the rest is left out, and counted |
| It calls a host that is not allowed | `403` from the gate, and a line in the function's log |
| The disk is nearly full | turntable refuses new images; what is there goes on |
| Machine out of memory | the limits of all instances together stay below turntable's own limit, so the platform keeps its share |

## Threats

| Someone | Tries to | What stops them |
|---|---|---|
| with a function | break out of the container | no rights, no root, a read-only disk, seccomp; then gVisor. Without gVisor, a mistake in the kernel is enough |
| with a function | read the platform's data after breaking out as its user | the user is not the platform's |
| with a function | reach another function, the platform, the machine or the local network | its own network without a way out; the gate refuses internal addresses |
| with a function | send data to a host that is not allowed | the gate; no DNS. What remains is another site behind an allowed host |
| with a function | use up memory, processor, processes, disk or log | a limit on each |
| with a function | attack roundhouse with its answer | roundhouse reads it with limits on size and time, and it has no access to the engine |
| with a function | attack the gate | it has no token, no engine and no data. They could then reach other functions' instances, and the internet |
| with an image | get a volume, root or privileges | refused, or ignored |
| with an image | fill the disk while it is unpacked | the size is checked before, but only the packed one. The unpacked size is known afterwards, so the free space is watched, and the image removed |
| who has roundhouse | get the machine | turntable has no request for it. They can start restricted containers from known registries within the limits, and read what functions are sent |
| who has turntable | | **has the engine.** That is why it is small, has no port, and reads nothing from functions but output. With an engine without root, it is not the machine |

## Testing

- **Without an engine:** the instance list, the queue and the race between a call and idleness, with an engine made
  for the tests and a clock that the test controls. Many random orders of calls, starts, ends and idleness; no call
  may be lost, and there may never be too many instances.
- **turntable against a real Docker,** in CI on x86-64 and ARM64: for every request, what the engine says about the
  container is compared with [the table](#what-it-always-does). A setting that goes missing then fails a test.
- **Escape attempts.** One image that tries, with a result for each: write to the disk, become root, mount, load a
  kernel module, see other processes, read `/proc` and `/sys` where it should not, reach Docker's socket, the machine,
  roundhouse, stationmaster, another function, `169.254.169.254` and the internet directly, ask DNS, and use an
  allowed name that points to an internal address. **Each must fail with runc, without root, and with gVisor.** A test
  that these attempts succeed in a container *without* our settings proves that the image really tries.
- **Misbehaving images:** never listens, listens only on `127.0.0.1`, ends at once, never answers, ignores `SIGTERM`,
  uses all memory, starts endless processes, writes endless output.
- **A roundhouse that was taken over:** a test program with turntable's socket sends whatever it likes: unknown
  fields, other registries, wrong sizes, containers that are not turntable's. It must not get anything that is not in
  the table.
- **Killing** roundhouse, turntable, the gate and Docker in the middle of calls and starts. Afterwards no container
  and no network may be left.
- **Ordinary images,** one each in Node.js, Python and Go, and one that is well known, to see that they work
  unchanged.

**Still to be measured,** before numbers are promised: all of [the experiment's numbers](#what-the-experiment-showed) on a Raspberry Pi,
and the memory of turntable and the real gate.

## What the experiment showed

On 2027-01-02, with a small HTTP server in Python and a gate of 100 lines, by Docker's API. It ran on GitHub's machines
with Docker 29.10 on x86-64 and ARM64, and in part on a Mac with Docker 26.1. A Raspberry Pi is still to be measured.

**The walls hold.** 25 attempts to get out failed with runc, with runc without root, and with gVisor, on both
processors: everything in the list under [testing](#testing), except stationmaster, which was not there. To see
that the image really tries, it also ran in an open container. There, 21 of the 22 attempts that do not go through the
gate succeeded with runc. The other one is for an address that only the function's own network has. gVisor and an engine
without root prevent some of them even in an open container. On the Mac, two got through: its Docker is too old for an `isolated` network, and runs without a
seccomp profile. turntable refuses both.

| | runc | runc without root | gVisor |
|---|---|---|---|
| From nothing to ready, in ms; most of it is Python starting | 310 to 490 | 500 to 510 | 750 to 1430 |
| of which the engine's part | 60 to 115 | 135 to 140 | 80 to 120 |
| Memory of an idle instance | 14 MiB | 14 MiB | 34 MiB |
| What the gate adds to a call, in ms | 0.1 to 0.3 | not measured | 0.3 to 0.5 |
| Limits on `/tmp`, memory and processes | hold | hold | hold |
| More processes than allowed | starting one fails | starting one fails | starting one fails, or the whole instance ends |

- **A network for each function is affordable.** Making one and connecting the gate takes 20 to 45 ms. With 500
  networks it took 70 to 130 ms, and the gate needed no more memory than with one.
- **A second engine costs about 220 MiB** before it runs anything.
- **Stopping** takes 0.1 s with `init`, and 10 s without it if the program does not handle `SIGTERM`.

### Why gVisor in the ordinary engine

**gVisor in an engine without root has no limits.** There, `runsc` could not set up its cgroup, as systemd refused
it. Told to ignore cgroups, it started, and all attempts to get out failed. But no limit on memory was left, and the
test that uses up memory took the whole machine down. So one of these had to be chosen:

- **gVisor in the ordinary engine.** *Chosen on 2027-01-02.* A mistake in gVisor and another in the kernel are needed to
  get the machine. Limits hold, and there is no second engine to run. An instance needs 64 MiB or more, as gVisor itself
  takes about 30.
- **A way for both,** such as another cgroup driver. Nobody knows whether there is one, and it would also need the second
  engine, with its 220 MiB. It is not tried for now. If it works one day, turntable only needs another socket in its
  config.
- **runc without root.** One mistake is enough to become an ordinary user without data.

What this gives up: whoever gets through gVisor and the kernel has the machine, and not only a user without data.

### Faster first calls

A call to an instance that runs takes about 1 ms, and one that has to wait for a start takes 80 ms and more. Both of these
make fewer calls wait. Neither is on unless a function asks for it.

**Always warm:** `min_instances: 1` keeps one instance running. It helps applications in every language and costs the
memory of one instance all the time. It is small to build now that instances are managed.

**Snapshots:** `snapshot: true` keeps the memory of an application that has finished starting, and later instances go on
from there. AWS calls this [SnapStart](https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html).

- **It only saves the application's own start,** not the engine's 60 to 115 ms. Python needed 240 to 370 ms in the
  [experiment](#what-the-experiment-showed), so it may gain. A small program in Go or Rust hardly does.
- **A snapshot holds the function's secrets.** It has to be as well protected as they are, belongs to one version of one
  function of one tenant, and is removed with it.
- **Every copy wakes up the same:** with the same random numbers ahead, the same IDs and connections that are long closed.
  AWS [asks authors to handle this](https://docs.aws.amazon.com/lambda/latest/dg/snapstart-uniqueness.html). So it can
  never be on by itself.
- **What makes them is open.** [Docker's checkpoints](https://docs.docker.com/reference/cli/docker/checkpoint) are
  experimental and need CRIU. gVisor has [its own](https://gvisor.dev/docs/user_guide/checkpoint_restore/). Whether one
  snapshot can start several instances by Docker's API, and on ARM, has to be tried.

It comes after step 7, as gVisor can make snapshots itself, and begins with an experiment: is going on from a snapshot faster than
starting?

## Delivery order

1. **An experiment, thrown away.** *Done on 2027-01-02, see [above](#what-the-experiment-showed).* Start, call and stop one image by Docker's API with all settings above, on the
   internal network and through a small gate. Try it with runc, without root and with gVisor, and measure. *We know
   whether this design holds before building it.*
2. **turntable alone.** *Built on 2027-01-02.* Its requests, fixed settings, limits, labels and leftovers. *With `curl`, one restricted
   container starts and stops.*
3. **One function in a container.** *Built on 2027-01-02.* roundhouse's runtime with one instance, calls in through the gate, `check`,
   output, errors. *An ordinary image is a function; `curl` and
   pointsman can call it.*
4. **Warm and idle.** *Built on 2027-01-02,* except that a log line does not name its instance, a trace has no span for
   the wait, and what idle instances cost is not counted for the tenant yet. Several instances, the queue, stopping, reload, restart, metrics. *It uses nothing when nobody
   calls it.* This meets the goal of stage 2b.
5. **Calls out.** *Built on 2027-01-02.* `allow_http` through the gate. *A function can call an API, and nothing else.* The check of
   addresses for WebAssembly comes with it.
6. **From goodshed, in trainset.** *Built on 2027-01-02.* Tokens, lists for several processors, cleaning up; `trainset` sets up turntable,
   and only turntable gets the socket. *`docker push`, then call it.*
7. **Harder walls.** gVisor in the ordinary engine, set up by trainset, with all escape attempts. *A mistake in
   the kernel alone no longer gives the machine.* This comes before tenants who do not trust each other. *Built so far:*
   trainset and turntable work with gVisor if the owner has installed it, and both are tested with it.
8. After version 1: microVMs, adopting instances, other protocols out, and [faster first calls](#faster-first-calls).

## Decided on 2026-12-28

1. **turntable alone holds the engine** ([ADR 16](../adr/0016-turntable-holds-the-engine.md)). roundhouse never gets the
   socket.
2. **runc first, with all settings above, only for code the owner trusts.** gVisor follows in step 7, before
   tenants who do not trust each other share a platform. *An engine without root was part of this until
   2027-01-02; see [why](#why-gvisor-in-the-ordinary-engine).*
3. **turntable has its own repository** and version, and stays small enough to review easily.
4. **A function may not reach internal addresses, even if it lists them.** Only the owner can allow single ones, in
   turntable's config. The same rule then holds for WebAssembly, which changes what works today.
5. **Instances are stopped when roundhouse restarts.** An update costs each function one start.
6. **Our own few requests to Docker,** on hyper, and no new library for them.
