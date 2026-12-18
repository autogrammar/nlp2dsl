# Ticket 012: Score a matched phrase by its length, not by the number of synonyms (NLP-019)

- **ID**: ticket-012
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-18

## Goal and scope

Planfile NLP-019. The confidence of an intent was the number of matched phrases divided
by the number of all its phrases, so every added synonym made the others weaker. At the
threshold that nlp2cmd uses (0.3), 613 of the 1474 built-in phrases with several words
were rejected when given alone, e.g. "system prune".

A request that is a whole phrase of an intent, apart from words such as "please", now
selects this intent before single words are compared. "restart serwis" therefore no longer
means `reboot`. A single word, or a phrase inside a longer request, does not decide:
that would ignore the rest of the request.

## Acceptance criteria

- [ ] AC-01: A request that is a whole phrase of an intent selects it, no matter how many synonyms the intent has.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
