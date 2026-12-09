
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-a-consented-session-turns-a-statement-into-transactions-plan.md`
  summary: Cap request body size before multipart parsing so limits apply before buffering.
  evidence: `request.form()` buffers every file in memory (up to 10 MB each) before upload_limit is checked.
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-a-consented-session-turns-a-statement-into-transactions-plan.md`
  summary: Add a background idle sweep and a lock around the session store.
  evidence: Expiry only runs inside `SessionStore.get()`, so idle data stays resident with no traffic (INV-8); sync endpoints run in a threadpool.
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-statement-ingestion/tickets/story-a-consented-session-turns-a-statement-into-transactions-plan.md`
  summary: Strengthen the no-disk test with a 1-10 MB upload and check spooling.
  evidence: `test_nothing_written_to_disk` only lists the temp dir top level after a small PDF.
