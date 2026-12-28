# goodshed changes

What changed in goodshed and why, newest first.

## 2026-12-28: Reading images

The first part of the platform's registry. goodshed hands out images, files and tags in the way the OCI
standard describes, so `docker pull` works. Nothing can be pushed to it yet: so far only tests put images
there.

- One password protects everything. Without it, goodshed only starts if it listens on its own machine.
- Each tenant has its own folder and SQLite database, so one tenant's files are never found through another's
  name.
- Files are sent in small pieces, and a client can ask for a part of a file to continue a download.
  While eight clients each pulled a file of 1 GiB, goodshed used about 6 MB of memory, on an x86_64 Mac.
- The standard's own tests for reading pass, and run in CI with every change.

Known limit: a client that stops reading in the middle of a file keeps one of 128 connections. Push needs a
limit on silence too, and both come with it.

This is step 1 of the [design](../design/goodshed.md#delivery-order).
[Pull request](https://github.com/marshalyard/goodshed/pull/1)
