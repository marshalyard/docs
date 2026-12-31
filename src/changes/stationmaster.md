# stationmaster changes

What changed in stationmaster and why, newest first.

## 2026-12-31: lines wait until logbook knows stationmaster

Lines that logbook turned away for this are sent again instead of being dropped. [Pull request](https://github.com/marshalyard/stationmaster/pull/11)

## 2026-12-31: stationmaster's own lines go to logbook

New `logbook:` setting. logbook knows the lines by stationmaster's public key. [Pull request](https://github.com/marshalyard/stationmaster/pull/10)

## 2026-12-30: deleting a tenant waits for logbook

See [deleting a tenant](../design/tenant-deletion.md). [Pull request](https://github.com/marshalyard/stationmaster/pull/9)

## 2026-12-30: developers may search logs, and logbook connects

Part of step 4 of the [logbook design](../design/logbook.md#delivery-order). `admin` and `developer` of a new tenant have
`logbook:SearchLines`, and `viewer` does not. A tenant from before adds it to `developer`. [Pull request](https://github.com/marshalyard/stationmaster/pull/8)

## 2026-12-30: Deleting a tenant

Step 6 of [deleting a tenant](../design/tenant-deletion.md#delivery-order): `stationmaster delete tenant`, which asks
for the name, removes the tenant's accounts, groups, roles, policies and limit, tells signalbox, pointsman and goodshed,
and waits until each has removed its part. A tenant that still had things of its own used to be refused; a confirmed
deletion now takes them along. An older stationmaster cannot open the database once this one has. A component that is
older than the deletion holds it up and says so. [Pull request](https://github.com/marshalyard/stationmaster/pull/7)

## 2026-12-30: A tenant's name is used only once

The first step of [deleting a tenant](../design/tenant-deletion.md#delivery-order): a new tenant cannot have the name of
a deleted one, so it cannot get what other components still keep under it. [Pull request](https://github.com/marshalyard/stationmaster/pull/6)

## 2026-12-28: Shared code moved to telegraph

The code that talks to the API from the command line and the code that keeps the database are now in
[telegraph](telegraph.md), where signalbox uses them too. Nothing changes for whoever uses stationmaster, and an
existing database opens as it is.
[Pull request](https://github.com/marshalyard/stationmaster/pull/5)

## 2026-12-28: Ready for signalbox and gatehouse

Both check permissions with their own copy of the policies, like every component. stationmaster now knows them, so
that they can be built.

- **They can connect, and tokens can be meant for them.** gatehouse also signs for its routes, as pointsman does for
  its destinations.
- **signalbox receives the policies about what others run.** A component got only those that name its own actions.
  signalbox decides who may change functions, subscriptions and routes, whose actions belong to roundhouse, pointsman
  and gatehouse. It would have received none of these policies and refused everyone.
- **Policies can name the [new actions](../design/stationmaster.md#policies),** such as `gatehouse:PutRoute` and
  `signalbox:PutQuota`.
- **Making something public takes an administrator.** In a new tenant, `developer` can make routes and call them, but
  `gatehouse:OpenRoute` is only in `admin`. Webhooks to addresses outside the platform need `signalbox:OpenOutside`,
  which only operators have.
- **The name of a new tenant cannot start or end with `-`,** as it could have no repository in goodshed.
- **A `401` says how to sign in,** with `WWW-Authenticate`, as HTTP requires.

**Tenants that are there already keep their policies.** `admin` covers all new actions at once, as it covers everything
in its tenant, and `viewer` covers reading them. Add these to `developer` where that is wanted: `signalbox:Read*`,
`gatehouse:CallRoute`, `gatehouse:PutRoute`, `gatehouse:ReadRoute` and `gatehouse:DeleteRoute`. Policies of your own
with a `*`, such as `pointsman:*`, cover new actions too.

**A tenant that is called `-shop` or `shop-` goes on as before.** Its policies can change and its file can be applied
again. Names cannot be changed, so to use goodshed, make a new tenant.

roundhouse, pointsman and goodshed need no update.
[Pull request](https://github.com/marshalyard/stationmaster/pull/4)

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
