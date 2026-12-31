# logbook changes

What changed in logbook and why, newest first.

## 2026-12-31: lines wait until logbook knows logbook

Lines that logbook turned away for this are sent again instead of being dropped. [Pull request](https://github.com/marshalyard/logbook/pull/10)

## 2026-12-31: logbook and stationmaster have lines too

Part of step 7 of the [delivery order](../design/logbook.md#delivery-order). logbook keeps what it says itself, and
takes the lines of stationmaster, which it knows by the public key in its config.
[Pull request](https://github.com/marshalyard/logbook/pull/9)

## 2026-12-30: Lines can be deleted

The first piece of step 7 of the [logbook design](../design/logbook.md#delivery-order). Someone with
`logbook:DeleteLines` removes the lines about one thing between two times, for the day a function prints a password.
[Pull request](https://github.com/marshalyard/logbook/pull/8)

## 2026-12-30: a deleted tenant's lines are removed

Part of step 6 of the [delivery order](../design/logbook.md#delivery-order). [Pull request](https://github.com/marshalyard/logbook/pull/7)

## 2026-12-30: each tenant has limits, and sees what it used

Part of step 6 of the [delivery order](../design/logbook.md#delivery-order): an allowance a day, a number of things, a
size for everything, and `lines/usage`. [Pull request](https://github.com/marshalyard/logbook/pull/6)

## 2026-12-30: lines can be followed

Step 5 of the [delivery order](../design/logbook.md#delivery-order): a request with `follow` goes on with each line as it
is stored. [Pull request](https://github.com/marshalyard/logbook/pull/5)

## 2026-12-30: reading needs `logbook:SearchLines`

It was `logbook:ReadLines`, which a viewer would have had through `*:Read*`. [Pull request](https://github.com/marshalyard/logbook/pull/4)

## 2026-12-30: logbook takes lines in and answers for them

Part of step 4 of the [delivery order](../design/logbook.md#delivery-order): components send lines, each only about its
own things, and those with `logbook:ReadLines` read them. Nothing sends yet. [Pull request](https://github.com/marshalyard/logbook/pull/3)

## 2026-12-30: Lines are sealed into compressed parts

Step 3 of the [delivery order](../design/logbook.md#delivery-order): parts with a filter for each block, compressed with
zstd. On a Mac, 200,000 lines take 8 MB, and a rare text in 7 million lines is found in 0.65 s. [Pull request](https://github.com/marshalyard/logbook/pull/2)

## 2026-12-30: The store writes and reads lines

Step 2 of the [delivery order](../design/logbook.md#delivery-order): a folder for each tenant and day, recovery after a
crash, searching, and removing what is too old. `logbook read` prints a tenant's lines. Measured on a Mac with 200,000
lines, about 12 MB of text: 260,000 lines a second taken in, 41 MB on disk before compression, and under 0.2 s for a
search. [Pull request](https://github.com/marshalyard/logbook/pull/1)
