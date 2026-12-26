# Casework · Starr Health

[Open the officer desk](https://starr-casework.vercel.app) · [Deployment audit](docs/JUDGE_AUDIT.md) · [Live API health](https://starr-casework.vercel.app/api/health) · [Architecture](ARCHITECTURE.md) · [Pilot](docs/ROLLOUT.md) · [Research and data audit](docs/RESEARCH.md) · [Changelog](CHANGELOG.md) · [CI](https://github.com/atharvb7/starr-casework/actions)

**India AI Open 2026 · Forward Deployed Engineer · Scale**

An officer can trace every proposed rupee to a bill line, check the source page and policy wording, then record a reasoned decision. All public examples are fictional. **Use only synthetic data.**

![Casework showing the review queue, itemised payment and the source invoice](docs/workbench.png)

## Reviewer checklist

- **Setup** · Copy [.env.example](.env.example) to `.env`, supply sandbox credentials and follow [Run locally](#run-locally). Keep secrets out of Git.
- **Test logins** · No desk login is required. Training examples need no credentials on the live site. The server uses organizer-provided sandbox credentials for real ingestion. No personal account is needed.
- **Feature status** · M1 is a proposed pilot. M2–M7 and the flagged evaluation hook are implemented for synthetic use. Live generation and handwriting are optional local features. See [tested scope and gaps](docs/JUDGE_AUDIT.md).
- **AI usage log** · [Build assistance](#build-disclosure), [runtime boundaries](#where-ai-is-used) and [two corrected model errors](docs/RESEARCH.md).

## Try it in two minutes

1. Click **Run sample**. The server creates a three-page test PDF, rasterizes it, reads the pages with Tesseract and applies an isolated training policy. Uma's dialysis is day care. ₹52,000 less ₹2,000 in gloves leaves ₹50,000. Senior 20% plus non-network 15% reaches the 30% ceiling. The proposal is **₹35,000**. Select **Policy v2027.1** to compare with ₹40,000 under the previous calculation.
2. Open **Meera Shah**. Click a date, then a bill item. The panel switches documents. A ₹5,000 cap divided by ₹8,000 daily rent scales linked fees by 0.625. Pharmacy stays whole before co-pay. Check clauses 4.1 and 4.2 under **Policy basis**.
3. Open **Nisha Roy**. Lines sum to ₹23,800 against a displayed ₹33,800. The ₹23,800 proposal stays provisional. Use **Override**, enter a reason, and read **Audit trail**. Training decisions never reach SOAP.
4. Under **Ravi Sen**, set the missing hospital network. Under **Zoya Ali**, notice how a December admission crossing into January retains the prior version.
5. For the real ingestion path choose **New claim**, take a policy number from the organizer's index and select all files from the corresponding folder. The desk reads the sandbox policy, shows scans and OCR text, and allows a separate **Sync to sandbox** after a decision. Only the organizer's test service should be used. Cloud form uploads should stay under 4 MB combined.

## Implementation map

| Requirement | Inspect |
|---|---|
| M1 | [Five-officer pilot, residency, throughput and rollback](docs/ROLLOUT.md) |
| M2 | [PDF rendering, straightening and local OCR](vision.py), [classification and field evidence](extract.py), [worker](service.py) |
| M3 | [Pure pricing functions](rules.py), [local LLM preparation](policy.py), [reviewed citations](models/clauses.json) |
| M4 | [Document consistency](extract.py) and first-seen invoice tracking in [service.py](service.py) |
| M5 | [Officer interface](public/app.js), source pages, comparison, notes, events and elapsed time |
| M6 | [SOAP client](core.py), session refresh, stable request IDs and reconciliation |
| M7 | [Change log](CHANGELOG.md), [dated cases](test_rules.py), [replay](change_eval.py) |
| G1 / G2 | [Evaluation](evaluate.py), [contract tests](test_service.py), persisted job histories |

### Where AI is used

Tesseract reads raster pages. Classification and amount parsing use document features. A second OCR pass and per-item voting can repair a misread only when the independently read total agrees. There is no gold lookup, claim-ID branch or model-generated money.

Local Qwen 3.5 4B interpreted clauses from each one-page wording. The deployed desk retrieves **reviewed, precomputed** notes by plan and applicable clauses, alongside the exact excerpt. This avoids a model call per claim. Two model errors and their corrections are documented in [research](docs/RESEARCH.md). Regenerate drafts with `python policy.py "$PACK/policies"` and review `data/draft.json` before promotion. The M7 note comes from the amendment.

Payment and discrepancy questions read directly from the ledger. Other cloud questions return ranked evidence from the selected claim and its clauses. With Ollama enabled on-prem, a live answer must cite retrieved identifiers and pass a numeric check, otherwise the desk returns snippets. These guards do not guarantee semantic truth. Optional vision transcription appears under a scanned page's **OCR transcript**. Treat handwriting as unverified. English handwriting and a printed Hindi receipt were spot-checked. Handwritten Hindi has not been benchmarked. Model text has no write path to amounts or SOAP.

## Results · 26 December 2026

[Live verification](docs/JUDGE_AUDIT.md) covers 17 independently authored hook checks, nine failure-path checks, a 40-page review, sandbox reconciliation and the desktop and mobile flows. The local test suite exercises 336 pricing combinations and the pack audit compares 36 clause excerpts with the source PDFs.

The evaluator processed **all 60 claims** in index order. Only the first 20 have labels. The set was used during development, so these are regression scores. Hidden performance is unknown.

| Measure | Measured |
|---|---:|
| Exact payable | 20/20 |
| Mean absolute payable error | ₹0 |
| Exact decision, gold-compatible mode | 20/20 |
| Exact decision, literal full-bill mode | 14/20 |
| Field micro F1 | 0.98 |
| Patient, admission, diagnosis F1 | 1.00 each |
| Discharge, billed total F1 | 0.95 each |
| Earlier admissions changed by M7 | 0/60 |

**Decision ambiguity.** Six gold approvals pay 98.46–99.78% of the bill. The default keeps the inferred 98% threshold for admissions before 2027 only. From 1 January 2027 a positive payment below the bill is partial, including small exclusions. This is a calibration choice, not an insurer term. `STRICT_DECISIONS=1` requires payment in full for approval on all dates as the prose specifies. `STRICT_DECISIONS=0` forces the legacy label on all dates. All modes produce identical money. Query has priority over a positive or zero provisional amount. Obtain written label guidance before a pilot.

**Two field disagreements remain.** CLM008 shows ₹97,250 while the lines and gold show ₹57,250. CLM016 shows admission on 16 October and discharge on 14 October, two days earlier. Gold expects 17 October. Both are queries. The hook preserves observed fields. Each field contributes one predicted and one target slot. A wrong value is one false positive and one false negative.

| Serial local pass with live SOAP | Mean | p95 |
|---|---:|---:|
| Policy lookup including amortized login | 4.542 s | 6.047 s |
| Rasterization, classification and OCR | 0.875 s | 1.153 s |
| Parsing, checks and two rule evaluations | 0.50 ms | 0.69 ms |

These are stage times from the initial instrumented pass. The web worker overlaps policy lookup and OCR. HTTP downloads, storage, browser review, cold starts, optional chat and final submission are outside this timing. A subsequent cached replay also checks legacy drift. **₹0 incremental paid API spend** for the test run. Example cost model at an assumed ₹10 per worker-hour and 5.418 serial seconds is ₹0.015 per claim before storage, idle capacity, electricity and human review. Set `INR_PER_HOUR` for a different scenario. Free hosting has quotas.

### M7 before and after

Identical inputs are evaluated with `legacy=True` and admission-date selection. Targets are hand calculated for the approved change. Previous numbers for same-day cases are provisional where duration needed verification. Against amended targets, exact payable rose from **2/9 to 9/9** and MAE fell from **₹3,088.89 to ₹0**.

| Scenario | Previous ₹ | Shipped ₹ |
|---|---:|---:|
| Family, Dec 31 admission through Jan 1, outside network | 11,000 | 11,000 |
| Family, Jan 1 inpatient, outside network | 11,000 | 9,350 |
| Same date, network, high room line | 11,000 | 14,000 |
| Day-care wording and outside network | 11,000 | 11,900 |
| Senior, dialysis, gloves and ceiling | 40,000 | 35,000 |
| Family, day-care cataract and outside network | 35,000 | 29,750 |
| Smart age 61, outside network | 36,000 | 30,000 |
| Smart age 60, outside network | 40,000 | 34,000 |
| Specific wait still active | 0 | 0 |

## Run locally

Use Python 3.12, or Docker Compose. Provide the sandbox credentials from the brief in an untracked `.env` with `CORE_USER` and `CORE_PASSWORD`. Set `ENABLE_EVAL=1` only where the test hook is wanted.

```sh
docker compose up -d --build
curl http://127.0.0.1:8277/api/health
```

Open [the local desk](http://127.0.0.1:8277). To enable the optional local model, add `USE_OLLAMA=1` to `.env`, run `docker compose --profile model up -d` and `docker compose exec ollama ollama pull qwen3.5:4b` with approved model-download access. The offline calculation needs no model download. Replace `CORE_URL` for an authorized private test core. The supplied pack needs the hosted sandbox for live policy data.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt pytest httpx
set -a
. ./.env
set +a
python -m pytest -q
python change_eval.py
PACK=/path/to/unzipped-pack
python evaluate.py "$PACK" --live
# Alternatively fetch policies once and replay offline
python snapshot.py "$PACK"
python evaluate.py "$PACK"
python -m uvicorn service:app --host 127.0.0.1 --port 8276 --no-access-log
```

The pack directory contains `claims_index.json`, `gold_set_20.json`, `policies/` and `claims/`. Snapshots stay under ignored `data/`. `HOSPITAL_NETWORKS` optionally supplies a JSON object mapping exact hospital names to booleans. An explicit hook value takes precedence. The sample pack contains no verified directory. The officer can resolve an unknown network before a 2027 decision.

## Evaluation API

`POST /api/eval/claims` accepts exactly the four requested inputs. Use a reachable HTTPS PDF, JPEG or PNG URL. A single PDF can contain multiple pages. Pass the original policy number and actual network flag.

```json
{"claim_id":"example-1","policy_number":"REPLACE_WITH_SANDBOX_NUMBER","files":["https://starr-casework.vercel.app/api/example.pdf"],"network":false}
```

The example PDF is invented, so pairing it with an unrelated sandbox policy should raise an identity query. POST returns only `{"status_url":"…"}`. GET that URL every 2–3 seconds until `ready` or `failed`. Result is null before completion or on failure. The ready result contains only `decision`, `payable_amount`, `claim_type`, `fraud_flags` and `fields` with the five required keys. Status URLs are capabilities. Keep them private.

For a fork, create a Mumbai Vercel project and private Blob store in `bom1`, link the store, set `PRIVATE_STORE_ID` to its delivery subdomain prefix, configure `PUBLIC_ORIGIN`, credentials and the eval flag, and deploy the repository root. Restrict `FILE_HOSTS` to comma-separated approved origins when known. [Deployment limits and production gaps](docs/ROLLOUT.md) apply.

## Build disclosure

Built with substantial OpenAI Codex assistance across research, implementation, testing, debugging, deployment and documentation. Qwen was run locally for policy notes and a handwriting experiment. The applicant must independently understand and defend the work. The original claims, organizer ZIP, gold file, member snapshots and credentials are excluded from this repository.

[Recorded replay output](docs/replay.txt) · [Synthetic amendment runner](change_eval.py)
