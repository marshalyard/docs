# 3. Use established components for security

Status: Accepted, 2026-12-25

## Context

A mistake in sign-in, permissions or cryptography becomes a security hole.

## Decision

Sign-in uses OpenID Connect, with Dex as the proposed default. Permissions use a tested policy engine, with Cedar proposed. TLS and cryptography come from rustls and established libraries. The permissions model is ours.

## Consequences

Less security code to write and review. The platform depends on those projects, and each needs checking for licence, upkeep and memory use before adoption.
