# 14. Our own gateway, behind an existing TLS server

Status: Accepted, 2026-12-28

## Context

[gatehouse](../design/gatehouse.md) gives functions public addresses. It faces the internet, so mistakes in it cost more than
elsewhere. Two things are in question: who matches routes, checks identity and makes a request an event, and who ends TLS.

| | For | Against |
|---|---|---|
| **A. Our own on hyper and telegraph, TLS by Caddy** | identity, policies, tenants and items from signalbox come from telegraph, as in the other components; certificates and HTTP/2 come from a project that does this well | a second program in front; we are responsible for how a request is read |
| B. The same, and TLS too | one program | certificates and HTTP/2 are a project of their own |
| C. [Pingora](https://github.com/cloudflare/pingora), a library for proxies | made for this, and proven at Cloudflare | its [TLS with rustls is experimental](https://github.com/cloudflare/pingora#feature-highlights); it has its own server, config and way to stop, next to telegraph's; its strengths, such as load balancing, are not needed on one machine |
| D. An existing gateway, such as Caddy, Traefik or Envoy, with settings from us | the least code in the path of a request | our tokens and policies need a program beside it that is asked about each request ([`forward_auth`](https://caddyserver.com/docs/caddyfile/directives/forward_auth)); limits for each tenant, events and usage do not fit in; and the gateway is what we wanted to learn |

## Decision

A. gatehouse is ours, on hyper and telegraph. Caddy ends TLS in front of it, as trainset has it for the other components.

## Consequences

- This changes the roadmap's "TLS with rustls" for version 1, and fits [ADR 3](0003-existing-security-components.md).
- gatehouse can be used behind any other server that ends TLS, and speaks only HTTP/1.1.
- The parts that read requests are few and shared with the other components, but have never faced the internet. They get tests with
  known attacks before gatehouse does.
- Whoever uses gatehouse alone needs a TLS server too, until it has `tls`.
- If our own turns out too much, D is the way back, with gatehouse as the program that is asked.
