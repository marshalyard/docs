# Summary

[Introduction](introduction.md)
[A first function](first-function.md)

# The platform

- [Architecture](architecture/overview.md)
    - [Repositories, CI and releases](architecture/repositories.md)
    - [API conventions](architecture/api.md)
    - [Observability](architecture/observability.md)
    - [Tenancy](architecture/tenancy.md)
- [Roadmap](roadmap.md)
    - [Long-term plan](plan.md)

# Components

- [pointsman](components/pointsman/overview.md)
    - [Design](components/pointsman/design.md)
    - [Changes](changes/pointsman.md)
- [roundhouse changes](changes/roundhouse.md)
- [stationmaster changes](changes/stationmaster.md)
- [goodshed changes](changes/goodshed.md)
- [trainset changes](changes/trainset.md)
- [telegraph changes](changes/telegraph.md)
- [signalbox changes](changes/signalbox.md)
- [logbook changes](changes/logbook.md)
- [gatehouse changes](changes/gatehouse.md)
- [turntable changes](changes/turntable.md)

# Technical designs

- [Designs](design/index.md)
    - [Functions](design/functions.md)
    - [Functions in containers](design/containers.md)
    - [stationmaster](design/stationmaster.md)
    - [goodshed](design/goodshed.md)
    - [trainset](design/trainset.md)
    - [signalbox](design/signalbox.md)
    - [Health and usage](design/health-usage.md)
    - [Deleting a tenant](design/tenant-deletion.md)
    - [gatehouse](design/gatehouse.md)
        - [Strategy](design/gatehouse-strategy.md)
    - [logbook](design/logbook.md)
    - [Contributor toolkit](design/toolkit.md)

# Decision records

- [Decisions](adr/index.md)
    - [1. Modular components](adr/0001-modular-components.md)
    - [2. Our own control plane](adr/0002-own-control-plane.md)
    - [3. Established components for security](adr/0003-existing-security-components.md)
    - [4. Pluggable runtimes](adr/0004-pluggable-runtimes.md)
    - [5. Component documents](adr/0005-component-documents.md)
    - [6. Versions and releases](adr/0006-versions-and-releases.md)
    - [7. Tenants](adr/0007-tenants.md)
    - [8. Every merge is tagged](adr/0008-tag-every-merge.md)
    - [9. Signed identities](adr/0009-signed-identities.md)
    - [10. Permissions like IAM](adr/0010-iam-permissions.md)
    - [11. A shared pointsman](adr/0011-shared-pointsman.md)
    - [12. Our own registry](adr/0012-own-registry.md)
    - [13. trainset uses Docker Compose](adr/0013-trainset-uses-compose.md)
    - [14. Our own gateway, behind an existing TLS server](adr/0014-own-gateway-behind-caddy.md)
    - [15. Logs in VictoriaLogs, behind logbook](adr/0015-logs-in-victorialogs.md)
    - [16. A small helper holds the container engine](adr/0016-turntable-holds-the-engine.md)
    - [17. logbook has its own store](adr/0017-own-log-store.md)
    - [18. gatehouse reads OpenAPI itself](adr/0018-openapi-read-by-gatehouse.md)
    - [19. gatehouse holds WebSockets](adr/0019-gatehouse-holds-websockets.md)
    - [Template](adr/template.md)
