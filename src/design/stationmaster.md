# stationmaster

Status: **being built**: steps 1 to 4 of the [delivery order](#delivery-order) are done. Every number is a
starting guess, except where it says measured.

## Purpose

The stationmaster decides who may do what on the station. stationmaster is the platform's IAM:
it knows every person, component and function, and holds the policies that say what each may do. It
is [stage 3](../roadmap.md).

**Decided**

- Permissions follow the model of AWS IAM ([ADR 10](../adr/0010-iam-permissions.md)).
- Components sign their own short-lived tokens, people get theirs from stationmaster, and every
  component checks requests against its own copy of the policies
  ([ADR 9](../adr/0009-signed-identities.md)).
- People sign in with OpenID Connect, through Dex by default, and Cedar evaluates the policies
  ([ADR 3](../adr/0003-existing-security-components.md)).

Everything else here is a proposal.

**Goals**

- Every request to a component has a known caller, and is refused unless a policy allows it.
- Events and functions keep working when stationmaster is down.
- One place to answer "who can do this?" and "why was this refused?"
- Function code never holds a platform key or token.
- A component still works alone, with the single token it has today.

**Not goals for stage 3:** accounts for the users of applications built on the platform, encrypting
secrets, private networks, a web page, more than one stationmaster.

## The big picture

```
   person -- signs in --> Dex
      |                    |
      |            stationmaster: identities, policies, public keys
      |                    |
      |                    |  components connect, and receive
      |                    |  what concerns them
      |           +--------+---------+
      v           v                  v
   token --> pointsman --token--> roundhouse
             own copy              own copy
```

stationmaster is involved when someone signs in and when a policy changes. It is never asked about
a single event or call.

## Compared with AWS IAM

| AWS IAM | stationmaster | When |
|---|---|---|
| Account | tenant | stage 3 |
| User, group | the same | stage 3 |
| Access key | service account with its own key | stage 3 |
| Role, `AssumeRole`, `PassRole` | the same | stage 3 |
| Policy with allow, deny and conditions | the same, with fewer conditions | stage 3 |
| Resource-based policy | the same; needed across tenants | stage 3 |
| Managed policy | ready-made `admin`, `developer` and `viewer` | stage 3 |
| Organization policy | a limit that the operator sets on a tenant | stage 3 |
| Policy simulator | `explain` | stage 3 |
| CloudTrail | a record of every change, and a log line for every refusal | stage 3 |
| Permissions boundary, session policy | none | when asked for |

## Names

Everything that a policy can mention has one name, like an ARN:

```
<component>:<tenant>:<kind>/<name>

roundhouse:shop:function/resize
pointsman:shop:events
stationmaster:shop:role/order-worker
stationmaster::user/mira              no tenant: belongs to the installation
```

The first part is the component that owns this kind of thing. This also settles the resource names
that the [roadmap](../roadmap.md) wants before stage 3.

**In requests**, the `default` tenant needs no mention, so today's addresses keep working. Others are
in the path: `/functions/resize` is in `default`, and `/tenants/shop/functions/resize` in `shop`.

## Identities

| Identity | Belongs to | Proves who it is with | Gets permissions from |
|---|---|---|---|
| **User**, a person | the installation | signing in | groups, in each tenant separately |
| **Service account**, a program outside the platform, such as CI | a tenant | its own key | its policies |
| **Function** | a tenant | roundhouse, which signs for it | its role |
| **Delivery**, a pointsman destination or a gatehouse route | a tenant | the component, which signs for it | see [below](#deliveries) |
| **Component** | the installation | its own key | what its job needs, built in |

- A **group** holds users and accounts, so that policies are given to a team and not to each person. A
  user gets policies only this way.
- A **role** is a set of permissions that belongs to nobody. A function runs as one. A person can
  assume one for a while, and then has that role's permissions **instead of** their own.
- A user exists once and can work in several tenants. Each tenant decides what the user may do there.
- A user is recognised by the sign-in provider and its ID for them, never by email address, because
  an address can pass to someone else.

## Policies

```yaml
kind: Policy
name: run-orders
tenant: shop
statements:
  - effect: allow
    actions: ["roundhouse:CallFunction"]
    resources: ["roundhouse:shop:function/orders-*"]
  - effect: deny
    actions: ["roundhouse:*"]
    resources: ["roundhouse:shop:function/orders-refund"]
  - effect: allow
    actions: ["pointsman:SendEvent"]
    resources: ["pointsman:shop:events"]
    conditions:
      event.source: ["/shop/*"]
---
kind: Role
name: order-worker
tenant: shop
policies: [run-orders]
used_by: ["roundhouse:shop:function/orders-*"]
---
kind: Group
name: developers
tenant: shop
members: [mira]
policies: [developer, run-orders]
```

- `*` stands for any characters. It cannot stand for a tenant: a policy names its tenants in full.
- All conditions of a statement must hold; any value of one condition is enough.
- If a request does not state what a condition looks at, a deny applies and an allow does not. AWS skips
  the deny, which lets a mistake go unnoticed.
- A policy is checked when it is saved. An unknown action, condition or component is an error, so a
  typing mistake is found then and not when someone is let in or refused.

**Actions**, to start with. The component that owns the resource names the action; signalbox checks
the ones that change what is declared.

| Action | Checked by |
|---|---|
| `pointsman:SendEvent` | pointsman |
| `pointsman:PutSubscription`, `DeleteSubscription`, `ReadSubscription`; the same for `Destination` | signalbox |
| `roundhouse:CallFunction` | roundhouse |
| `roundhouse:PutFunction`, `DeleteFunction`, `ReadFunction` | signalbox |
| `goodshed:PullImage`, `PushImage`, `DeleteImage` | goodshed |
| `gatehouse:CallRoute` | gatehouse |
| `gatehouse:PutRoute`, `DeleteRoute`, `ReadRoute`, and `OpenRoute` to make one public; `PutHost`, `DeleteHost`, `ReadHost` | signalbox |
| `signalbox:PutQuota`, `DeleteQuota`, `ReadQuota`, `ReadUsage`, `ReadChanges`, `ReadComponent`, `AcceptComponent`, `OpenOutside` | signalbox |
| `stationmaster:Put…`, `Delete…` and `Read…` for each kind above | stationmaster |
| `stationmaster:AssumeRole` | stationmaster |
| `stationmaster:PassRole` | signalbox |

**Conditions**, to start with: `event.type`, `event.source` and `http.method`. With `event.source`,
only permitted senders can claim a source; today anyone with pointsman's token can claim any.

### Deciding

1. The caller is unknown, or its token is not valid: **refused**.
2. A limit that the operator set on the tenant forbids it: **refused**.
3. Any statement denies it: **refused**. A deny always wins.
4. Within one tenant, a policy of the caller **or** of the resource allows it: **allowed**.
5. Across tenants, a policy of the caller **and** one of the resource allow it: **allowed**.
6. Anything else: **refused**.

A resource's own policy is the same document with `principals`, and is attached to that resource.
Two tenants therefore both have to agree before anything crosses between them, as
[ADR 7](../adr/0007-tenants.md) requires.

```yaml
kind: Policy
name: shop-may-invoice
tenant: billing
attached_to: "roundhouse:billing:function/invoice"
statements:
  - effect: allow
    principals: ["stationmaster:shop:role/order-worker"]
    actions: ["roundhouse:CallFunction"]
```

A principal is a caller, one of its roles or groups, or a whole tenant, as `stationmaster::tenant/shop`. It
is always a full name, without `*`.

**People belong to no tenant**, so for them only the tenant of the resource decides: it is that tenant's
policies that they hold there.

### Giving away more than you have

These are the usual ways around an IAM, so they are closed from the start:

- **Through a function.** Whoever deploys a function with a powerful role could use that role.
  Deploying therefore needs `stationmaster:PassRole` on the role, and the role must list the function
  in `used_by`.
- **Through a subscription.** Whoever subscribes a function to events makes it run. Creating a
  subscription therefore needs `roundhouse:CallFunction` on its target.
- **Through the policies.** Whoever may change policies, groups or roles in a tenant can give
  themselves everything in it. That is accepted: it makes them an administrator of that tenant, and
  only of that one. The operator's limits still apply. The documents and the CLI say so clearly.

### Deliveries

When pointsman calls a function, the caller is neither a person nor pointsman itself. If it were
pointsman, then pointsman could call everything, and a subscription in one tenant could reach a
function in another.

So the caller is the destination, such as `pointsman:shop:destination/resize`. It may call the one
target that it names, and nothing else, without anyone writing a policy. A deny still applies, and a
target in another tenant needs that tenant's policy. gatehouse's routes work the same way.

pointsman signs only for destinations that ask for it, with `sign_for: roundhouse`. A destination can be
anyone's webhook, and whoever receives a token could use it on roundhouse until it ends.

## Proving who you are

Tokens are [JWTs](https://www.rfc-editor.org/rfc/rfc7519), signed with Ed25519, and made and checked
by an established library.

| | Components, and what they sign for | People |
|---|---|---|
| Signed by | the component | stationmaster |
| Valid for | 60 seconds | 1 hour, then renewed in the background |
| Works while stationmaster is down | yes | until the token ends |
| Example `sub` | `pointsman:shop:destination/resize` | `stationmaster::user/mira` |

- **For whom.** A token names the components it is meant for, and others refuse it. One sent to
  roundhouse cannot be used on pointsman.
- **What a key may sign.** stationmaster records this with each public key: roundhouse for itself and
  for functions, pointsman for itself and its destinations. Anything else is refused, even when the
  signature is right.
- **No permissions inside.** A token only says who is calling. A changed policy or a removed user
  therefore takes effect as soon as the copies are updated, not when the token ends.
- **Strict checking**, as [RFC 8725](https://www.rfc-editor.org/rfc/rfc8725) advises: one algorithm,
  a type of our own, and keys that come only from the local copy, never from the token.

### Where the token goes

In the `Marshalyard-Token` header. pointsman, signalbox and stationmaster also accept it as
`Authorization: Bearer`, so ordinary tools work. roundhouse does not, because there `Authorization`
belongs to the function.

Function code must never see a platform token, or it could act as the caller:

- roundhouse removes `Marshalyard-Token`, and also a platform token that it finds in `Authorization`.
- gatehouse removes the token once it has checked it, and passes on the caller's name instead.

### Functions that call the platform

A function that sends an event makes an ordinary HTTP request to pointsman. roundhouse makes the
outgoing requests of WebAssembly functions, so it adds a token for that function when the address is
one of the platform's own. The function's code has nothing to store or leak. How this works for
containers belongs to stage 2b's design.

### Signing in

```
$ stationmaster login
Open https://station.example/device and enter  KTRM-WPQZ
Signed in as mira. Tenants: shop, billing
```

The CLI shows a code and the person signs in with any browser, using the OAuth
[device flow](https://www.rfc-editor.org/rfc/rfc8628), which Dex supports. stationmaster checks what
Dex returns and gives out its own token. Any other OpenID Connect provider can take Dex's place if it
supports the same flow.

**The first operator** is named on the machine itself, with `stationmaster operator add`, while
stationmaster is stopped. Whoever can run commands there controls the installation anyway. The same
command helps after a lockout. An operator is an account with its own key, so this works without Dex.

An operator manages the installation, and may do nothing inside a tenant without being in one of its
groups. Whoever makes a tenant is in its first group, `admins`. That group's policy and the others that
a tenant starts with are ordinary ones, which the tenant can change.

## The copy in each component

Components connect to stationmaster and listen, with the protocol
[designed for signalbox](signalbox.md#how-changes-reach-a-component): numbered changes, whole items,
saved to disk first, and an empty stationmaster erases nothing. It is built once, in telegraph.
**This moves it from stage 4 to stage 3.**

- A component receives only the policies that mention it, and the identities and public keys that it
  needs.
- stationmaster signs what it sends, and each component has stationmaster's public key in its
  config. Each line is signed together with its number and a random value that the component chose for
  this connection. So nobody in between can hand out permissions, or change, repeat, leave out or
  reorder what is sent.
- The saved copy is protected by file permissions only. Whoever can change it can also read the
  component's private key, so a signature would add nothing.
- **How old may a copy be?** (Decided.) While stationmaster is down, a removed permission still works. By default
  there is no limit, because stopping every event would be worse for most users. `max_age` sets one
  for those who prefer to stop. `/metrics` shows the age, and `/readyz` stays ready.

```yaml
stationmaster:
  url: https://station:8060
  public_key: "3f9a…"      # 64 hexadecimal digits, shown by stationmaster
  # max_age: 24h        # refuse everything when the copy is older; default no limit
```

The component makes its own private key on first start and keeps it in its storage, readable only by
itself. It shows the public half when it starts, and the operator registers it with `stationmaster apply`,
as a `kind: Component`. trainset will do this during setup.

A component that cannot read a policy, perhaps because it is older than stationmaster, keeps to the
policy's last version and reports it. `GET /v1/component/{name}` shows that.

**Moving over.** Without this section, components work as today, with one token. With it, the old token
is still accepted for as long as it is configured, with a warning at start and a count in `/metrics`,
so that senders can move one by one. Removing it completes the move.

### Events must not be lost

pointsman sends an event to dead letters on `401` or `403`, and tries again on `503`. So `401` and `403`
have to mean "this will not work later either":

| Situation | roundhouse answers |
|---|---|
| No policy allows it | `403` |
| Bad signature, or a token for someone else | `401` |
| No copy received yet, or older than `max_age` | `503` |
| The signature is right, but the time is not: one clock is wrong | `503` for components, `401` for people |

A Raspberry Pi has no battery for its clock, so it can start with the wrong time. Differences of up to
60 seconds are ignored.

New permissions and new keys follow the same thought. signalbox starts a subscription only when
roundhouse has the policies it needs. A component starts signing with a new key only when the
others have it.

## Evaluating with Cedar

People write the policies above; Cedar's own language stays inside. Each statement becomes one Cedar
rule, for example:

```
permit (principal in Name::"stationmaster:shop:policy/run-orders", action, resource)
when { context.action like "pointsman:SendEvent"
    && context.resource like "pointsman:shop:events"
    && context.facts has "event.source" && context.facts["event.source"] like "/shop/*" };
```

A throwaway program confirmed that allow, deny, groups, wildcards and conditions work this way. It
also showed two things to respect:

- **An error must mean "refused".** Cedar
  [skips a rule that fails](https://docs.cedarpolicy.com/auth/authorization.html), and that includes a
  deny. In the test, a deny that failed let the request through. telegraph refuses whenever Cedar
  reports any error.
- **Rules are built as data**, not by joining text, so that a name with a quote in it cannot change a
  rule.

**Only policies that can apply are evaluated:** those that the caller holds, those of the resource, and the
tenant's limits. Evaluating all of a tenant's at once took 2.8 ms with 1,000 policies. Now the number of
policies makes no difference:

| Policies in the tenant | One decision, for a caller that holds one | Memory of the whole program |
|---|---|---|
| 10 | 0.02 ms | 4 MiB |
| 1,000 | 0.02 ms | 11 MiB |

Measured on an x86_64 Mac with Cedar 4.16. The whole program is 5 MB. A Raspberry Pi will be slower, and is
not measured. A caller that holds many policies takes longer.

**In telegraph:** signing, checking tokens, holding the copy and deciding. A component names its
actions and asks one question, so that no component has security code of its own.

## Seeing what happens

```
$ stationmaster explain --as mira --tenant shop roundhouse:CallFunction function/orders-refund
denied by stationmaster:shop:policy/run-orders, statement 2
```

- **A refused caller** learns the identity, action and resource, not which policy decided.
- **A refusal** is a log line with the policy, or "nothing allows it", and the trace ID. Repeated ones
  are counted, not repeated in the log.
- **Allowed requests** are counted in `/metrics`, not logged.
- **Every change** to identities and policies is recorded: who, when, before and after. The record can
  be read and not changed through the API. A new tenant does not see the record of an earlier one with
  the same name.

## API and storage

| Request | For |
|---|---|
| `PUT`, `GET`, `DELETE /v1/tenants/{tenant}/{kind}/{name}` | groups, roles, policies, service accounts |
| the same under `/v1/{kind}/{name}` | users, tenants, limits and components, by the operator |
| `GET …/{kind}`, `GET …/changes` | all of a kind; the record of changes |
| `POST /v1/login`, `/v1/token` | signing in, renewing, assuming a role |
| `POST /v1/explain` | why something is allowed or refused |
| `POST /v1/check` | a decision for a program that does not use telegraph |
| `GET /v1/connect`, `POST /v1/report` | components listening for changes, and saying what they applied |
| `POST /v1/component/{name}/accept` | lets a component follow a restored database |

The `stationmaster` program is also its command line: `login`, `apply -f`, `explain`. When `yard` arrives
in stage 4, it uses the same API.

**What is named stays:** a policy, user or account cannot be deleted while a group, role or account
names it. A policy on a resource can still name someone who is gone, and would then fit whoever gets that
name next. AWS avoids this with unique IDs; here such policies have to be removed by hand.

Data is in one SQLite file, for the same [reasons as signalbox](signalbox.md#storage). Everything is also
in memory, so only one stationmaster can use a file at a time. The signing key
is a separate file. **Both belong in the backup:** without the key, every component has to be given a
new public key by hand.

After a restore, `stationmaster restored` marks the database as another one. Components then keep what they
have, as it may be newer, until an operator runs `stationmaster accept` for each.

## When things fail

| Failure | What happens |
|---|---|
| stationmaster is down | events and functions continue; people cannot sign in, and policies cannot change |
| Dex is down | people who are signed in continue until their token ends |
| stationmaster's data is lost | components keep their copy and refuse the empty one; [restore](#api-and-storage) the backup |
| A component's copy is lost | it answers `503` until it has a new one; events wait in pointsman |
| A person's token is stolen | it works for up to an hour; removing the user stops it within seconds |
| A component's key is stolen | the thief can act as anything that component signs for; remove the key |
| stationmaster is taken over | everything is; it should not be reachable from the internet, except for signing in |

Tokens can be read on a network without TLS, and used until they end. That is acceptable inside one
machine. Between machines, components need TLS.

It does not protect against someone with full control of a machine.

## Approaches considered

**How a component proves who it is**

| | For | Against |
|---|---|---|
| A. A fixed token for each | simplest | a stolen one works until someone notices |
| B. Tokens from stationmaster | one place signs; the AWS way | when stationmaster is down for longer than a token lasts, events stop |
| **C. Components sign** | works without stationmaster | more keys to manage |

**C** was chosen for components, and **B** for people, who can sign in again.

**Where decisions are made.** Asking stationmaster for each one is always up to date, but adds a network
call to every event and stops everything when it is down. A local copy was chosen.

**What people write.** Cedar's own language can say more, but has to be learnt. The IAM form is widely
known, and can be checked and shown in a form later. An evaluator of our own would be small, and
is what ADR 3 warns against.

## Testing

- **Deciding:** thousands of random policies and requests, compared with a second, very simple evaluator
  that exists only in the tests. Every rule in [Deciding](#deciding) also has a test by name.
- **Tokens:** each way a token can be wrong, including another algorithm, another audience, and a
  component that signs for something it may not.
- **Ways around it:** each case in [Giving away more than you have](#giving-away-more-than-you-have).
- **Failure:** stop stationmaster and check that events still arrive; start a component without a copy
  and check that no event is lost; set a clock wrong.
- **Leaks:** a function that returns every header it received must show no platform token.
- **Speed:** calls per second with and without checks, on ARM as well.

## Delivery order

1. **telegraph: connect and listen**, with a fake server and a fake component. The riskiest part, and
   signalbox needs it too.
2. **telegraph: access.** Signing, checking and deciding.
3. **stationmaster alone:** storage, API, policies, `apply` and `explain`.
4. **roundhouse and pointsman connected:** signed deliveries, checked calls and senders, tenants in
   names and paths.
5. **People:** Dex, signing in, assuming roles. This meets the goal of stage 3.
6. **Functions that call the platform**, then image, release, and backup and restore.

## Open questions

1. Is Dex light enough for a Raspberry Pi? To be measured, as ADR 3 asks. Its documents also call
   SQLite [unsuitable for real workloads](https://dexidp.io/docs/configuration/storage/), so a larger
   installation needs another store.

**Decided on 2026-12-27:** a copy of the policies has no age limit by default, and a person's token lasts one
hour for now. Tenants share a pointsman ([ADR 11](../adr/0011-shared-pointsman.md)).
