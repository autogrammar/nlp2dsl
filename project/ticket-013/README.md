# Ticket 013: Read the subcommand before choosing a docker, kubectl or restart command (NLP-020)

- **ID**: ticket-013
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Planfile NLP-020. Some requests gave a command that does something else, or the opposite:

| Request | Before | Now |
|---|---|---|
| docker compose down | `docker-compose up -d` | `docker-compose down` |
| stop docker compose | `docker-compose up -d` | `docker-compose stop` |
| restart serwis nginx | `reboot` | `systemctl restart nginx` |
| kill container web | `docker ps` | `docker stop web` |
| wyczyść tabelę users | `clear` | `TRUNCATE TABLE users;` |
| kubectl drain node1 | `kubectl get pods` | no command, asks for the node |

The subcommand of `docker compose` and `kubectl` is now read before the general rules.
The computer is restarted only when the request names it. "restart" alone gives no
command.

## Acceptance criteria

- [ ] AC-01: A request never selects the opposite command, and only an explicit request restarts the computer.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
