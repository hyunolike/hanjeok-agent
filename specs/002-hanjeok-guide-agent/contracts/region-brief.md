# Internal regional forecast evidence selection

`POST /internal/region-brief` is an authenticated batch API. Public `/guide/ask` is unchanged. Require `Authorization: Bearer <GUIDE_INTERNAL_SECRET>`, configured on both services. Missing configuration fails closed. Body limited to32KiB, current KST runDate, one of17 administrative regionCodes,64-character snapshotHash and at most40 verified evidence records.

Input evidence carries id, kind(peak/holiday/weekend/festival/history/limitation), date and text. The model receives only opaque indexed tokens with kind/date. Raw external names, prose, URLs and source IDs never enter its prompt. The existing provider and shared request pacer are reused with one attempt and85-second timeout; no fallback provider.

Result is `{snapshotHash,selectedIds,model}`. IDs must be unique supplied facts,1–6selections including a peak. Hanjeok validates the response again and renders original verified facts. Historical visitor means and overlapping dates are descriptive context, not causal effects or decomposition of the external forecast model.

Admission is shared with public requests; cancellation retains admission until the synchronous call completes. Hanjeok's PostgreSQL ledger persists a maximum of2attempts per region/day and1successful result; completed regions are skipped. The endpoint is not a second public question API. A missing/failed response is not published as a synthetic agent explanation.

400invalid input,401missing/wrong secret,413oversize,429busy,503model/validation failure. Responses never include provider errors or secrets.
