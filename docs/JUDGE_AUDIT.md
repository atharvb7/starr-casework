# Independent-style deployment audit · 26 December 2026

**Scope.** This is a self-audit using the published brief. There is no access to AccioJob's private cases, grader, scoring weights or employer decisions. Tests used the public [production URL](https://starr-casework.vercel.app), the supplied sandbox, invented documents and the supplied synthetic pack. No test touched a real insurance core.

## Verdict

The synthetic demonstration is ready for review. The strongest evidence is the trip from a fresh URL through raster OCR, a remote policy lookup and deterministic pricing to a correctly shaped status result. The highest remaining risks are unfamiliar document layouts, cold-start latency, a free-host quota and the absence of production controls described below.

| Requirement | What was verified | Residual risk |
|---|---|---|
| M1 | [Discovery and rollout](ROLLOUT.md) covers five officers, measurable gates, scenarios, capacity and rollback. The live health endpoint reports bom1. | No actual pilot, independent residency certification or load test at insurer volume. |
| M2 | Reversed file order on all 60 packets. Live JPEG plus PDF, rotated pages, whole rupees, Indian dates and a 40-page packet. Original file round trip matched byte for byte. | In-process background jobs can be interrupted. One final bill and one summary are required. Small generated PDFs do not prove large phone-photo batch uploads fit cloud limits. |
| M3 | 20/20 exact gold payouts, nine independent before/after cases, linked and exempt charges, waiting and ceiling checks. Plan excerpts and reviewed model notes were opened in the desk. | Live public notes are precomputed. Local generation and handwriting require Ollama. Gold lacks any labeled rejection. |
| M4 | Every requested flag was triggered individually online. A retry with the original ID was clean, the same bill under another ID was queried, and an extra copy within one packet counted once. | Invoice-number matching is a lead. Similar-looking reissued bills, number collisions and dependants need a human. |
| M5 | Browser checks on desktop and 390 px viewport exercised dates, bill links, model notes, answer evidence, override, network, price comparison and scanned pages. Tested invalid reasons and excessive amounts. | Browser-specific queue and job history. Simultaneous edits require transactional locking before production. |
| M6 | Real sandbox policy lookup, decision submission, readback and repeat sync. The second sync kept the same request ID and event count. Expired-session and busy faults were injected in tests. | No production transfer, no guarantee every sandbox fault occurred live. |
| M7 | Dec 31 through Jan 1, Jan 1 admission, text-only and same-day triggers, out-of-network, Senior ceiling, Smart 61+, cataract and waiting. [Changelog](../CHANGELOG.md) and reproducible numbers in README. | The legacy approval label is inferred from six contradictory gold records. |
| G1 / G2 | Field F1, amount, both label conventions, cost model and stage times. Review and sync events recorded. | ₹0 paid test spend excludes infrastructure and people. Job histories are mutable. |
| Extras | Docker health and local browser flow. Local Qwen transcribed a printed Hindi receipt and an English handwritten prescription. Unrelated questions produced no matching evidence. | No handwritten Hindi ground truth. These spot checks are not a language benchmark. |

## Measured evidence

- Two complete runs passed **17/17 each** on the production alias. The [measurements](live-checks.csv) include polling time. The second run's median POST took 1.13 seconds and median observed completion took 9.53 seconds. The slowest POST took 6.49 seconds. The longest observed completion across both runs was 24.55 seconds. Reuse the returned status URL rather than assuming a fixed sleep is sufficient.
- All nine negative checks behaved as expected. The reversed local hook replay reached ready on 60/60 packets, matched 20/20 labeled decisions and amounts, and matched 98/100 field slots. All 36 stored policy excerpts matched the supplied page text. These numbers do not establish accuracy on private claims.
- The 40-page retest reached ready in 11.77 seconds, and a separate repeat took 17.84 seconds. Both preserved the original file and showed a ₹9,350 proposal after setting the network. The first retest also exercised the explicit sandbox write.
- 47 local automated tests passed, including a 336-combination payment invariant test. The browser flow passed on both Docker and the public site.

## Live hook matrix

[The runner](../judge.py) creates unique invoice numbers and uses local synthetic member snapshots to author documents. It stages them through the regular upload endpoint. The evaluation worker downloads the original attachments via HTTPS and performs its own OCR and SOAP reads. The two modes have separate duplicate indexes. The runner posts sequentially, polls each URL to terminal state and compares every returned field, decision, amount, type and flag against hand-specified expectations. It does not call the pricing engine for expected amounts. A public run creates synthetic records and consumes hosting quota.

| Case | Expected decision | ₹ | Distinguishing assertion |
|---|---|---:|---|
| Dec 31 admission | partial | 11,000 | No network share despite January discharge |
| Jan 1 split JPEG/PDF | partial | 9,350 | Family room adjustment before 15% |
| Same ID retry | partial | 9,350 | No false duplicate |
| Different ID, reused invoice | query | 9,350 | duplicate_bill |
| Day-care wording, overnight dates | partial | 11,900 | No room reduction |
| Same day, in network | approve | 14,000 | No cut without explicit text |
| Senior, whole-rupee dialysis | partial | 35,000 | Gloves removed, 30% ceiling |
| Smart older member | partial | 30,000 | 10% plus 15% |
| Senior cataract | partial | 21,000 | ₹30,000 limit before ceiling |
| Recent cataract policy | reject | 0 | Specific waiting period |
| Summary age conflict | query | 9,350 | name_age_mismatch |
| Reversed chronology | query | 9,350 | impossible_dates |
| Printed total inflated | query | 9,350 | total_mismatch |
| One percent excluded | partial | 49,500 | New admissions require full payment for approval |
| Rotated pages | partial | 9,350 | OCR and evidence orientation |
| Repeated invoice page | partial | 9,350 | Never double count |
| Day/month/year dates | partial | 9,350 | ISO output |

### Findings fixed during this audit

- Initial tests reproduced an unreadable sideways packet, missing integer bill lines, invalid local dates, an unnecessary cataract query and a small deduction labeled as approval. The four document issues now have regression tests. The label convention is explicit in the [README](../README.md).
- Returning base64 images in every status response risked oversized responses. Source files now live in a separate private object and the desk requests only the selected page. The 40-page sample used two claim pages and 38 simple laboratory pages. Its job JSON was about 9 KB. Checked pages 1, 2 and 40.
- A rapid network correction followed by an override exposed a stale read. A random query string was insufficient. The storage adapter now uses the private [consistent-read mode](https://vercel.com/docs/vercel-blob/private-storage#consistent-reads). In the retest, both sync requests reported reconciliation and the audit count stayed at nine.
- A model gave an unhelpful response when asked the exact payable. Financial questions now bypass generation. The answer separates the engine recommendation from any final officer amount. Clause 4.2 exemption questions return the original text.
- Five malformed POST bodies returned 422, two unknown or wrong-mode status keys returned 404, and an unknown policy and an unavailable source both reached failed with null result. These are expected validation or terminal failures, not scored as successful claims.

## Reproduction

Run from the repository root with the README environment and the synthetic pack. Use an isolated demo account and approved sandbox only. No script requires organizer data to be committed.

```sh
python -m pytest -q
python change_eval.py
python snapshot.py "$PACK"
python -m checks.pack "$PACK"
ORIGIN=https://starr-casework.vercel.app
python judge.py "$ORIGIN" "$PACK"
python -m checks.negative "$ORIGIN" "$PACK"
python -m checks.long_packet "$ORIGIN" "$PACK"
pip install playwright
python -m playwright install chromium
python -m checks.browser "$ORIGIN"
```

The local pack replay substitutes the file transport and previously fetched policy snapshots only. It uses a temporary empty duplicate index and sends files in reverse order with network false. The hook is unaffected by that flag for these 2026 admissions. The live runner prints POST seconds and total observed seconds including polling. The long-packet check stops after an officer override by default. Only add `--sync-sandbox` to that command when you intend to record an invented query on the sandbox. CI uses the isolated test suite and amendment replay only.
