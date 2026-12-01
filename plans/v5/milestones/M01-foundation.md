# M01 — Foundation

## Goal

Scaffold V5 packages, Model Gateway facade, matching-consent H5 UX, and knowledge Flyway draft (consumers may be empty).

## Tasks

- V5-M01-T001 package skeleton + integration stubs
- V5-M01-T002 Model Gateway facade
- V5-M01-T003 Consent UX + API client
- V5-M01-T004 Flyway V27 knowledge tables draft

## Demo

User can open `/matching-consent`, see status, grant/revoke against existing `/api/me/matching-consent`. Gateway bean loads in mock mode. Migrations present and validate syntactically.

## Gates

Fail-closed consent semantics unchanged. No production V5 matching. No LLM paid calls required.
