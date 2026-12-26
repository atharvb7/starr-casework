# Discovery, architecture and deployment decision

## Operating decision

Proceed with a synthetic demonstration and a shadow pilot after privacy and clinical governance review. Keep money movement and adverse decisions under authorized human control. The brief's 40,000 claims per month and four-day turnaround are scenario inputs. No time saved has yet been measured with officers.

### Discovery before enabling writes

| Person | Question to resolve | Artifact or acceptance evidence |
|---|---|---|
| Five officers across two shifts | Where does active reading end and waiting for missing information begin? | Observe 30 cases and code handoffs, rework and queue time |
| Claims lead and product owner | Which approval label applies when only small exclusions remain? What is the rounding rule? | Signed examples, including all six label conflicts and a half-rupee boundary |
| Medical reviewer | Which terms count as accident, bilateral cataract, day care or an excluded service? | Approved dictionaries, sample exceptions and escalation path |
| Provider operations | What is the authoritative provider ID, tariff and network status **at admission**? | Versioned hospital roster and override authority |
| Core team | How is remaining floater cover reserved across concurrent claims? Can an accepted write time out? | Reservation API, retry budget and reconciliation runbook |
| Privacy, security and audit | Which documents, models, backups and support staff are in the India boundary? | Data map, approved retention, deletion test and signed access matrix |

## Current path

```mermaid
flowchart LR
    A[Upload or URL hook] --> B[Private job record]
    B --> C[Background worker]
    C --> D[Raster and OCR]
    C --> E[SOAP member lookup]
    D --> F[Evidence and consistency checks]
    E --> F
    F --> G[Admission-date pricing]
    G --> H[Review desk]
    G --> I[Isolated status URL]
    J[Reviewed model notes and exact clauses] --> H
    H --> K[Officer decision and audit]
    K --> L[Explicit sandbox submit]
    L --> M[Reconcile reference and amount]
```

1. A random 128-bit capability identifies a job. The public queue contains synthetic training cases and this browser's saved keys only. Evaluation records are isolated from the desk. Officer uploads keep the original files in a separate private object. The desk renders one page on demand. The eval worker drops originals and extracted page bodies when it finishes, retaining the required result and history.
2. The worker records queued, processing, ready or failed. It overlaps policy lookup and document work, limits packet bytes and page count, and retries a failed page or download once. URL fetches use public IPv4 HTTPS addresses with certificate name checks, no redirects and optional exact hostname allowlisting. The SOAP adapter serializes logins and retries transient errors with bounded backoff.
3. One bill and one summary anchor the extraction. The summary supplies diagnosis and preferred dates. The bill supplies amounts. IDs and supporting fields check consistency. Repeated copies within a packet are counted once. Distinct invoice numbers in a packet cause review. The initial invoice is provisional. Separate-claim reuse triggers a flag on the later record.
4. The deterministic engine checks eligibility, exclusions, room and related fees, cataract and sum-insured limits, then combined co-pay. Round line allowances to whole INR half-up. Allocate the final payable across allowed lines by cumulative rounding so their sum always equals the claim payment. Queries show provisional numbers. The engine uses total sum insured because the sandbox does not expose prior utilization.
5. Network changes trigger recomputation and an audit event. In the desk, reasons are required for acceptance and overrides. A saved decision can be sent with a stable request ID. RECORDED followed by DECIDED with matching reference and money is considered reconciled. On timeout, retry with the original ID. Never issue a fresh ID to clear an uncertain outcome. An unreconciled record stays visible for retry and investigation.

## Scope change and rollback

The pre-2027 decision label preserves the historical gold convention. From 2027 a positive payment below billed is partial. This compatibility choice is separate from the two pricing amendments. The policy version is selected from admission date each time the engine runs. Processing date, file arrival and discharge do not choose a version. An unreadable admission date remains unpriced. From 1 January 2027 the same date or explicit day-care wording qualifies. The six described procedures are examples rather than an extra trigger. Older same-day stays need Annexure II evidence, which the pack does not supply. An unresolved network after the cutoff requires officer input.

Store the original recommendation, calculation version, decision and submission ID. Existing completed records are served from their snapshot. There is no bulk repricing on startup. Pre-cutoff queued claims use the original calculation even when read in January. Compare old and new calculations in shadow, verify the zero-drift report and nine amendment targets, then enable the officer path. For a failed release, pause submissions, hold post-cutoff cases for manual processing and restore the tested prior build for earlier admissions. Reconcile outstanding IDs before resuming. Never automatically reverse a posted decision.

## Five-officer pilot

These thresholds are proposals for sign-off, not achieved results.

| Phase | Scope | Exit conditions |
|---|---|---|
| Baseline, week 1 | Five officers each log 20 consecutive cases under the existing workflow | Capture intake, complete-document time, active minutes, outcome, reopens, plan and legibility |
| Shadow, week 2 | Same officers review 200 additional cases blind to recommendations until recording their own | Independent reviewer resolves all amount differences, every flagged case and a random 10% of agreements. No core writes |
| Assisted, week 3 | Five officers alternate desk and control sessions on 250 comparable cases. Begin with routine in-network inpatient work | No automatic acceptance. Dual approval on rejections, fraud queries, overrides and high-value cases. Daily unmatched-write check |
| Controlled expansion | Begin at 5% of daily flow, then 25%, then 50% | Seven stable days per step, independent review and sign-off from operations and risk |

Measure median active review minutes and p90 elapsed time from complete documents to decision. Stratify by plan, document quality and complexity. Target at least 30% lower median active time and a move from four days to two or fewer on comparable completed cases. Aim for at least 98% critical field F1 and 99% exact payable on the independently verified routine cohort. Track query yield, missed fraud in sampled negatives, overrides, appeal reopens, model fallbacks, duplicate submissions and unmatched core references. Log counts and confidence intervals. A small pilot cannot establish safety for rare events.

Stop writes immediately for a privacy incident, an unapproved rejection, a duplicate payment, an incorrect policy version or unresolved amount mismatch. Notify the shift lead, isolate affected jobs, preserve the original evidence and return the queue to manual operation. Escalate sustained latency or excess queries to operations before expanding.

## Feasibility and production boundary

At 40,000 claims in 30 days the average is about 56 per hour around the clock. Over 22 eight-hour working days the arrival rate is about 227 per hour. A design burst at five times the business-hour rate is 1,136 per hour, or 0.316 claims/s. The scenario implies 400,000–1.6 million pages each month. The pack has only 286 pages.

The measured local OCR stage averages about 0.18 seconds per page. A linear extrapolation to 40 pages is roughly 7.3 seconds per claim, so that burst consumes about 2.3 continuously busy OCR cores. Start load tests with six worker cores and headroom for retries. At six seconds per SOAP operation the burst implies about two simultaneous member lookups. Submission and readback add two operations per completed case. Start with a separately limited core pool and measure against an agreed service budget. These are sizing estimates. There is no claim that a Hobby deployment can support insurer traffic.

**Public synthetic environment.** Vercel compute and the private object store were provisioned in Mumbai (bom1). The [health endpoint](https://starr-casework.vercel.app/api/health) reports the executing region. Private storage, random identifiers and browser separation reduce incidental exposure. Global delivery, control-plane logs, external file hosts and the organizer's sandbox are not independently proven India-only. [Blob quotas](https://vercel.com/docs/vercel-blob/usage-and-pricing) and [function limits](https://vercel.com/docs/functions/limitations) apply. The Hobby plan can suspend service on exhaustion. Cold starts and object persistence add latency.

**Before real data.** Run in an isolated India VPC or an Indian on-prem facility. Use an Indian private core, private model endpoints, approved file hosts, domestic backups and KMS-controlled keys, private DNS and deny-by-default egress. Disable the eval route. Provide SSO, role separation, named officers, provider-specific entitlements, malware scanning, API throttling and redacted telemetry. Keep reviewer devices, support access and disaster recovery inside the approved boundary. Set a purpose-specific retention schedule with legal review and test deletion across replicas. Regional placement alone is not a compliance certificate.

**Before scale.** Replace in-process background tasks with a durable broker, retry leases, dead-letter queue and encrypted source storage. Current job snapshots survive a cold start, but interrupted tasks require re-ingestion. Move decision writes to transactional storage with optimistic concurrency, an outbox, append-only audit retention and scheduled reconciliation. The current audit is a mutable per-job history. The demo lacks SSO, independent approval authority, automatic retention cleanup, a shared cross-browser assignment queue and automatic restart of interrupted jobs. Test failover and restore before real use.
