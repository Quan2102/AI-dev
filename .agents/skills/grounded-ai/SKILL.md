---
name: grounded-ai
description: Use when changing prompts, retrieval, citation handling, summaries, quiz generation or AI providers.
---
# Grounded AI

- Domain code depends on the `AIProvider` protocol only. Provider output is untrusted input: validate it in the domain layer.
- Retrieve only `ready` chunks of the authorized workspace.
- Citation IDs must be a subset of the retrieved set. An answer with no valid citation becomes an abstention.
- Invalid structured output is retried once, inside quota, then fails clearly.
- Never report a page number for DOCX or TXT.
- The mock provider is deterministic and extractive. Passing with it says nothing about real answer quality.
- A changed embedding model needs versioned re-embedding, never mixed vectors.
