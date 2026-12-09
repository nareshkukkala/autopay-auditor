
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-a-consented-session-turns-a-statement-into-transactions-plan.md`
  summary: Cap request body size before multipart parsing so limits apply before buffering.
  evidence: `request.form()` buffers every file in memory (up to 10 MB each) before upload_limit is checked.
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-a-consented-session-turns-a-statement-into-transactions-plan.md`
  summary: Add a background idle sweep and a lock around the session store.
  evidence: Expiry only runs inside `SessionStore.get()`, so idle data stays resident with no traffic (INV-8); sync endpoints run in a threadpool.
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-a-consented-session-turns-a-statement-into-transactions-plan.md`
  summary: Strengthen the no-disk test with a 1-10 MB upload and check spooling.
  evidence: `test_nothing_written_to_disk` only lists the temp dir top level after a small PDF.

- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-all-five-launch-banks-parse-at-good-accuracy-plan.md`
  summary: Harden bank parsers for real statements: tolerant CSV headers and short rows, locale-independent month names, reject rows with no amount, reject values with more than 2 decimals instead of rounding.
  evidence: Synthetic goldens are clean; reviewer found these gaps by reading `_table.py` and `hdfc.py`. Settle with the real anonymised statements (OQ-1).

- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-user-unlocks-and-uploads-a-password-protected-statement-in-t-plan.md`
  summary: Web polish: release each qpdf wasm module after use, pre-check the 12-file and 10 MB limits in the browser, add a 375 px layout test, make e2e ports configurable for CI.
  evidence: Quick review found a module-per-decrypt memory leak and untested limits and layout; none breaks a requirement today.

- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-recurring-detection/tickets/story-deterministic-flags-price-increase-duplicate-and-possibly-un-plan.md`
  summary: possibly_unused is missed when only two or three debits surround a long gap, because the cycle is inferred from all gaps.
  evidence: debits Jan, Feb, Jun give a median gap of 75 days, read as quarterly, so the 120-day gap is under 2.5 cycles; settle by inferring the cycle from the shortest regular gaps once real statements show how often this happens.
