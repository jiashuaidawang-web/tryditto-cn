# ADR-002 No Default Multi-Agent Runtime

## Decision

Do not ship a mesh of long-running Agents. Use logical User Agent state, workflows, state machines, and bounded LLM nodes.

## Why

E2 showed no strict gain over E1 on the frozen development set; complexity and cost rise faster than evidence. Deterministic gates must own publish/consent.

## Alternative

LangGraph4j multi-agent orchestration — defer until a measured gain requires it.
