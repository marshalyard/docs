# logbook changes

What changed in logbook and why, newest first.

## 2026-12-30: The store writes and reads lines

Step 2 of the [delivery order](../design/logbook.md#delivery-order): a folder for each tenant and day, recovery after a
crash, searching, and removing what is too old. `logbook read` prints a tenant's lines. Measured on a Mac with 200,000
lines, about 12 MB of text: 260,000 lines a second taken in, 41 MB on disk before compression, and under 0.2 s for a
search. [Pull request](https://github.com/marshalyard/logbook/pull/1)
