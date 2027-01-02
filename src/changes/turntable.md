# turntable changes

What changed in turntable and why, newest first.

## 2027-01-02: restricted containers start and stop

Step 2 of the [delivery order](../design/containers.md#delivery-order). turntable alone holds the container engine, and can only
be asked for an image, a command, environment, a port and memory. It decides the rest itself. It refuses an engine that is older
than Docker 28, has no seccomp profile or cannot keep a limit. It needs about 3 MB of memory. Nothing can call an instance yet,
as that takes the gate. [Pull request](https://github.com/marshalyard/turntable/pull/1)
