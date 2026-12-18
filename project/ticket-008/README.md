# Ticket 008: Match whole words and prefer the verb in intent detection (PLF-160)

- **ID**: ticket-008
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Planfile PLF-160 (autogrammar/nlp2cmd). The intent detector found its terms inside
other words: "remove file" contained "move file", "skill list" contained "kill ".
For a Kubernetes resource the name alone decided, so "restart deployment web" only
listed deployments.

Terms now have to start where a word starts. A verb at the start of the request
decides what happens to the resource. Version 0.1.3.

## Acceptance criteria

- [ ] AC-01: The requests named in PLF-160 give the right intent.
- [ ] AC-02: Nothing is deleted when the request does not start with a verb for it.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
