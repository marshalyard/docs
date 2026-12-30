# Deleting a tenant

Status: **built**; decided on 2026-12-30.

## Purpose

Deleting a tenant removes what it had. Today stationmaster deletes its own record once nothing of its own is left in the
tenant, and knows nothing of the other components. Functions, subscriptions, code, waiting events and usage stay, and a
new tenant of the same name gets all of it, with the secrets that roundhouse has for that name.

```
$ stationmaster delete tenant shop
This removes the tenant shop for good: its accounts, groups, roles and policies, functions,
subscriptions, code, waiting events, dead letters and usage. The name cannot be used again.
Type the name of the tenant to go on: shop
waiting for  signalbox, pointsman, goodshed
deleted      shop

Still yours to remove: variables that start with TENANT_SHOP__ in the files of roundhouse,
and functions or destinations of this tenant that are written in the config of roundhouse or pointsman.
```

**Goals**

- One confirmed command removes everything that the platform keeps for a tenant.
- It finishes, also if a component is down or restarts half way.
- What is deleted stays deleted, and no new tenant ever gets any of it.

**Not goals:** undoing a deletion other than by restoring a backup, a time in which it can be taken back, and keeping a
copy of the tenant's data.

## Approaches

| | For | Against |
|---|---|---|
| A. Only never use a name again | one small change | everything stays, and functions and deliveries go on |
| **B. Each component removes its own part** | nothing is left; each part knows its own files | a change in several components |
| C. stationmaster asks the others, and deletes only an empty tenant | nothing is removed that someone did not remove | stationmaster, which all depend on, would depend on them; the user does the work |

**B**, together with A.

## How it goes

1. **Confirmed.** `DELETE /v1/tenant/shop?confirm=shop`, which takes `stationmaster:DeleteTenant`. Without the name in
   `confirm` it is refused. `stationmaster delete tenant` asks for it at the terminal.
2. **Closed.** stationmaster removes the tenant's accounts, groups, roles, policies and limit, so none of them can
   sign in any more, and refuses to make anything in it. The tenant is `deleting`.
3. **Told.** stationmaster sends signalbox, pointsman, goodshed and logbook one more item, `deletion/shop`, over the connection
   that already brings them the permissions.
4. **Removed.** Each removes its part and reports `working`, then done. These reports exist already.
5. **Gone.** When every one that is registered has said done, the tenant is gone. Until then `GET` shows what it waits
   for, and why.

| Component | Removes |
|---|---|
| signalbox | subscriptions, then functions, as if each had been deleted, so roundhouse and pointsman let go of them; then usage |
| pointsman | what waits for the tenant's destinations, their retries and dead letters, **without delivering**; then its destinations |
| goodshed | the tenant's folder: images, files, uploads |
| logbook | the lines of the tenant, and it takes no more of them |
| roundhouse | nothing of its own. signalbox takes its functions, and what it had fetched expires |

## What stays

- **Users,** who belong to the whole installation. They are no longer in any group of the tenant.
- **The record of changes** in stationmaster and signalbox: who did what, including the deletion. It is how the name is
  known to have been used.
- **Backups** made before, until they are thrown away.
- **Events in pointsman's log**, which all tenants share. They are never delivered, and go when their part of the log
  does.
- **What someone wrote into a file:** `TENANT_SHOP__…` variables, and functions or destinations of the tenant in the
  config of roundhouse or pointsman. The command says so.

The tenant `default` cannot be deleted.

## Staying deleted

stationmaster goes on sending `deletion/shop` for good. So a component that was off, or is restored from an older backup,
removes it then. signalbox refuses to declare anything in a deleted tenant, and drops usage that arrives for it late.

## When things fail

| What | Then |
|---|---|
| A component is down | the tenant stays `deleting` until it is back. Nothing else waits |
| A component restarts half way | it gets the item again and goes on |
| A component is of an older version | it refuses the item, and the deletion waits and says so. The item holds a field that older versions do not know, as an empty one would be taken as done |
| A component was removed for good | removing its registration ends the wait for it |
| stationmaster is restored from before the deletion | the tenant is there again, with what the components no longer have. Restore the whole platform, as trainset does |

## Testing

- Each component: what the tenant had is gone, and another tenant's is untouched, also with a name that begins the same.
- Without `confirm`, with another name, and without the permission: nothing changes.
- A deleted name cannot be used again, also after stationmaster restarts.
- A component that is down, one that restarts half way, and one of an older version.
- End to end: delete a tenant with a function, a subscription and waiting events.

## Delivery order

Each is a pull request of its own.

1. **stationmaster:** a name that was a tenant's cannot be used again. *A new tenant can no longer get the old one's
   things.*
2. **telegraph:** a component learns of a deletion, and says when it is done.
3. **signalbox**, 4. **pointsman**, 5. **goodshed:** each removes its part.
6. **stationmaster:** delete with confirmation, send the deletion, and wait.
7. **trainset:** the new versions and the end-to-end test.

## Decided on 2026-12-30

1. **Waiting events are thrown away,** although deleting one subscription delivers them first. A receiver that keeps
   failing could hold the deletion up for an hour.
2. **The record of changes is kept.**
3. **There is no time to take it back,** as the platform has one person.
