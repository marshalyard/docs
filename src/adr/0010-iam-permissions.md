# 10. Permissions follow the AWS IAM model

Status: Accepted, 2026-12-27

## Context

[ADR 3](0003-existing-security-components.md) left the permissions model to us, with Cedar proposed to
evaluate it. The options were a few fixed roles, Cedar's own language, or a model like that of AWS IAM.

Fixed roles soon stop fitting. Cedar's language can say the most, but users would have to learn it.

## Decision

Permissions follow AWS IAM: users, groups, roles and service accounts, and policies whose statements
allow or deny actions on resources, with conditions. Everything is refused unless allowed, and a deny
always wins. Crossing from one tenant to another needs a policy on both sides.

Policies are written in this form and translated to Cedar rules, which users do not see.

## Consequences

Many people know the model already, and it is a good one to learn from. It covers simple cases through
ready-made policies and detailed ones through written policies.

IAM is known for being hard to understand when something is refused, so an `explain` command is part of the
first version. The translation is ours, and a mistake in it is a security hole, so it is tested
against a second evaluator. Only part of IAM is built; the
[design](../design/stationmaster.md#compared-with-aws-iam) lists which.
