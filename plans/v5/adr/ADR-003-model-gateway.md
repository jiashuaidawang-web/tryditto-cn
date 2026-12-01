# ADR-003 Model Gateway over Framework

## Decision

Extend `LlmGateway` with a purpose-routed `ModelGateway` facade. Do not activate LangChain4j/Spring AI for MVP.

## Why

Working OpenAI-compatible client, retry/circuit, and mock mode already exist. BOM entries are unused.

## Alternative

Adopt LangChain4j for tool-calling standards later if needed.
