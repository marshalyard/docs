# Decisions

One record per decision, numbered in order. Copy [the template](template.md). A record is
`Proposed` until agreed, then `Accepted`. To change an accepted decision, write a new record and
mark the old one `Superseded by NNNN`.

| No. | Decision | Status |
|---|---|---|
| [0001](0001-modular-components.md) | Components stand alone and talk over open standards | Accepted |
| [0002](0002-own-control-plane.md) | Build our own control plane | Accepted |
| [0003](0003-existing-security-components.md) | Use established components for security | Accepted |
| [0004](0004-pluggable-runtimes.md) | Run functions through pluggable runtimes | Accepted |
| [0005](0005-component-documents.md) | Component documents live with the code and are read centrally | Accepted |
| [0006](0006-versions-and-releases.md) | Components version independently and are tested as a set | Accepted, partly superseded by 0008 |
| [0007](0007-tenants.md) | Tenants isolate resources | Accepted |
| [0008](0008-tag-every-merge.md) | Every merge into main is tagged and released | Accepted |
| [0009](0009-signed-identities.md) | Components sign their own tokens and check requests themselves | Accepted |
| [0010](0010-iam-permissions.md) | Permissions follow the AWS IAM model | Accepted |
| [0011](0011-shared-pointsman.md) | Tenants share a pointsman, and placement stays open | Accepted |
| [0012](0012-own-registry.md) | Function code lives in our own registry, goodshed | Accepted |
| [0013](0013-trainset-uses-compose.md) | trainset uses Docker Compose | Accepted |
| [0014](0014-own-gateway-behind-caddy.md) | Our own gateway, behind an existing TLS server | Accepted |
| [0015](0015-logs-in-victorialogs.md) | Logs are stored in VictoriaLogs, behind our own logbook | Replaced by 0017 |
| [0016](0016-turntable-holds-the-engine.md) | A small helper holds the container engine | Accepted |
| [0017](0017-own-log-store.md) | logbook has its own store | Accepted |
| [0018](0018-openapi-read-by-gatehouse.md) | gatehouse reads OpenAPI itself, and refuses what it does not enforce | Accepted |
| [0019](0019-gatehouse-holds-websockets.md) | gatehouse holds WebSockets, and calls a function for each message | Accepted |
