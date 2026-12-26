# Casework architecture

[Try the desk](https://starr-casework.vercel.app) · [Setup and evidence](README.md) · [Pilot, capacity and rollback](docs/ROLLOUT.md) · [Verification](docs/JUDGE_AUDIT.md)

Casework proposes an amount to a claims officer. Only a separate, explicit officer action sends a recorded decision to the organizer's sandbox. The demonstration is for synthetic documents.

```mermaid
flowchart TD
    U[Officer upload] --> Q[FastAPI job and private key]
    E[Flagged evaluation POST] --> Q
    Q --> W[Background task]
    W --> D[Attachments or bounded HTTPS fetch]
    W --> P[SOAP GetPolicy]
    D --> V[Rasterize, straighten, OCR, classify]
    P --> X[Extract fields and check consistency]
    V --> X
    X --> F[Check first seen bill by mode]
    F --> A[Admission date and deterministic ledger]
    A --> J[(Private job snapshot)]
    J --> G[Eval only: status and result]
    J --> R[Officer only: evidence and proposal]
    C[Reviewed policy excerpts and notes] --> R
    R --> N[Resolve network]
    N --> A
    R --> H[Accept or override with reason]
    H --> B[Closed snapshot with request ID]
    B --> S[Explicit sandbox sync]
    S --> T[Read back reference and amount]
```

## Boundaries

- [Browser](public/app.js) holds queue keys locally. [FastAPI](service.py) owns validation, state transitions and worker scheduling. A job is queued, processing, then ready or failed. Only the desk can close a ready case. Reconciliation is tracked separately. The six fixture cases use synthetic text. Run sample renders and reads a generated PDF with an isolated policy. Neither training path can sync.
- [Downloads](download.py) restrict address, transport and size. [Vision](vision.py) reads pixels. [Extraction](extract.py) identifies bill lines and summary fields with page references. Policy lookup overlaps document work. Unusable required evidence fails processing. Inconsistencies on readable evidence can yield a query with a provisional payment.
- [Pricing](rules.py) consumes evidence, policy and network. Admission selects the rule version. Eligibility, exclusions, room adjustments, limits and capped co-pay produce an allocated whole-rupee ledger. Flags and holds take precedence over monetary labels. See [label ambiguity](README.md#results--26-december-2026) and [change evaluation](change_eval.py).
- [Policy preparation](policy.py) uses local model drafts and reviewed [excerpts](models/clauses.json). Model answers have no path to set payment or initiate [SOAP](core.py). The cloud desk retrieves evidence without runtime generation.

## Logical data model

| Record | Key and lifetime | Contents |
|---|---|---|
| Job | Random 128-bit capability per ingestion | Mode, timestamps, status, audit events and progress. Completed eval snapshots retain status, mode, creation time, audit and result. Polling exposes only status and result. |
| Officer evidence | Embedded in job plus separate random bundle key | Policy snapshot, extracted claim, file and page coordinates, OCR text and original bytes encoded as base64 in the bundle. Scans are rendered on demand. |
| Analysis | Embedded in officer job | Version, line amounts and reasons, limits, share, holds and result. Amended cases also keep a previous-rule amount for comparison. |
| First invoice | SHA-256 of mode and uppercased bill number, create once | First claim reference. A different reference triggers review. Reused numbers can collide across hospitals. |
| Decision | Embedded in closed job | Final values, reason, time, stable UUID derived from job key, sync events and reconciliation flag. Repeated sync after a match returns the existing record. |

[Storage](storage.py) uses disk locally and private Blob in the cloud. Local replacement uses a temporary file and rename. Private reads bypass cache to avoid stale review state. Possession of a job URL grants access to that job. There is no automatic expiry policy. Keep URLs private.

## Tradeoffs and production changes

The same pricing function serves both interfaces. A small in-process worker keeps the free demo simple. Snapshots survive cold starts but an interrupted worker cannot resume. Stale eval polls return failed after 300 seconds. Whole-object updates can race. Stable request IDs help retries within one job, without guaranteeing exactly-once delivery across uploads.

The Mumbai demo does not establish end-to-end residency. Before handling real data require an approved India-only environment, identity and access controls, a versioned provider directory and available-cover ledger, retention and deletion controls, a durable queue, transactional decisions with concurrency checks and an outbox, immutable audit storage and reconciliation workers. The [rollout plan](docs/ROLLOUT.md) describes pilot gates and stop conditions.
