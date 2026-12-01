# ADR-004 PostgreSQL Authority / Vector Derived

## Decision

Authoritative business state and trusted knowledge live in PostgreSQL. Qdrant (and embeddings) are rebuildable derived indexes, never the sole source of consent or confirmed facts.

## Why

Revocation, audit, and CAS snapshots require relational authority. Research and V4 isolation already treat vectors as secondary.
