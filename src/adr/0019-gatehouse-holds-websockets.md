# 19. gatehouse holds WebSockets, and calls a function for each message

Status: Accepted, 2027-01-01

## Context

A WebSocket lasts for hours. A WebAssembly function gets a fresh instance for each call, is limited in time, and costs
memory while it runs ([functions](../design/functions.md#function-contract)).

| | For | Against |
|---|---|---|
| **A. gatehouse holds the connection; connecting, each message and the end are calls** | functions stay as they are; an idle connection costs little; roundhouse can restart. AWS does [the same](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-websocket-api-overview.html) | a function remembers nothing between messages without storage |
| B. An instance lives as long as its connection | natural to write | memory and a place for each idle connection; a new interface, as `wasi:http` 0.2 has no WebSockets; time limits lose their meaning |
| C. Only containers, and gatehouse passes bytes through | ordinary servers work unchanged | nothing for WebAssembly, and a container never sleeps while someone is connected |
| D. No WebSockets, only server-sent events | much simpler | one direction only |

## Decision

A. The [design](../design/gatehouse.md#websockets) has the calls and limits. Server-sent events come first, as many
pages need no more.

## Consequences

- A message is an ordinary event, and can be tried with `curl`.
- Useful conversations need lockers, or an API outside that remembers.
- Sending to a connection at any time needs functions with an identity. Events from pointsman reach listeners without
  that.
- Connections end when gatehouse restarts, so clients must reconnect.
- C can be added later beside it.
