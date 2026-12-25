# 7. Tenants isolate resources

Status: Accepted, 2026-12-25

## Context

Different users and teams should share one installation without seeing or affecting each other.
Adding this to services that already exist is hard, because it touches names, permissions, stored
data and usage.

## Decision

A tenant is a namespace that owns resources. Every resource belongs to exactly one tenant, and
tenants are not nested. Nothing in one tenant can see or use anything in another unless a written
permission allows it. An installation starts with a `default` tenant, so a single user never has to
think about tenants.

## Consequences

Every service, from the first, carries the tenant in resource names, permission checks, stored
data, usage and traces. Grouping within a tenant, such as separate projects or environments, would
need another tenant or a later decision.
