# Ticket 009: Test the packages in Platform CI

- **ID**: ticket-009
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Platform CI did not start for a change in `packages/**`, and it never ran the tests
of the packages. A change such as #10 therefore had no required check, and the MCP
server was broken without notice (NLP-018).

The workflow now starts for `packages/**` and runs the tests of each package.

## Acceptance criteria

- [ ] AC-01: A change in packages/** starts Platform CI, which runs the tests of every package.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
