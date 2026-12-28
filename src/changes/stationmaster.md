# stationmaster changes

What changed in stationmaster and why, newest first.

## 2026-12-28: goodshed's actions, and tokens for other tools

stationmaster is ready for [goodshed](../design/goodshed.md#who-may-do-what).

- **Policies can name `goodshed:PullImage`, `goodshed:PushImage` and `goodshed:DeleteImage`,** and goodshed can connect
  like the other components.
- **`stationmaster token --for <component>`** prints a token of your account, for tools that cannot sign one, such as
  `docker login`. It lasts an hour for goodshed and a minute for the others.
- **In a new tenant,** `developer` may do everything in goodshed and `viewer` may pull. Whoever may push decides
  what a function does once its code is deployed.

**Tenants that are there already keep their policies.** Add `goodshed:*` to `developer` and `goodshed:PullImage` to
`viewer` where that is wanted.
[Pull request](https://github.com/marshalyard/stationmaster/pull/3)

## 2026-12-27: Components connect

roundhouse and pointsman can now be registered with their public key, as a `Component`. Each connects to
stationmaster and receives the policies that concern it, and every later change. An operator sees whether
it is connected and which policies it could not read.

After a backup is restored, components keep the permissions they have until an operator accepts the older
ones, with `stationmaster restored` and `stationmaster accept`. The backup now also holds the private key
that components trust, so it has to be kept secret.

A change takes 3 ms with 1,000 policies, as before, measured on an x86_64 Mac.
[Pull request](https://github.com/marshalyard/stationmaster/pull/2)

## 2026-12-27: The first version, on its own

stationmaster stores tenants, users, groups, roles, accounts, policies and an operator's limits, and
decides who may change them with the same policies. `stationmaster apply` sends a YAML file, and
`stationmaster explain` says why something is allowed or refused. Every change is recorded with who made
it, and what was there before.

This is step 3 of the [design](../design/stationmaster.md#delivery-order). roundhouse and pointsman do not
ask it yet, and people cannot sign in yet: an operator has a key, and is named on the machine itself.

What was simplified: a user gets policies only through groups, and the policies `admin`, `developer` and
`viewer` are ordinary ones that each tenant gets a copy of.

A change takes 3 ms with 1,000 policies, and the program uses 7 MB of memory after the example. Both are
measured on an x86_64 Mac. A Raspberry Pi has not been tested.
[Pull request](https://github.com/marshalyard/stationmaster/pull/1)
