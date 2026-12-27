# 9. Components sign their own tokens and check requests themselves

Status: Accepted, 2026-12-27

## Context

Every request between components needs a caller that can be checked. The options were a fixed token
for each caller, short-lived tokens that stationmaster gives out, or short-lived tokens that each
component signs with its own key.

Fixed tokens work for whoever steals them until someone notices. Tokens from stationmaster make every
event depend on it: when it is down for longer than a token lasts, deliveries stop.

## Decision

Each component has a private key and signs short-lived tokens, for itself and for what it runs, such
as a function. stationmaster tells the others its public key and what it may sign for. People, who
can sign in again, get short-lived tokens from stationmaster.

A token says who is calling, not what they may do. Each component decides that from its own copy of the
policies, which stationmaster keeps up to date.

## Consequences

Events and functions keep working when stationmaster is down. No request waits for a second one.

There are more keys to register, replace and protect. While stationmaster cannot be reached, a removed
permission still works. The connection that brings changes to components is needed in stage 3 instead
of stage 4. The details are in the [stationmaster design](../design/stationmaster.md).
