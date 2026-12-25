# 1. Components stand alone and talk over open standards

Status: Accepted, 2026-12-25

## Context

The platform should be easy to set up and built from parts that are useful without each other.

## Decision

Each component has its own repository and releases, runs from its own config file, and talks to the others over HTTP, CloudEvents and OCI. None requires another.

## Consequences

Any component can be replaced or used alone. There are more repositories to maintain, and shared behaviour must be agreed as a convention.
