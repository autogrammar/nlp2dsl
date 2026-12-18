# Ticket 010: Repair the scripts that Platform CI runs

- **ID**: ticket-010
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Platform CI failed on `main` in both required jobs. Neither job installed
`backend/requirements.txt`, so `httpx` and `pydantic-settings` were missing. The
contract drift check then had a second error: `backend` and `nlp-service` both
have a package named `app`, and the second import got the first one.

`install-local-deps.sh` now installs the backend requirements, and the drift check
forgets the `app` package before each import.

## Acceptance criteria

- [ ] AC-01: Both jobs of Platform CI pass.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
