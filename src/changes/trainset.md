# trainset changes

What changed in trainset and why, newest first.

## 2026-12-28: One command connects everything

`trainset up` sets the platform up on a Linux machine that has Docker, as the [design](../design/trainset.md) says: it
makes all keys, connects the components, and waits until each is ready. Run again, it changes only what is
different, or repairs what is broken. `trainset plan` shows that first. One file, `trainset.yaml`, takes any setting of
any component.

- Components check their new settings before any is changed. Only roundhouse's check waits when goodshed or roundhouse
  isn't running yet, because it fetches its functions from goodshed.
- An `up` that is cut off at any point is finished by the next one. A test cuts it off after every call of `docker`.
- Only the machine itself can reach the platform.
- Still missing: the installer, which also brings Docker, then backups, updates, and access from other machines.
  [Pull request](https://github.com/marshalyard/trainset/pull/1)
