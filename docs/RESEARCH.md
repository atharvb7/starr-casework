# Research brief and data audit

Prepared 26 December 2026. This separates published facts, observations on the supplied synthetic pack and operational proposals. It does not establish legal compliance.

## AccioJob and India AI Open

[AccioJob's Y Combinator profile](https://www.ycombinator.com/companies/acciojob) identifies the founders as Vishu Bansal, Harsh Sharma, Priyanshu Agarwal and Yashwardhan Burad, IIT Delhi alumni who founded the company in 2018. The company joined YC in winter 2019. Its stated business combines training, repeated practice and employer hiring drives, with centres in Noida, Pune, Hyderabad and Chennai. The profile reports more than 2,000 placements, 500 hiring partners and 50 monthly drives. Treat those as company claims. They do not predict selection odds.

The [India AI Open site](https://acciojob.com/aiopen) describes a hiring assessment across five tracks. A proof report is used in subsequent applications. The Forward Deployed Engineer Scale brief tests how a builder works with a changing client requirement, constrained deployment and a slow system of record. The most useful demonstration is an officer making and defending one difficult decision end to end.

[Round 2 rules](https://acciojob.com/aiopen/rules) require a solo build, permit AI tools and require a fresh post-unlock repository. The build window opened 21 December. Submit by **26 December 2026 at 11:59 PM IST**, including the public repository required by this brief, live link and three lines. Keep the deployment available through 31 January. The 15–20 minute walkthrough has one attempt, requires the applicant on camera and covers architecture, failures and AI use. Results are scheduled for 11 January and subsequent interviews from 12 January. No published category weights were assumed.

| Published dimension | Evidence the reviewer can inspect |
|---|---|
| Problem understanding | Visible inconsistent data, withheld decisions and a five-officer pilot |
| Working product | Status URL, live scan, fresh OCR replay, sandbox round trip and independent test suite |
| AI judgment | Two real model failures, plan-specific text, no model authority over payment |
| Explanation | Reconstruct one total and the Jan 1 counterfactual without reading source code first |

## Why this workflow matters

* [Vinod Kumar v. United India Insurance and others](https://www.casemine.com/judgement/in/6879a05558b44928599480ba) records a consumer dispute about the payment after a hospital concession and room-linked reductions. In Casework, gross billed, allowed and paid amounts remain separately inspectable. A future concession parser should record who granted a discount and which services it changes.
* [Naveen Kumar v. Star Health and Allied Insurance](https://www.casemine.com/judgement/in/69ac3cf47c2c5843da867e26) describes disagreement over deluxe versus standard accommodation and related deductions. The real company and fictional Starr are distinct. The desk shows both the limit and the denominator and distinguishes a protected pharmacy line from a linked surgeon fee. Neither dispute determines the fictional rules.
* The [2024 IRDAI health insurance circular, reproduced here](https://taxguru.in/corporate-law/master-circular-irdai-insurance-productsregulations-2024health-insurance.html) illustrates the importance of citing terms for disallowances and routing repudiations through designated review. Cashless authorization and discharge clearance have different clocks from retrospective reimbursement. The brief supplies no event stream for either clock. Do not report the desk timer as a regulatory SLA. Counsel must verify current requirements before live use.
* India's [National Health Claims Exchange overview](https://www.pib.gov.in/Pressreleaseshare.aspx?PRID=2037634&lang=2&reg=48) emphasizes auditable exchange. A [government account of the NHCX hackathon](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2236366&lang=2&reg=48) identifies legacy conversion, clinical structuring and abuse detection as concrete problems. A versioned internal claim representation and isolated SOAP adapter make a future FHIR mapping possible. There is no NHCX integration claim here.

## Pack inventory

Source is the organizer-provided `1797832538736-starr_claims_v1.zip`. SHA-256 `828863ac9857b3411a0ceb7f3cb769472bbd3abd70f75cb47c64dc4b836ac014`. No original page, OCR cache or policy response belongs in Git. Counts were collected by processing the unzipped index.

| Property | Observation | Implication |
|---|---|---|
| Volume | 60 packets, 286 claim files and pages, 144 PDFs plus 142 JPEGs | 4.77 pages on average, substantially smaller than the scenario's 10–40 |
| Distribution | 18 packets with four files, 38 with five, four with six | File sequence provides no reliable document type |
| Classified pages | 72 bills, 60 summaries, 60 IDs, 60 prescriptions, 34 other | Other includes lab pages. Counts alone do not establish classification accuracy |
| Membership | 58 distinct policy numbers. 32 Smart, 16 Senior, 12 Family claim occurrences | A policy number cannot identify a unique episode |
| Repeated pages | 12 extra bill pages in packets | Count once. Repeated pages inside one claim alone should not imply fraud |
| Human labels | First 20 only, with six approvals, 12 partials, two queries and zero rejections | No independent labeled test of rejection accuracy or 2027 rules |
| Full replay | 15 approvals, 29 partials, nine rejections and seven queries | Predictions on the other 40 are unverified |

### Review findings

| Cases | Observed reason |
|---|---|
| CLM008 and CLM041 | Printed totals exceed their item sums by ₹40,000 and ₹22,000 |
| CLM016 | Discharge is two days before admission |
| CLM023 and CLM049 | Identity details disagree across documents |
| CLM032 and CLM056 | Invoice numbers already appeared in earlier claims in index order |

Queries are investigative leads. A provider can reuse a number, a bill can be corrected, and a family policy can cover multiple dependants. The mock supplies one member per lookup. Require a provider identifier, year, cancelled/reissued invoice checks and a dependant roster before drawing adverse conclusions. No precision or recall for fraud is claimed without verified labels.

### What broke

1. On CLM006 one OCR configuration changed ₹12,000 to ₹12,090. Smoothing fixed that digit but sometimes broke a different amount. The reader now tries multiple views on an inconsistent bill and accepts a corroborated total or a per-label majority whose sum agrees. It never inserts the difference as an invented fee. CLM008 remains suspicious because the disagreement is visible on the invoice.
2. A model draft scaled every medical charge under 4.2. Another equated no Family co-pay with zero patient cost. Both overgeneralized. The preparation code explicitly corrects these cases, stores drafts separately and the desk shows the underlying wording. Calculations are independent.
3. The SOAP sandbox acknowledges a submission as RECORDED and later reports DECIDED. Comparing these strings for equality falsely signalled an error. The adapter now checks a valid transition, identical reference and identical amount. A repeated synthetic request retained its reference.
4. A stale private object could present a ready claim just after closure. The deployment supplies the private store ID and bypasses the delivery cache with the private consistent-read option. The demo uses a single officer per record. A transactional version check is still needed for simultaneous reviewers.

## Evidence limits

Synthetic rendered text and recurring templates favour this OCR approach. No accuracy promise transfers to unseen languages, tilted phone photos, multi-invoice hospital packages, policy riders or handwritten clinical content. The two disagreement fields remain visible rather than being silently corrected to gold. Test packs with new hospitals, adverse scans, distinct claimant rosters and independent reviewers are the next validation priority.
