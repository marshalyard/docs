# roundhouse changes

What changed in roundhouse and why, newest first.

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
