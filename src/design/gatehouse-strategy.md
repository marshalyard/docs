# gatehouse: strategy

Status: **agreed on 2027-01-01.** What existing gateways offer and lack, what [gatehouse](gatehouse.md) should be
good at, and what it should leave to others. Looked up on that day in each project's own documents, unless it says
otherwise.

## In short

- **As a gateway in general, every product below is better** and will stay so. They have years, teams and millions of
  users.
- gatehouse has one advantage: functions, identity, events and logs are in the same platform. What needs all of them
  together is easy here and hard elsewhere.
- So it aims at three things: **an API document that is true, a short way from a refused request to its reason, and
  events that reach a browser without code.** The rest only has to be good enough.

## What there is

| | Without paying | Only when paying | What gets in the way for us |
|---|---|---|---|
| **AWS API Gateway** | nothing; per request, only at AWS | streaming, caching, validation and API keys are in REST APIs, and [not in the cheaper HTTP APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-vs-rest.html) | cannot be run at home. The model for much of our design |
| **Kong** | [JWT](https://developer.konghq.com/plugins/jwt/), [rates](https://developer.konghq.com/plugins/rate-limiting/), [cache](https://developer.konghq.com/plugins/proxy-cache/) | [OpenAPI checks](https://developer.konghq.com/plugins/oas-validation/), [body checks](https://developer.konghq.com/plugins/request-validator/), [OpenID Connect](https://developer.konghq.com/plugins/openid-connect/) | the newest [open release](https://github.com/Kong/kong/releases) is 3.9.5; there is none from 3.10 on, and [users asked why](https://github.com/Kong/kong/discussions/14405) without an official answer there |
| **Envoy**, **Envoy Gateway** | everything: [JWT, OpenID Connect, API keys](https://gateway.envoyproxy.io/latest/concepts/gateway_api_extensions/security-policy/), WebSockets, gRPC | | made for Kubernetes; [without it](https://gateway.envoyproxy.io/docs/tasks/operations/standalone-deployment-mode/) "experimental". Shared rates [need Redis](https://gateway.envoyproxy.io/docs/tasks/traffic/global-rate-limit/). Envoy's cache is [work in progress](https://github.com/envoyproxy/envoy/blob/main/source/extensions/extensions_metadata.yaml). No OpenAPI check found; [a vendor](https://docs.tetrate.io/service-bridge/1.12.x/howto/gateway/oas-validation) adds one to its own build |
| **Traefik** | routing, certificates, WebSockets | [JWT, OpenID Connect, cache, shared rates, firewall, OpenAPI](https://doc.traefik.io/traefik/features/) | a cache has been [asked for since 2016](https://github.com/traefik/traefik/issues/878), with over 250 votes |
| **Caddy** | everything: certificates, HTTP/3, files, compression, WebSockets | | [rates](https://github.com/mholt/caddy-ratelimit) and [cache](https://github.com/caddyserver/cache-handler) are plugins outside the [standard set](https://github.com/caddyserver/caddy/blob/master/modules/caddyhttp/standard/imports.go), which has no JWT or OpenAPI either |
| **Tyk** | the gateway, with [JWT](https://tyk.io/docs/tyk-open-source) and [OpenAPI checks](https://tyk.io/docs/api-management/traffic-transformation/request-validation) | dashboard, portal, Kubernetes operator | [needs Redis](https://tyk.io/docs/tyk-oss-gateway); only ["basic support"](https://tyk.io/docs/api-management/gateway-config-tyk-oas) for OpenAPI 3.1 |
| **KrakenD** | [JSON Schema for bodies, JWT, rates, cache](https://www.krakend.io/features/) | OpenAPI import, API keys, WebSockets, streaming, static files | no state and one file, as we like it; but what we want most is paid |
| **Apache APISIX** | **everything**, also [OpenAPI checks](https://apisix.apache.org/docs/apisix/plugins/oas-validator/) since [3.17](https://github.com/apache/apisix/blob/master/CHANGELOG.md), [OpenID Connect](https://apisix.apache.org/docs/apisix/plugins/openid-connect/), [cache](https://apisix.apache.org/docs/apisix/plugins/proxy-cache/) | | etcd by default, or [a file](https://apisix.apache.org/docs/apisix/deployment-modes/). The check is attached to routes that are written separately |

Two more matter, because they do one of our things already:

- **[Zuplo](https://zuplo.com/docs/articles/openapi)** has the OpenAPI document as its configuration, with
  [checks](https://zuplo.com/docs/policies/request-validation-inbound) of path, query, headers and body. It is the
  closest to our idea. It is a commercial product, which can also be hosted by oneself.
- **[Pushpin](https://github.com/fastly/pushpin)** (Apache-2.0) holds WebSockets and streams for servers that cannot,
  as we plan to.

**If the goal were only a working gateway, APISIX or Caddy would be the answer.** gatehouse is worth building to
learn, and for what follows.

## What they lack

| Gap | Seen where | Checked? |
|---|---|---|
| **A document says something, and it is not enforced** | AWS REST APIs check only that a parameter [is there](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-method-request-validation.html), not its type; other attributes, and `security` at the top, [are ignored](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-known-issues.html). HTTP APIs [ignore the body's schema](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-open-api.html#http-api-import.validation) and note it as "info". Traefik Hub lets paths through that the document [does not name](https://doc.traefik.io/traefik-hub/api-management/api), unless told otherwise | yes, for these two. What Kong, Tyk, APISIX and Zuplo do with a keyword that they do not know: **not verified** |
| **OpenAPI 3.1** | AWS imports [2.0 and 3.0](https://docs.aws.amazon.com/apigateway/latest/developerguide/api-gateway-import-api.html). Kong (paid), Zuplo and APISIX know 3.1 | yes; for APISIX only by [its maker's documents](https://docs.api7.ai/hub/oas-validator) |
| **Why was this refused?** | AWS answers an unknown route with [`Missing Authentication Token`](https://docs.aws.amazon.com/apigateway/latest/developerguide/supported-gateway-response-types.html), which [guides have to explain](https://repost.aws/knowledge-center/api-gateway-troubleshoot-403-forbidden); its HTTP APIs have neither execution logs nor X-Ray. The others send logs and traces to whatever one sets up | AWS: yes. For the others this follows from what they are; no single one was tested |
| **Who may call, function and route in one place** | a gateway alone knows no functions. AWS can do it, with several services | by what they are |
| **A backend event to a browser, without code** | AWS has a [separate product](https://docs.aws.amazon.com/appsync/latest/eventapi/event-api-welcome.html). Pushpin and [Centrifugo](https://github.com/centrifugal/centrifugo) need a program that publishes to them | the eight gateways were **not** searched for it one by one |

**Complaints of users** were harder to find than claims of competitors. Well supported are the two with links above:
open releases of Kong, and a cache in Traefik. Comparisons also name etcd for APISIX and Redis or PostgreSQL for
others as a burden; those come mostly from vendors, so they carry little weight here.

## What gatehouse should be good at

1. **A true document.** Everything in it is enforced, listed as only describing, or refused with a line and a reason.
   Access is written on each operation. The checks alone are nothing new: APISIX and Tyk have them for free. The
   promise that nothing is skipped in silence is, and it is a small, exact piece of work with [official
   tests](https://github.com/json-schema-org/JSON-Schema-Test-Suite). *Steps 4 and 5.*
2. **From a refused request to its reason, in one command.** Each answer has an ID. `yard logs --trace <id>` shows
   what gatehouse decided, which rule or policy, and what the function printed. Nothing to set up, as identity and
   logs are ours. *From step 2 on.*
3. **One `apply`.** Function, API, access and subscriptions in one file, checked together: no route to a function that
   is not there, and nothing opened by someone who may not. *Step 6.*
4. **Events in both directions.** A webhook becomes an event that is not lost, and an event reaches the browser of the
   right user, without a function in between. *Steps 7 and 12.*

3 is what AWS can do too; it counts because one can have it at home. 1, 2 and 4 are the reasons to choose gatehouse.

## What it should only match

Good enough for one machine, and no more: rates and limits, CORS, JWT, API keys, cache, streaming, WebSockets, static
files, metrics. For each, the simple case works and has safe defaults. Nobody should have to add a second gateway for
a normal application.

## What it should not try

| | Better elsewhere |
|---|---|
| Speed as a selling point | Envoy, APISIX and others have been tuned for years. We measure, to notice when we get slower |
| Certificates, HTTP/3, compression | Caddy, which stays in front |
| Any backend, load balancing, gRPC, GraphQL, service meshes | Envoy, Traefik |
| Plugins | [Kong](https://developer.konghq.com/plugins/) and APISIX have long lists of them |
| Firewall rules, bots, large attacks | a service in front of the machine |
| Developer portals, selling APIs, a gateway for language models | Zuplo, Kong, Tyk |
| Many machines | all of them; see [several machines](../plan.md#several-machines) |

A wish from this list is answered with "put that one in front", and gatehouse has to work well behind another gateway.

## Horizons

No dates. Each has to prove something before the next one begins; if it does not, that is a reason to stop there.

| | Steps | Proven by | If not |
|---|---|---|---|
| **1. Reachable** | 1 to 3 | our own function serves the internet for a month, through a review and the attacks in the [tests](gatehouse.md#testing) | keep gatehouse inside, and put an existing gateway in front, as [ADR 14](../adr/0014-own-gateway-behind-caddy.md) foresees |
| **2. True** | 4 to 7 | the API of a real application is described and protected by one document. Every official schema test passes or is refused. Someone who did not build it finds the reason of a `403` and a `400` without help | if real documents are mostly refused, widen the subset, or put the crate `jsonschema` behind our reader |
| **3. Live** | 8 to 12 | a page that shows events within a second, for a day, with a function that nobody calls in between; nothing leaks when clients vanish | leave WebSockets to Pushpin or a container, and keep server-sent events |
| **4. For customers** | 13 to 15 | a second person offers an API to a third | not built; each step has to be asked for |

**How this orders the steps.** The document comes right after the internet, before streaming and the cache, as it is
what sets gatehouse apart. The reason of a refusal is in step 2, as it is cheap at the start and dear later. The cache
and JWT come where an application first needs them. API keys, static sites and TLS are last: others do them well, and
nothing waits for them.

**Look at this page again** at the end of each horizon. If a free product has taken over one of the three things, use
it or learn from it, and do not defend ours.
