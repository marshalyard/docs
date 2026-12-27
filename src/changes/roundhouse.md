# roundhouse changes

What changed in roundhouse and why, newest first.

## 2026-12-27: Events from pointsman

roundhouse is now tested with a released pointsman: events arrive whole, are tried again after a
crash, become dead letters when the function refuses them, and survive a burst or roundhouse being
killed during a call. roundhouse itself did not have to change. The README explains which settings
have to match, as pointsman sends up to 32 events at once by default and a function takes 4.

This meets the goal of [stage 2a](../roadmap.md#stage-2a-roundhouse-functions-in-webassembly). The
stage is not done until roundhouse reports health, metrics, traces and usage.
[Pull request](https://github.com/marshalyard/roundhouse/pull/3)

## 2026-12-27: Limits for each function

`concurrency` limits how many calls of one function run at once, so that one busy function cannot
take every place. `allow_http` lists the addresses a function may send HTTP requests to; until now
every request was refused. The scheme, host and port must match exactly, and redirects are not
followed. This completes the limits in the [design](../design/functions.md#limits-isolation-and-tenancy).

One limit was added to the design: a call has at most 10 requests open at once, and more wait. Each
takes up an open file, and without files roundhouse could serve nobody. HTTPS trusts public
certificate authorities only, so an API with a private one cannot be called yet.
[Pull request](https://github.com/marshalyard/roundhouse/pull/2)

## 2026-12-27: The first working version

roundhouse runs WebAssembly functions from a config file and answers HTTP requests with them, at
`/functions/<name>`. It is called the same way whoever calls, so pointsman's events and gatehouse's
client requests will both arrive there. Every call gets a fresh sandbox with limits on time, memory
and response size, no files and no network. Busy functions take turns, and compiled functions are
kept on disk, both as the [measurements](../design/functions.md#measured) suggested.

Two things were added to the design. Function names are up to 63 lowercase letters, digits and `-`,
so that they can name a host or a container later. A call may hold at most 1,000 handles to requests,
headers and the like, because these use roundhouse's memory and not the function's.

Limits for each function on concurrency and on the hosts it may call, reloading, a clean shutdown,
health and metrics endpoints and an image are still missing, and pointsman has not been connected
yet. [Pull request](https://github.com/marshalyard/roundhouse/pull/1)
