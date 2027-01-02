# turntable changes

What changed in turntable and why, newest first.

## 2027-01-02: a steadier test

The tests share one engine, and one could fail because another had just removed the image that both use. It now fetches the
image again. turntable itself did not change. [Pull request](https://github.com/marshalyard/turntable/pull/6)

## 2027-01-02: it is not denied that memory ran out

If an instance was killed and Docker gives no reason, the last line of its output now has `"out_of_memory": null`, which
means not known. It said `false` before, but Docker does not always notice that memory ran out.
[Pull request](https://github.com/marshalyard/turntable/pull/5)

## 2027-01-02: gVisor needs memory of its own

All tests against a real engine now run with gVisor too, in the ordinary engine. They found that an instance with 32 MiB
was ended before it had started, as gVisor's own kernel is within the limit. With `runtime: runsc`, turntable now refuses less
than 64 MiB and says why. This prepares step 7 of [containers](../design/containers.md#delivery-order), and does not
decide it. [Pull request](https://github.com/marshalyard/turntable/pull/4)

## 2027-01-02: functions can call what they are allowed to

The gate is now also the [proxy of every function](../design/containers.md#network). It lets a function call what is in
its `allow_http`, if that is on the public internet, and nothing else. The owner can make single exceptions in the gate's
config. turntable writes what each function may call to a file, which the gate reads for each request, so a restart of
either loses nothing. A function has a limited number of connections, so that it cannot take those of others. roundhouse
does not hand over `allow_http` for containers yet. [Pull request](https://github.com/marshalyard/turntable/pull/3)

## 2027-01-02: the gate passes calls in

A function's network has no way in or out, so calls come [through the gate](../design/containers.md#network): a second program from
the same image, without the engine. turntable puts it on each function's network. It only connects to instances, and waits for one
that does not listen yet. Calls out come later. [Pull request](https://github.com/marshalyard/turntable/pull/2)

## 2027-01-02: restricted containers start and stop

Step 2 of the [delivery order](../design/containers.md#delivery-order). turntable alone holds the container engine, and can only
be asked for an image, a command, environment, a port and memory. It decides the rest itself. It refuses an engine that is older
than Docker 28, has no seccomp profile or cannot keep a limit. It needs about 3 MB of memory. Nothing can call an instance yet,
as that takes the gate. [Pull request](https://github.com/marshalyard/turntable/pull/1)
