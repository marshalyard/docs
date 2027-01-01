# gatehouse changes

What changed in gatehouse and why, newest first.

## 2027-01-01: a public route to a function

Step 1 of the [design](../design/gatehouse.md#delivery-order). A route that is open to anyone takes a request to a
function, which gets it as an event. Routes come from a file. What a client may not send is removed, paths that can be
read in two ways are refused, and every answer has a trace ID. [Pull request](https://github.com/marshalyard/gatehouse/pull/1)

Two things differ from the design. The client that passes a body on is in gatehouse and not in telegraph, as nothing
else needs it. The limit on open files is not looked at yet.
