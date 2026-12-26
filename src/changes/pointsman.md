# pointsman changes

What changed in pointsman and why, newest first.

## 2026-12-26: Container image

pointsman can be built as a small container image that runs without root, tested on `x86_64` and
`aarch64`, so that it can run on a Raspberry Pi or a cluster. No image is published yet.
[Pull request](https://github.com/marshalyard/pointsman/pull/15)

## 2026-12-26: Dead-letter size limit

`dead_letter_max_size` limits how much a destination's dead letters may take, so that one broken
receiver cannot use up the disk limit that all destinations share. It is off unless set. At the
limit the oldest letters are discarded, logged and counted. [Pull request](https://github.com/marshalyard/pointsman/pull/14)

## 2026-12-26: Help flag

`pointsman --help` and `-h` print the usage and exit 0, so asking for help is no longer an
error. [Pull request](https://github.com/marshalyard/pointsman/pull/13)

## 2026-12-26: Contributor toolkit

pointsman now sets up the [contributor toolkit](../design/toolkit.md): a `CLAUDE.md`, the plugin
with its change-code skill, and a check that each pull request links to one here. This gives
contributors the project's way of working without having to explain it. [Pull request](https://github.com/marshalyard/pointsman/pull/12)
