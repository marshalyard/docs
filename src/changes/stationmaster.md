# stationmaster changes

What changed in stationmaster and why, newest first.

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
