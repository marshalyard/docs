# Designs

A design that concerns one component is written in that component's repository and shown in this
book ([ADR 5](../adr/0005-component-documents.md)). A design that spans
components lives here, as `design/<topic>.md`, and is written before the code.

| Design | Where |
|---|---|
| pointsman | [pointsman design](../components/pointsman/design.md) |
| Functions: roundhouse and how events reach it (partly built) | [functions](functions.md) |
| Functions in containers (decided, not built) | [containers](containers.md) |
| stationmaster: identity and permissions (partly built) | [stationmaster](stationmaster.md) |
| goodshed: the registry for function code (partly built) | [goodshed](goodshed.md) |
| trainset: the platform on one machine (being built) | [trainset](trainset.md) |
| signalbox: the control plane (being built) | [signalbox](signalbox.md) |
| Health and usage in one view (built) | [health and usage](health-usage.md) |
| Deleting a tenant (built) | [deleting a tenant](tenant-deletion.md) |
| gatehouse: the API gateway (decided, not built) | [gatehouse](gatehouse.md), with its [strategy](gatehouse-strategy.md) |
| logbook: logs of functions and components (built) | [logbook](logbook.md) |
| Resource names and the permissions model (proposed) | in [stationmaster](stationmaster.md) |
| API conventions and versioning | [API conventions](../architecture/api.md) |
| Contributor toolkit for AI coding tools (first stage built) | [toolkit](toolkit.md) |
