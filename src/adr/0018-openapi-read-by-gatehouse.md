# 18. gatehouse reads OpenAPI itself, and refuses what it does not enforce

Status: Accepted, 2027-01-01

## Context

APIs are to be described by OpenAPI documents, and requests checked against them, as AWS API Gateway's request
validators do. Three things are in question: who reads the document, what happens with a part that is not supported,
and who checks the schemas.

| | For | Against |
|---|---|---|
| **A. gatehouse reads it, for a stated part of OpenAPI 3.1, with our own checker** | one document is routes, access and checks; we know exactly what is enforced | ours to get right |
| B. A tool turns the document into routes, and checks are left to functions | little work | a WebAssembly function carries a validator each; two descriptions that drift apart |
| C. gatehouse reads it, and the crate [jsonschema](https://github.com/Stranger6667/jsonschema) checks | complete | what we refuse has to be listed in front of it anyway; a large dependency where strangers reach |
| D. An existing gateway: [APISIX](https://apisix.apache.org/docs/apisix/plugins/oas-validator/) and [Tyk](https://tyk.io/docs/api-management/traffic-transformation/request-validation) do this without payment | built | the reasons against D in [ADR 14](0014-own-gateway-behind-caddy.md) |

## Decision

A. gatehouse loads OpenAPI 3.1 and makes a route of each operation. An extension, `x-marshalyard`, names the function
and the access, and access has no default. Path, query, headers and JSON bodies of requests are checked; answers are
not. What a document contains is enforced, listed as only describing, or refused when it is loaded. The
[design](../design/gatehouse.md#apis-from-an-openapi-document) has the lists.

The checker is ours, for a part of JSON Schema 2020-12. Each group of the [official
tests](https://github.com/json-schema-org/JSON-Schema-Test-Suite) passes or is refused. YAML and patterns come from
libraries.

## Consequences

- Nobody believes in a rule that is not applied.
- Many existing documents are refused at first, and have to be changed or wait for us.
- Checked bodies are held in memory, which needs a limit of its own.
- Plain routes stay, for applications without a document.
- C is the way back if our checker turns out too much.
