# 17. logbook has its own store

Status: Accepted, 2026-12-30. Replaces [ADR 15](0015-logs-in-victorialogs.md).

## Context

ADR 15 put VictoriaLogs behind logbook. Before anything was built, the choice was looked at again:

- marshalyard is built to learn how a cloud works, and a log store is a part worth learning.
- VictoriaLogs has one age and one size limit for all tenants, takes a request without a tenant for tenant 0, and
  deletes nothing unless started with `-delete.enable`. Its documentation does not say how to delete one tenant.
- [Deleting a tenant](../design/tenant-deletion.md) now has to remove its lines.
- pointsman already has a log in segments that survives crashes.

## Decision

logbook stores lines itself, in compressed blocks with a small filter each, a folder for each tenant
([design](../design/logbook.md#the-store)).

## Consequences

- Each tenant gets its own age and size, and deleting one removes a folder.
- One program and one network fewer on the machine.
- Damaged files, a full disk, search speed and disk use are ours to get right. The design names targets that are
  measured, with what VictoriaLogs did as the bar.
- Search finds lines that contain a text. There is no query language and no index of words.
- Only logbook's storage module touches the files, so another store could still replace it.
