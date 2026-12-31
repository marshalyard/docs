# goodshed changes

What changed in goodshed and why, newest first.

## 2026-12-31: lines wait until logbook knows goodshed

Lines that logbook turned away for this are sent again instead of being dropped. [Pull request](https://github.com/marshalyard/goodshed/pull/10)

## 2026-12-31: goodshed's own lines go to logbook

New `logbook:` setting. A push or delete is a line about its repository, so a tenant can read who did it.
[Pull request](https://github.com/marshalyard/goodshed/pull/9)

## 2026-12-30: A deleted tenant's folder is removed

Step 5 of [deleting a tenant](../design/tenant-deletion.md#delivery-order): goodshed refuses every request for a deleted
tenant, waits for those still running, and removes its folder with images, files and uploads. No released stationmaster
tells of a deletion yet. [Pull request](https://github.com/marshalyard/goodshed/pull/8)

## 2026-12-28: TLS and backups

goodshed now comes with two examples that its tests use, for the last step of the
[delivery order](../design/goodshed.md#delivery-order). goodshed itself did not change.

- **TLS:** a config for Caddy that other machines can push and pull through. Large files pass while they arrive, and only
  the registry can be reached, not the metrics. CI pushes a layer of 300 MB with Docker, which trusts the certificate as on
  another machine.
- **Backups:** a script that copies everything while goodshed runs. It asks SQLite for a copy of each database first, as
  simply copying one that is in use can give a broken one, and then copies the files. A test pushes meanwhile, starts goodshed
  from the copy, and pulls every image.

[Pull request](https://github.com/marshalyard/goodshed/pull/7)

## 2026-12-28: Some of the disk stays free

Pushes stopped only once the disk was full. A full disk also stops the deleting that makes space, because the database
has to write that down. Now pushes get `503` while [1 GiB is still free](../design/goodshed.md#limits), or what
`limits.keep_free` says. Pulling, deleting and cleaning go on.

- It is checked while bytes arrive, and before, if the client says how much it sends. An upload that was stopped can
  go on later.
- `goodshed_free_bytes` shows how much is free, so an alarm can come before that.
- **New dependency:** `rustix`, which asks the system for the free space. It was used for tests already.

**On a disk with less than 1 GiB free, pushes stop with this update.** Lower `limits.keep_free` there.
[Pull request](https://github.com/marshalyard/goodshed/pull/6)

## 2026-12-28: Limits on space

Whoever could push could fill the disk, and leave no space for the other tenants. Now there are
[limits](../design/goodshed.md#limits), which the config can change:

- **5 GiB for each tenant,** counted while bytes arrive, so that many uploads at once cannot pass it together. More gets
  `403`, with a text that says how much is left.
- **2 GiB for one file.** A larger one gets `413`, before it is sent if the client says its size.
- **16 requests at once** in which one tenant sends something. More get `429`.

An upload that goes over a limit is over, and gives its space back at once. What someone deletes makes space only once
nothing has used it for 24 hours.

**A refused client now learns why.** goodshed closed the connection while the client was still sending, and often it
only saw a reset. Now goodshed goes on reading for up to 5 seconds.

**If a tenant has more than 5 GiB already,** nothing is deleted, but it cannot push. Raise `limits.tenant` before
updating.

**Not built yet:** stopping pushes while 1 GiB of the disk is still free. Until then, pushes get `503` only once
the disk is full.
[Pull request](https://github.com/marshalyard/goodshed/pull/5)

## 2026-12-28: stationmaster decides who may do what

Until now, one password let its holder do everything. With a `stationmaster` section in the config,
[policies](../design/goodshed.md#who-may-do-what) decide on every request, and tenants cannot reach each other's
code.

- **Three actions:** `goodshed:PullImage`, `goodshed:PushImage` and `goodshed:DeleteImage`, on a repository such as
  `goodshed:shop:repository/resize`.
- **`docker login` takes a token** that is valid for an hour:
  `stationmaster token --for goodshed | docker login goodshed.example -u token --password-stdin`.
- **A function may pull the code of its own tenant** without a policy. This is for roundhouse, which does not fetch from
  here yet.
- **A refusal does not say whether there is such a repository,** and the log says who pushed and deleted.
- goodshed goes on with its copy of the policies while stationmaster is down.

A config with only a password works as before. One with both is refused, as the password would go past every policy.

**Limits on space** come next, in a change of their own. Until then, whoever may push can fill the disk.
[Pull request](https://github.com/marshalyard/goodshed/pull/4)

## 2026-12-28: Deleting, and cleaning up

Tags, images and files can be deleted. Until now goodshed could only grow.

- Deleting a tag leaves its image. Deleting an image takes its tags with it.
- What another image needs cannot be deleted before that image. The standard's own tests accept this.
- Once an hour goodshed deletes files that no image has used for 24 hours, and that nobody uploaded or asked for in
  that time. Pushing can go on meanwhile, and so can pulling.
- Uploads that nobody went on with for 24 hours go too, and so do files that a crash left behind.

One test pushes, uses and deletes the same files while cleaning never stops, and checks that every image that was
accepted is complete.

Storage from the version before is converted at the first start. An older goodshed cannot read it afterwards.
There are still no limits on space, and one password is for everyone, so goodshed stays on its own machine. This is
step 3 of the [design](../design/goodshed.md#delivery-order).
[Pull request](https://github.com/marshalyard/goodshed/pull/3)

## 2026-12-28: Pushing images

`docker push` now works, and so do uploads by other tools that follow the OCI standard.

- What was answered with `201` is on disk, and still there after a crash.
- An upload that broke off goes on where it stopped, also after goodshed was restarted.
- What arrives with another digest than the client said is thrown away. An image is refused if one of its files
  is missing.
- A file is taken over from another repository without uploading it again, but only within a tenant.
- Images that say something about another one, such as signatures, can be listed. goodshed does not check
  signatures.
- A client that goes silent is disconnected after 30 seconds. This also ends the known limit of the first step.

All of the standard's own tests that concern reading and pushing run with every change, and none fails. Two of
them are skipped, because they ask for a range that ends before it begins, which goodshed ignores.

Nothing can be deleted yet, not even uploads that nobody goes on with, and there is no limit on space. So goodshed
is still only for its own machine. This is step 2 of the [design](../design/goodshed.md#delivery-order).
[Pull request](https://github.com/marshalyard/goodshed/pull/2)

## 2026-12-28: Reading images

The first part of the platform's registry. goodshed hands out images, files and tags in the way the OCI
standard describes, so `docker pull` works. Nothing can be pushed to it yet: so far only tests put images
there.

- One password protects everything. Without it, goodshed only starts if it listens on its own machine.
- Each tenant has its own folder and SQLite database, so one tenant's files are never found through another's
  name.
- Files are sent in small pieces, and a client can ask for a part of a file to continue a download.
  While eight clients each pulled a file of 1 GiB, goodshed used about 6 MB of memory, on an x86_64 Mac.
- The standard's own tests for reading pass, and run in CI with every change.

Known limit: a client that stops reading in the middle of a file keeps one of 128 connections. Push needs a
limit on silence too, and both come with it.

This is step 1 of the [design](../design/goodshed.md#delivery-order).
[Pull request](https://github.com/marshalyard/goodshed/pull/1)
