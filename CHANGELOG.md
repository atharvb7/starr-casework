# Changelog

## 2026-12-26 · Deployment audit

- Corrected parsing of integer charges, Indian-format dates and rotated scans. Treat a cataract surgery line as an eligible procedure before applying waits, limits and co-pay.
- Preserve pre-2027 approval labels. A positive payout below billed is partial for 2027 admissions by default. This resolves a legacy gold-label conflict without changing payments.
- Store original uploads privately, serve page images on demand and display the source behind each discrepancy. Prevent stale reads after network edits and reject contradictory overrides.
- Ground payment questions in the calculated amounts, including a separate final officer decision. Added [live regression and browser checks](docs/JUDGE_AUDIT.md).

## 2026-12-26 · Admission-year amendment

Starr approved day-care and outside-network cost sharing for admissions on or after **1 January 2027**. Shipped both behind an admission-date predicate in the rules engine so an older claim can finish processing without acquiring new terms.

- Same-date treatment or explicit day care / day-care in the discharge summary bypasses sections 4.1 and 4.2. Waiting periods, 5.1 exclusions, cataract limits and co-pay remain active.
- A confirmed non-network hospital adds 15 percentage points to the base plan share after deductions and limits. Apply a combined ceiling of 30%. The hook's Boolean wins. The workbench can use a hospital directory, document evidence or an officer selection.
- Officers see type, effective version, explanation and prior-version comparison. Evaluation adds only `claim_type` to a ready result, with values `inpatient` and `daycare`.
- Verified nine before/after scenarios, birthday and cutoff boundaries, repeated documents, SOAP retries and the 60-claim legacy replay. [Results](README.md#results--26-december-2026) and [rollback](docs/ROLLOUT.md#scope-change-and-rollback).

The legacy comparison is a test switch inside the same build. It is not a claim of a separate earlier production release.
