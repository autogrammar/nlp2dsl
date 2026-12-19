# Ticket 014: Read own verbs after kubectl and docker compose (NLP-021)

- **ID**: ticket-014
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-19

## Goal and scope

Planfile NLP-021. NLP-020, released in nlp2cmd-intent 0.1.3, read every word after `kubectl` as a
subcommand. Requests with the user's own verb lost their command. The same kind of request
started containers when it was about Docker Compose, in all versions.

| Request | 0.1.2 | 0.1.3 | Now |
|---|---|---|---|
| kubectl pokaż pody | `kubectl get pods` | no command | `kubectl get pods` |
| kubectl remove pod nginx | `kubectl delete pods nginx` | no command | `kubectl delete pods nginx` |
| kubectl skaluj deployment web do 3 | `kubectl get deployment` | no command | `kubectl scale ... --replicas=3` |
| docker compose zatrzymaj | `docker-compose up -d` | `docker-compose up -d` | `docker-compose stop` |
| docker compose usuń | `docker-compose up -d` | `docker-compose up -d` | `docker-compose down` |

Only real subcommands of kubectl are now read as such. For other words the request is read as
if `kubectl` was not there. Options such as `-n prod` before the subcommand are skipped. The
version is set to 0.1.4; publishing it is a separate decision.

## Acceptance criteria

- [ ] AC-01: The user's own verb after kubectl or docker compose selects the matching command, never the opposite one.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
