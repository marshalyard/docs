# goodshed

Status: **every step of the [delivery order](#delivery-order) is built.** Every number
is a starting guess.

## Purpose

goodshed is the platform's registry: it keeps the code of functions, whatever they are written for, and
hands it out by its digest. It does what ECR does on AWS. It is [stage 3b](../roadmap.md), before functions in
containers, which cannot work without one.

**Decided**

- We build it ourselves, on the
  [OCI distribution specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md), and code
  is named by its digest ([ADR 12](../adr/0012-own-registry.md)).
- `docker login` takes a signed token that is valid for one hour.
- Tenants never share files on disk.
- Files that nothing uses are deleted after 24 hours. Images are deleted only by someone who asks for it.

Everything else here is a proposal.

**Goals**

- `docker push` and `docker pull` work, unchanged.
- WebAssembly and container images are pushed, permitted, counted and deleted in the same way.
- What roundhouse runs is exactly what was deployed.
- Functions that a machine already has keep running, and start again, while goodshed is down.
- It never has to stop, or refuse pushes, to clean up.

**Not goals for now:** public images that need no sign-in, copying from other registries, scanning for
vulnerabilities, checking signatures, several goodsheds sharing one store, and a web page.

## The big picture

```
docker, wkg, CI ---push---> goodshed ---> files, named by digest  \  one folder
                               |          SQLite: names and tags   /  for each tenant
                               |
                               +--- its own copy of the policies <--- stationmaster

pointsman ---> roundhouse ---fetch by digest, once---> goodshed
                   |
                   +--- keeps the code, checks it against the digest, compiles it
```

### Words

| Word | Meaning | Example |
|---|---|---|
| Repository | the versions of one thing | `shop/resize` |
| File ("blob" in the standard) | bytes, named by their digest | a layer, or a `.wasm` file |
| Image ("manifest" in the standard) | a small JSON document that lists files | one version of `resize` |
| Tag | a name for an image, which can move | `v2` |
| Digest | a hash of the content, which cannot | `sha256:4b1d…` |

An image is anything that can be pushed, so a WebAssembly function is one too.

## Names

`goodshed.example/shop/resize:v2` is the tag `v2` of `resize`, which belongs to the tenant `shop`.
`goodshed.example/resize` has no tenant in it, so it belongs to `default`, as everywhere else.

- A name has one or two parts. `shop/web/resize` is refused, because the names of
  [resources](stationmaster.md) have no `/` inside them. This can be allowed later, but not taken back.
- Policies name a repository as `goodshed:shop:repository/resize`.
- goodshed has no list of tenants. A tenant's folder is made by the first push that a policy allows.

## Who may do what

| Action | Allows |
|---|---|
| `goodshed:PullImage` | reading images, files and tags |
| `goodshed:PushImage` | uploading files, pushing images, and setting or moving a tag |
| `goodshed:DeleteImage` | deleting images, tags and files |

A push also reads, to skip what is already there. So whoever pushes needs both of the first two.

**Whoever may push can decide what a function does,** once that code is deployed. The documents and the policies
that a new tenant starts with have to say so.

**A function may pull from its own tenant without a policy.** roundhouse fetches the code in the name of the
function, as `roundhouse:shop:function/resize`. Asking every tenant to write a policy for this would only be a
way to forget it. A deny still applies, and code of another tenant needs the policies of both, as
[usual](stationmaster.md#deciding).

This has a price. Once functions can call the platform themselves, a function can read all the code of its
tenant. So secrets do not belong in code, which holds for every registry.

### `docker login`

```sh
stationmaster token --for goodshed | docker login goodshed.example -u token --password-stdin
```

Docker keeps one password and sends it again with
[Basic authentication](https://github.com/moby/moby/blob/master/daemon/pkg/registry/auth.go). Here the password is
a token of ours, signed with the caller's own key. AWS does
[the same](https://docs.aws.amazon.com/AmazonECR/latest/userguide/registry_auth.html), with 12 hours.

- **Why an hour?** Our other tokens end after 60 seconds, and pushing a large image takes longer. A request that
  has begun is finished even if the token ends meanwhile. After an hour, log in again and push again; files
  that arrived are not sent twice.
- **Only for goodshed.** The hour is accepted only here, only from accounts, and only if the token names no
  other component. Everywhere else, 60 seconds remain the limit.
- **It says who, not what.** Policies are asked on every request. Removing the account or its policy ends its access at
  once, however long the token lasts.
- **It can leak.** Without a credential store, Docker writes passwords to a
  [plain file](https://docs.docker.com/reference/cli/docker/login/). Whoever takes one can act as that account on
  goodshed for up to an hour. A credential helper that makes a new token for each command would remove
  this, and could become part of `yard`.
- **People** use the same way once they can sign in. Their tokens last an hour already.
- The user name is not looked at. Other tools send the token as `Authorization: Bearer`, and components in
  `Marshalyard-Token`.

**Without stationmaster,** one password in the config lets its holder do everything, for whoever uses goodshed
alone. Without that either, goodshed refuses to start unless it listens only on its own machine.

### Encryption

Docker refuses a registry without TLS, except on
[the same machine](https://docs.docker.com/reference/cli/dockerd/#insecure-registries). At first, goodshed relies on
a proxy with TLS in front of it, as the other components do. Its README has a config for Caddy that is
tested with large layers, as many proxies refuse those or hold them back.

## Pushing

```
1. HEAD  a file          there already?  -> skip it
2. POST  an upload       -> an address for this upload
3. PATCH its bytes       written to disk as they arrive
4. PUT   with its digest  compared; then the file gets its name
5. PUT   the image       refused if a file that it lists is missing
```

- **Nothing is held in memory** but images, which are JSON of at most 4 MiB, the size that the standard asks
  registries to take.
- **The digest is computed while the bytes arrive.** If it differs from what the client says, the upload is thrown away
  and nothing appears under that name.
- **`201` means that it is on disk.** The file and its folder are synced before the database learns of it.
- **An upload can go on** after a lost connection or a restart of goodshed. The size of the unfinished file
  says where. After a restart, what is there is hashed again.
- An unfinished upload is deleted after 24 hours without new bytes.
- **An image is stored byte by byte as it came,** because its digest depends on that. Media types that goodshed
  does not know are accepted, as the standard asks.
- **Taking a file over from another repository** ("mounting") works within a tenant, for callers who may pull from
  there. In any other case the client is asked to upload it, without saying whether the file exists.

SHA-256 and SHA-512 are supported, which the standard's tests use.

### WebAssembly

A function is stored as the
[CNCF's guidance](https://tag-runtime.cncf.io/wgs/wasm/deliverables/wasm-oci-artifact/) describes: an image with one
file of the type `application/wasm`, and a config that says what it imports and exports.
[wkg](https://github.com/bytecodealliance/wasm-pkg-tools) implements it. `yard` will do it when a
function names a local file.

goodshed does not look into the code. roundhouse does, and refuses what it cannot run.

## Storage

```
/var/lib/goodshed/
  identity.key                its private key
  tenants/
    shop/
      goodshed.db             repositories, images, tags, and what uses which file
      files/sha256/4b/4b1d…   each file once
      uploads/                not finished yet
```

**One folder for each tenant, with its own database.** [ADR 11](../adr/0011-shared-pointsman.md) asks that a tenant
can move to an instance of its own. Here that means moving a folder. One tenant's pushes also do not
wait for another's, as SQLite allows one writer for each database.

**The price is space.** A base image that ten tenants use is stored ten times. Sharing it would need a guard on
every request: otherwise a tenant could learn what others have, or obtain a file by only naming its digest.

**The order of writing** makes a crash harmless. A file is complete under its name before the database lists it,
and is taken off the list before it is deleted. The worst that a crash leaves is a file that nobody lists. The
cleaning finds it.

**A backup** copies the database first and the files after, while goodshed runs. SQLite makes the copy of the
database, as [copying its files](https://www.sqlite.org/howtocorrupt.html) while it is in use can break it. A file that is no longer used
stays for 24 hours, so every file that the copied database lists is still there if copying takes less than that.

## Deleting

**What people delete.** Deleting a tag leaves its image. Deleting an image takes its tags with it. Both are gone
from the next request on, as the standard asks. Images without a tag stay, because a function may still run
one by its digest, and rolling back needs them.

**What goodshed deletes.** A file goes when two things hold: no image in any repository of the tenant uses it, and
nobody uploaded it, or asked whether it is there, in the last 24 hours.

The second matters because files arrive before the image that uses them. Without it, cleaning
could take a file away between step 1 and step 5 of a push. The registry that Docker began has to be
[read-only or stopped](https://distribution.github.io/distribution/about/garbage-collection/) for this reason.

```
HEAD a file, or upload it    ->  its 24 hours begin again
its last image is deleted    ->  its 24 hours begin
cleaning, once an hour       ->  asks both questions and unlists the file in one
                                 transaction, then deletes it
```

- A push that needs a file at that very moment finds it either listed, and its 24 hours begin again, or gone, and
  uploads it. Deleting and naming a file with the same digest wait for each other.
- If a push takes more than 24 hours, its image is refused with `MANIFEST_BLOB_UNKNOWN`. Pushing again sends what
  is missing.
- **Deleting a file by hand** is refused with `405` while an image uses it, or that image would break. The same holds
  for an image that a list of images needs. The standard's tests accept that.

**goodshed does not know what is deployed.** Someone can delete an image that a function still runs. Machines
that have the code go on, and a new machine cannot start it. signalbox knows which digests are in use, so `yard`
can warn once it exists.

## Limits

| Limit | Default | When reached |
|---|---|---|
| Space for a tenant, unfinished uploads included | 5 GiB | `403` with `DENIED`, and a text that says why |
| Size of one file | 2 GiB | `413` |
| Size of one image document | 4 MiB | `413` |
| Uploads at once, for a tenant | 16 | `429` with `Retry-After` |
| Time without any new bytes | 30 s | the connection ends; the upload can go on |
| Free space left on the disk | 1 GiB | every push gets `503`; pulls go on |

- A file counts once for a tenant, however many images use it. It counts in whole blocks of 4 KiB, or endless empty
  uploads would cost nothing.
- An upload that goes over a limit is thrown away. Otherwise it would hold the space for 24 hours, and nobody could
  finish it.
- Space is counted while bytes arrive, not at the end. Otherwise many uploads at once could pass
  the limit together.
- A tenant that is over its limit can still pull and delete. The space comes back 24 hours after deleting. That
  is surprising, so the documentation says it.

## roundhouse fetches code

```yaml
registries:
  goodshed.example:
    sign_for: goodshed          # send our own token; never for a registry outside
    # plain_http: true          # without TLS, inside a private network
functions:
  resize:
    runtime: wasm
    component: goodshed.example/shop/resize@sha256:4b1d…
```

- **A digest is required.** A tag could mean other code tomorrow. `yard` and signalbox turn a tag into a digest
  when a function is deployed.
- **A path still works,** and so does any other registry that follows the standard.
- **`sign_for` is a choice for each registry,** for the same reason as in
  [pointsman](stationmaster.md#deliveries): whoever receives a token can use it on goodshed for a minute.
- **Fetched once for each tenant.** The code is kept in roundhouse's storage under its digest, and is compared with
  it each time it is read. Another tenant that names the same digest does not get it from there: goodshed is asked.
  A policy that is taken away later does not remove code that is there already.
- **Deleted some time after no function uses it,** like [compiled functions](../adr/0012-own-registry.md), which are
  still made on each machine.
- **goodshed is down:** functions whose code is there start as usual. One whose code is missing cannot be loaded,
  which stops the start or rejects the reload, as a missing file does today.
- The size of what is fetched is limited, 64 MiB for WebAssembly, before it is written.
- **Redirects are not followed,** so a token never goes to another server. goodshed sends none. Registries that keep
  their files elsewhere do, and cannot be used yet.

## When things fail

| What | Then |
|---|---|
| goodshed is down | functions run and start from the code each machine has; nobody can push or deploy new code |
| stationmaster is down | pushes and pulls go on, with the last copy of the policies |
| The disk is full | pushes get `503`; pulls and deletes go on |
| Power is lost during a push | what was answered with `201` is there; the rest is sent again |
| A file is damaged on disk | roundhouse and Docker notice it by the digest. `goodshed verify` finds all such files |
| goodshed's data is lost | restore a backup, or push again. The same content gets the same digest |

## Threats

| Threat | Answer |
|---|---|
| Reading another tenant's code | the policies, and separate folders. Without permission the answer is `403`, whether the repository exists or not |
| Learning what others store | files are looked up only within a tenant |
| Replacing code that runs | functions name a digest, so moving a tag changes nothing |
| A path hidden in a name or digest, such as `../` | both are checked against the standard's rules before they become part of a path |
| Filling the disk | limits for each tenant, counted while bytes arrive |
| Slow uploads that hold connections | uploads are limited for each tenant, and end after 30 s without bytes |
| A browser that opens a pushed file as a page | sent as plain data, with `X-Content-Type-Options: nosniff` |
| Someone on goodshed's machine changes a file | the digest no longer fits. Whoever deploys by tag trusts goodshed, though |

**Signed code** is not checked yet. goodshed can already store signatures next to an image, because the standard's
list of [referrers](https://github.com/opencontainers/distribution-spec/blob/main/spec.md#listing-referrers) is part of
the first version. Checking them would be roundhouse's part, and needs a design of its own.

## Operating it

`/healthz`, `/readyz` and `/metrics`, traces, a clean stop and a config file with `goodshed check`, as in the
other components. Counted for each tenant: space used, pushes, pulls, refused requests, and bytes sent. Every push
and delete is logged with who did it and the digest.

## Parts

It is written in Rust, on [telegraph](../changes/telegraph.md), in one binary.

| Part | From |
|---|---|
| Hashes | `ring`, which telegraph already uses |
| Database | `rusqlite`, as in stationmaster |
| The API of the standard | our own; it is what there is to learn here |

telegraph needs three additions:

1. **Requests and answers as streams** (built), with a limit on silence instead of a fixed time.
2. **Tokens for an hour,** where a component allows them for accounts.
3. **The rule for functions** that pull from their own tenant.

roundhouse needs a small client for fetching: two requests, for the image and for its file.

## Testing

- **The standard's own [tests](https://github.com/opencontainers/distribution-spec/tree/main/conformance)** in CI, from the
  first step, with more of them switched on as parts are added.
- **The real tools:** `docker login`, `push` and `pull`, and `wkg`.
- **Crashes:** stopped at each step of a push and a delete, then started again. Nothing that was answered with
  `201` may be missing, and nothing listed may lack its file.
- **Cleaning against pushing:** many pushes of the same files while images are deleted and the 24 hours are set to
  none. Every image that was accepted must be complete.
- **Between tenants:** each request of the standard, sent by someone from another tenant.
- **Rules broken on purpose,** as in the other components.
- **Measured:** memory while pushing a 1 GiB file, and idle memory, on a Raspberry Pi if there is one by then.

## Delivery order

1. **Pull** (built). The repository, storage, and reading images, files and tags. Tests put the content there.
2. **Push** (built). Uploads, going on after an interruption, images, tags and referrers. From here on `docker push`
   works, with one password.
3. **Delete** (built). By request, and cleaning.
4. **Tenants** (built). stationmaster's policies, `docker login` with a token, and limits.
5. **roundhouse fetches** by digest (built). This meets the goal of stage 3b.
6. **Release** (built): image, backup, and the documents for a proxy with TLS.

## Decided on 2026-12-27

| Question | Decision | Instead of |
|---|---|---|
| How does `docker login` work? | a signed token, valid for one hour | a permanent password, which is a second kind of secret to store, replace and lose |
| Do tenants share identical files? | no | sharing, which saves space but has to be guarded in every request |
| What is deleted automatically? | only files that no image uses, after 24 hours | also images without a tag, which could be what a function runs or rolls back to |

## Open questions

1. How much space should a tenant have by default? 5 GiB suits WebAssembly well, and a few container images.
