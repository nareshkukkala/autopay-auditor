---
id: 3
type: story
title: "Masked narrations get Claude names, categories and explanations"
parent: epic-recurring-detection
covers: ['E03-REQ-14', 'E03-REQ-15', 'E03-REQ-16', 'E03-REQ-17', 'E03-REQ-18', 'E03-REQ-19', 'E03-REQ-20', 'E03-REQ-21']
okrs: ['OKR-5', 'OKR-6', 'OKR-7']
invariants: ['INV-3', 'INV-4', 'INV-5', 'INV-6', 'INV-9', 'INV-10']
context: ['_bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md', 'eval/golden/README.md']
after: [2]
refined: true
hitl: true
risk: high
---

# Masked narrations get Claude names, categories and explanations

## Description

The API masks every narration, asks Claude for a merchant name, category, explanation and confidence, and checks the reply before it reaches the report. A person provides the Anthropic API key and rates explanations for the harness.

## Requirements

- **E03-REQ-14 — Mask first:** The API shall replace digit runs of four or more, UPI handles and the account holder name in every narration before any Claude request.
- **E03-REQ-15 — Enrich:** WHEN narrations are masked, the API shall request merchant name, category, explanation and merchant confidence from Claude for each item.
- **E03-REQ-16 — Numbers stripped:** IF a Claude text field contains an amount or date, THEN the API shall replace that field with a template built from code values.
- **E03-REQ-17 — Fallback:** IF a Claude request times out, fails or returns invalid output, THEN the API shall show the raw narration with low confidence.
- **E03-REQ-18 — Unrecognised:** IF an item's merchant confidence is low, THEN the API shall raise `unrecognised` and mark the item for an Is this yours prompt.
- **E03-REQ-19 — Spend limits:** The API shall make at most five Claude requests per Session, batch up to 25 items per request, and allow 20 seconds and one retry.
- **E03-REQ-20 (OKR-5) — Naming gate:** WHEN the harness runs with the `llm` marker, it shall score merchant naming against the golden labels.
- **E03-REQ-21 (OKR-7) — Explanation gate:** WHEN the harness runs with the `llm` marker, it shall collect explanations for two-reviewer rating.

## Invariants & Boundaries

- Binding invariants: `INV-3` (code writes every number), `INV-4` (LLM writes no numbers), `INV-5` (masked LLM input), `INV-6` (masking scope), `INV-9` (no training use), `INV-10` (ask, don't guess)
- Must not change: item grouping, cost and the three code flags; the report never blocks on Claude (spine AI boundaries).
- Out of this story: the "Is this yours?" screen itself (report epic E04) and the LLM fallback parser (parked).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E03-REQ-14 | Narrations holding account digits, a UPI ID and the holder name | Placeholders in place of each | Masker unit tests |
| E03-REQ-15 | Fake Claude client | Request holds only masked narrations, one batch per 25 items | Request-capture test |
| E03-REQ-16 | Reply with a rupee amount or date | Field replaced by a code-built template | Negative test |
| E03-REQ-17 | Timeout, error, invalid reply | Raw narration shown, confidence low, report still returned | Negative test |
| E03-REQ-18 | Cryptic debit `XYZPAY 0042` | `unrecognised` flag and prompt marker | API test |
| E03-REQ-19 | 130 items in one Session | At most five requests | Request-count test |
| E03-REQ-20/21 | `pytest eval/ -m llm` | OKR-5 scored; explanations written out for rating | Harness with a real key |

Verify: With an API key set, upload the synthetic statement, fetch recurring items, and see names and explanations with no amount in any text; run `pytest eval/ -m llm`.

## References

- parent — _bmad-output/initiative-autopay-auditor/tickets/epic-recurring-detection/epic-recurring-detection.md, section Requirements
- architecture — _bmad-output/initiative-autopay-auditor/arch-spine-autopay-auditor.md (AD-5, AD-6, AD-7, AI and probabilistic boundaries)
- source — input/PRD AutoPay Auditor.md, section Functional requirements (FR-5) and AI eval plan

## Notes

- Decision: 2026-12-09 — Claude is called only from this story; tests use a fake client so the default run needs no key.
- Open question: Which person rates explanations (OKR-7, two reviewers) and when; the harness only collects them.
- Risk is high because masking failures leak account details; the builder adds one check beyond the criteria: a scan of every captured request for the fixture's account number, holder name and UPI IDs.
- Decision: 2026-12-09 — The Claude calls can run on the user's claude.ai subscription through the Claude Code CLI (`CLAUDE_BACKEND=cli`, after `claude auth login`) for local runs and the eval. A deployed service for other users still needs an API key.
