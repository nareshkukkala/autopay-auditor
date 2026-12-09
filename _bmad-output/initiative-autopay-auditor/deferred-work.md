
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

- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-recurring-detection/tickets/story-masked-narrations-get-claude-names-categories-and-explanatio-plan.md`
  summary: CSV-only sessions send no account holder name to the masker because CSV exports carry no header.
  evidence: `holder_name` reads only the PDF header; a holder name printed inside a CSV narration is still masked only if a PDF from the same account was uploaded. Settle with real CSV exports.
- source_plan: `_bmad-output/initiative-autopay-auditor/tickets/epic-recurring-detection/tickets/story-masked-narrations-get-claude-names-categories-and-explanatio-plan.md`
  summary: The Claude path has never run against the real API; OKR-5 and OKR-7 are unmeasured.
  evidence: the three `llm` tests skip without `ANTHROPIC_API_KEY`; the naming score is a first-word proxy, and OKR-7 needs two reviewers to rate `eval/out/explanations.md`. A person supplies the key and the raters.

- source_plan: story-the-api-stores-an-action-per-item-and-returns-savings-with-u-plan.md
  summary: The count-only event lines carry no report key, so OKR-8 (median yearly rupees per report) and OKR-10 (share of reports with a Cancel or Dispute) cannot be derived from them alone.
  evidence: Review of story 4.1; the log forbids a session id. Needs a rule such as the last `action_value_marked` per report, or a report-end line, before launch measurement. `/events` also has no rate limit.

- source_plan: story-a-user-reads-the-report-and-marks-keep-cancel-or-dispute-plan.md
  summary: The report filter and scroll position reset when the user returns from Item detail (focus returns to the card).
  evidence: Review of story 4.2. Back is a fresh navigation to /report; keeping the filter in the Session context and restoring scroll would fix it. Also cosmetic: dim the savings bar while a save is in flight, show the Got it notice after Yes, place the mark-unused error under the field.

- source_plan: story-a-user-gets-cancellation-steps-and-a-dispute-draft-with-the-plan.md
  summary: Story 4.3 polish left open: a flag that arrives after the user edits the draft does not rewrite the paragraph; the subject line shows one amount when debits differ; the stored cancellation date is not shown on return; status messages mount with their text (use persistent live regions); feedback options need a fieldset; the sheet is a centred dialog, not a bottom sheet; cancel_guide_opened counts every mount; the draft says Rs and ungrouped amounts.
  evidence: Review of story 4.3. None blocks use; the owner still reviews guidance.json and supplies grievance links before launch.

- source_plan: story-a-user-is-asked-seven-days-later-whether-the-cancellation-wo-plan.md
  summary: Story 4.4 polish left open: Show me the steps needs a note on the upload page; full (not just blocked) storage is not detected; focus and persistent live regions after answering; the card body should show the date the due rule used; Clear all reminders has no confirmation; the reminder switch is one global preference; no test walks Flow 5 through to Charged after you cancelled.
  evidence: Review of story 4.4. None blocks use.

- source_plan: story-a-user-downloads-a-one-page-savings-summary-that-matches-the-plan.md
  summary: Story 5.1 polish left open: the PDF says Possibly for items the user already confirmed as theirs on the report; Prepared-on date uses the server's time zone; savings_exported logs at build time not at save; rupee grouping lives in both lib/format.ts and report.py; no Playwright check reads the PDF or runs at phone size; a rupee glyph would need an embedded font.
  evidence: Review of story 5.1. None blocks use.

- source_plan: none
  summary: Resolved 2026-12-09: /events now has a shared 600-per-minute limit (429 rate_limited) and the consent check uses an in-memory set instead of re-reading consent.jsonl per request. Still open: consent.jsonl is a local file (needs durable storage on a host that resets its disk), and OKR-8 and OKR-10 still lack a per-report key to count one report once.
  evidence: Whole-build review, then the log fixes.

- source_plan: none
  summary: Resolved 2026-12-09: the per-report key. The API writes one `report_ended marked=N savings_band=...` line as each Session that built a report ends, replacing the per-change action_value_marked line. OKR-10 is the share of report_ended lines with marked above 0; OKR-8 is read per band; OKR-9 stays report_viewed.
  evidence: Whole-build review follow-up. A Session that never built a report logs nothing.

- source_plan: none
  summary: Resolved 2026-12-09 as far as code can: consent is flushed to disk before a Session exists, a failed write returns 503 consent_not_recorded and starts no Session, and services/api/README.md says CONSENT_LOG_PATH must point at a persistent volume on hosts that reset their disk. Still the owner's: pick the host and mount that volume (or move consent to a database).
  evidence: Whole-build review follow-up.

- source_plan: none
  summary: Resolved 2026-12-09 (API): an upload body over about 11 MB is refused from its Content-Length before it is read; the Session store has a lock and a 60-second background sweep so idle data is deleted without traffic; a 5 MB upload test proves nothing reaches the temp directory (Starlette's 1 MB spool threshold is never hit by the parser path).
  evidence: Closes the first three ingestion items above.
- source_plan: none
  summary: Still open and why. Needs real statements or exports (OQ-1): bank-parser hardening, possibly_unused on short histories, CSV holder names. Needs a person: the Claude API key and two raters for OKR-5 and OKR-7, guidance review, grievance links. Needs a product call: the PDF's Possibly label after a Yes answer (the API does not hold that answer), a per-bank reminder switch, a bottom-sheet design. Pure UI polish from the 4.2 to 4.4 reviews and the web upload items (wasm release, browser-side limit pre-check, 375 px layout test, configurable e2e ports) is untouched; none breaks a requirement.
  evidence: Not attempted in this pass.

- source_plan: none
  summary: Resolved 2026-12-09 (web): the upload page refuses files over 10 MB and a 13th file before sending; Clear all reminders asks first; the report keeps its filter when you return from Item detail; e2e ports are set by E2E_API_PORT and E2E_WEB_PORT. The 375 px viewport is already the default for every Playwright test. Still open: scroll position on return, persistent live regions and fieldset for feedback options, the bottom-sheet design, qpdf wasm release, dimming the savings bar while saving, draft rewrite on late flags, and the Charged-after-cancel e2e walk. No test covers the kept filter.
  evidence: Web polish pass.

- source_plan: none
  summary: Resolved 2026-12-09 (web, second pass): scroll returns to the card you left; the savings bar dims while a choice saves; error and status messages are persistent live regions; feedback options sit in a fieldset; the feedback sheet is a bottom sheet; an edited dispute draft offers a rewrite when a late flag arrives; unlock frees the statement files after each use; Flow 5 is tested through to Charged after you cancelled. Not verified by test: the dimming, the bottom-sheet look, the stale-draft offer, memory release. The wasm module is dropped for collection, not proven freed.
  evidence: Web polish pass 2.

- source_plan: none
  summary: Resolved 2026-12-09: the parsed and enrich log lines no longer carry the Session id, and a filter replaces any session id in the server's request log with <session>. Not covered: a reverse proxy or host in front of the API keeps its own access log with full URLs; configure it to drop or mask /sessions/<id> paths.
  evidence: Final review finding.

- source_plan: none
  summary: Resolved 2026-12-09: possibly_unused now fires after as few as three debits (the cycle is the typical short gap, not the median); parsers refuse amounts with more than 2 decimals, rows with no amount, tolerate CSV header spacing and case, and skip blank lines. Golden set still 100%. Left: locale-independent month names (Python defaults to English month names unless the locale is set, so untested risk is low), and everything below.
  evidence: Both gaps were fixed against synthetic data only; real statements may still need more.
- source_plan: none
  summary: Cannot be fixed in code. Real anonymised statements (OQ-1) for parser and flag tuning and for CSV holder names; ANTHROPIC_API_KEY plus two raters for OKR-5 and OKR-7; guidance.json review and bank grievance URLs; a product call on the PDF's Possibly label after a Yes answer and on a per-bank reminder switch; a host with a persistent volume.
  evidence: Needs a person or data this repository does not have.

- source_plan: none
  summary: Resolved 2026-12-09: the PDF drops Possibly for items you answered Yes on the report. The browser sends only those item ids with the download (?mine=); the API keeps no answer. Low-confidence names still say Possibly, as on the report. No end-to-end test opens the PDF after a Yes.
  evidence: Owner request after the final review.

- source_plan: none
  summary: Resolved 2026-12-09: the reminder switch is per item. Cancel starts a reminder unless that item's switch was turned off; the old global preference is gone (a stored autopay.remind value is ignored). Clear all reminders also forgets the per-item opt-outs.
  evidence: Owner request.

- source_plan: none
  summary: Resolved 2026-12-09: bank date parsing and the PDF date no longer depend on the server locale for month names; services/api/Dockerfile added (consent path /data/consent.jsonl on a volume). The Dockerfile was never built, because the Docker daemon was not running here.
  evidence: Last code-fixable items. What remains needs real statements, an API key and raters, guidance review, grievance URLs, a host (mount the volume, mask session ids in its request log), CSV holder names, and proof that unlock frees its memory.
