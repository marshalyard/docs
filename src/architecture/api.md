# API conventions

Status: **decided on 2026-12-28**. Every component that is managed over HTTP follows these. They describe what
[stationmaster](../design/stationmaster.md#api-and-storage), the first one, does already, and add what
[signalbox](../design/signalbox.md) needs. [Below](#who-deviates-today) is where today's components differ.

## Two kinds of address

| | For | Examples | Version in the path |
|---|---|---|---|
| **Managing** | people, `yard`, yardmaster, other components | `/v1/tenants/shop/function/resize` | yes |
| **Using** | events, calls and images | `/tenants/shop/events`, `/functions/resize`, `/v2/shop/resize/…` | no, or as the standard behind it says |

Addresses for using something follow CloudEvents, plain HTTP or the OCI standard, and stay as they are. The rest of
this page is about managing, except for tokens, names and status codes, which are the same for both.

Each component also has `/healthz`, `/readyz` and `/metrics`, which need no token.

## Things

Everything that is managed is a **thing** with a tenant, a kind and a name.

| Request | |
|---|---|
| `GET /v1/tenants/{tenant}/{kind}/{name}` | one |
| `GET /v1/tenants/{tenant}/{kind}` | all of a kind, in the order of their names |
| `PUT /v1/tenants/{tenant}/{kind}/{name}` | make or replace it |
| `DELETE /v1/tenants/{tenant}/{kind}/{name}` | delete it |
| `GET /v1/tenants/{tenant}/changes?after={revision}` | who changed what, and when |
| the same without `/tenants/{tenant}` | what belongs to the installation and to no tenant |
| `POST …/{name}/{verb}`, or `POST /v1/{verb}` | what is not a change of a thing, such as `accept` or `explain` |

- **Kinds are singular and in lower case:** `function`, not `Functions`.
- **The tenant is always named,** also `default`. Only addresses for using something may leave it out.
- **A `PUT` carries the whole thing.** What it leaves out gets its default, not the value from before. There is no
  `PATCH`: with small things, reading, changing and writing back is simple, and nobody has to guess what a part means.
- **Anything can be sent again.** The same `PUT` twice changes nothing the second time, and gets no new revision. A
  `POST` must be safe to repeat too, or say in its documentation that it is not.
- **What another thing names cannot be deleted** (`409`). Deleting what is gone is a `404`, which `yard` counts as done.

A body is the fields of the thing, in JSON. The answer wraps them:

```json
{
  "name": "roundhouse:shop:function/resize",
  "revision": 42,
  "spec": { "runtime": "wasm", "code": "resize@sha256:4b1d…" },
  "status": { "state": "live" }
}
```

`spec` is what someone asked for, and `status` what became of it. `status` is only there if there is something to say,
and is ignored in a `PUT`. Secrets in a `spec` are never given back.

**In a file**, the same thing is flat, and several are separated by `---`. This is the form of `apply`, in any
component:

```yaml
kind: Function
tenant: shop
name: resize
runtime: wasm
code: resize@sha256:4b1d…
```

The kind starts with a capital letter there, as in other tools. No two components have the same kind, so one file can
hold policies and functions.

## Revisions, and two people at once

Each change gets the next number of the component's database, its **revision**. A thing carries the revision of its last
change.

By default the last `PUT` wins. That is right for `apply`, where a file says what should be. Whoever shows a thing to
a person who edits it, as yardmaster will, sends `If-Match: "42"` with the revision that was shown. If it has changed
since, the answer is `412` and nothing happens. This is [standard
HTTP](https://www.rfc-editor.org/rfc/rfc9110.html#name-if-match); the answers then carry the revision as `ETag` too.

## Lists

A list is a JSON array of whole things. One answer has at most 1,000. If there are more, a
[`Link`](https://www.rfc-editor.org/rfc/rfc8288.html) header with `rel="next"` has the address of the rest, as in the
[registry's standard](https://github.com/opencontainers/distribution-spec/blob/main/spec.md). A client that does not
know about it still gets something it can read.

Listing needs the same `Read…` action as reading one, on the kind without a name: `roundhouse:shop:function`. So a
policy for `roundhouse:shop:function/*` can read each, but not list them; `roundhouse:shop:*` can do both.

## Status codes

| Status | Means | Trying again helps |
|---|---|---|
| `200`, `201`, `204` | done; `201` if it is new, `204` without a body | |
| `202` | taken, and not finished | |
| `400` | something is wrong with the request, and the answer says what | no |
| `401` | who is asking is not known: no token, or not a valid one | no |
| `403` | known, and not allowed, or over a limit of the tenant | no |
| `404` | there is no such thing | no |
| `409` | something else is in the way, such as a thing that names this one | once that has changed |
| `412` | it changed in the meantime | after reading it again |
| `413` | too large | no |
| `429` | too many at once; `Retry-After` says when | yes |
| `5xx` | the component's problem | yes |

- pointsman sends an event again after `408`, `429` and `5xx` only. So a problem that passes by itself **must not**
  get another `4xx`. That is why a component without policies answers `503`, not `401`.
- `401`, `403` and `404` come in this order: a stranger learns nothing, and someone without permission does not learn
  whether the thing exists.
- **An error is one line of plain text** for a person. It names what is wrong and, if possible, what to do. Programs
  decide by the status. If yardmaster later needs more, such as which field is wrong, it can ask for [problem
  details](https://www.rfc-editor.org/rfc/rfc9457.html) with `Accept`, and everyone else keeps the text.

## Tokens

- Send it as `Marshalyard-Token`, or as `Authorization: Bearer`. roundhouse and gatehouse take only the first, as the
  second belongs to the function.
- A token names whom it is for, and other components refuse it. It says who, never what they may do.
- `401` comes with `WWW-Authenticate`, as [HTTP
  requires](https://www.rfc-editor.org/rfc/rfc9110.html#name-401-unauthorized).

[More](../design/stationmaster.md#proving-who-you-are).

## Names

`<component>:<tenant>:<kind>/<name>`, as in [stationmaster](../design/stationmaster.md#names). The component is the
one that **owns the kind of thing**, not the one that stores it: a function is `roundhouse:shop:function/resize`,
although signalbox keeps it.

Names of tenants, functions, destinations and other new kinds are up to 63 lower-case letters and digits, with `-`
between them. This fits in a path, a DNS name, a file name and a repository in goodshed. Names cannot be changed; make
a new thing instead.

## Limits

Every component has a limit on the size of a body, on the time that it takes to arrive, and on connections. Reaching
one is `413`, `408` or a wait, never a crash. A thing has at most 256 KiB.

## Versions

**Of the API.** `v1` changes only in ways that no client notices: new kinds, new fields that may be left out, new
values in answers. A client must ignore fields in an answer that it does not know. A component **refuses** fields in a
request that it does not know, so that a typing mistake is found. Anything else needs `/v2`, next to `/v1` for as long
as something uses that.

So **update the component before its clients**. A thing that uses a new field is refused by an older component, with the
reason, and what was there before goes on.

**Of what components tell each other.** The connection over which signalbox and stationmaster send changes has the
same two rules, and refuses only the one item that it does not understand.

**Of config files.** They have no version number. An old setting keeps working for at least one minor release, with a
warning that names the new one. Unknown settings stop the start, and reject a reload.

**Of what is on disk.** A component reads what its last release wrote, and changes it when it starts. It need not read
what a newer one wrote. So going back needs a [backup](../design/trainset.md#versions-and-updates).

## Who deviates today

| | Difference | Proposal |
|---|---|---|
| stationmaster | lists are never cut off, and `changes` gives 100 without saying that there are more | fix with `Link`; nothing breaks |
| stationmaster | no `If-Match` | add it with yardmaster, the first to need it |
| stationmaster | allows names with capital letters, `_` and `.`, of any length | accept what exists |
| stationmaster | goes on with a tenant called `-shop` or `shop-` from before, which can have no repository in goodshed | accept: new ones are refused |
| pointsman, roundhouse | allow such names in their file. pointsman warns, and roundhouse will with its next version of telegraph | refuse them in a later version |
| pointsman, roundhouse | no API for managing; a file does it | accept: signalbox has it, and the file is for using them alone |
| pointsman | `422` when no route matches | accept: it is about the event, not a thing |
| goodshed | `/v2` paths, errors in JSON, no tenant in the path for `default` | accept: the registry's standard decides |
| goodshed | names up to 128 characters, with `.` and `_` | accept: they are common in registries. Functions pushed with `yard` use the shorter form |
