# Ticket 011: Limit the mcp dependency to version 1

- **ID**: ticket-011
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Planfile NLP-018. `mcp2nlp2dsl` and `nlp2dsl-mcp` declared `mcp>=1.0`. A new
installation got mcp 2.x, which has no `mcp.server.fastmcp`, so the server stopped
with "MCP support requires: pip install mcp2nlp2dsl". The dependency is now limited
to version 1 until the code uses the new `MCPServer` class.

## Acceptance criteria

- [ ] AC-01: The MCP server can be built in a new installation.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
