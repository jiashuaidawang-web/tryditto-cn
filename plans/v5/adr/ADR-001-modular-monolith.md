# ADR-001 Modular Monolith

## Decision

Keep a single Spring Boot modular monolith (`aiditto-domain` + `aiditto-app`) for V5 MVP and early growth.

## Why

Team size, shared transactions for consent/match state, existing CI, and AGENTS.md constraints favor one deployable. Microservices add ops cost without proven scale need.

## Alternative

Split knowledge/relationship/match services early — rejected for MVP.
