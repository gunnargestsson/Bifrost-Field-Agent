# Bifrost-Field-Agent

## Purpose
Claude app that uses the Bifrost MCP server to work with Business Central data.
Scope and architecture: to be decided in planning.

## Conventions
- Never store tokens, keys or secrets in the repo. Use environment variables.
- Do not commit customer data or personal data (names, national IDs, emails). Use synthetic data for tests.
- Production Bifrost environments: read-only by default; confirm before any write.
- Default branch: main
