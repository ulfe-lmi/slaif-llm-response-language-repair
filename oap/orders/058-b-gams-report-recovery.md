# 058-b — Quarantine the immutable 058-a report and restore exact report history

Status: FINAL

## Identity

Amend open PR #65 on branch `oap/058-gams-retry-provenance`, whose verified
remote head is `4bbdfc192740bcccd3ac2e30e84aa46f34930e1a`. The PR is based on
`main` at `0c14088b48f8d49243ef013aaba076ff47d0c46d`. Preserve every 058-a
commit and report byte. No new PR.

## Provenance

- H: The owner authorized this GaMS objective and up to ten needed publication
  recoveries; this is one bounded recovery within that allowance.
- A: The OAP report contract binds a report-only commit to its exact implementation
  parent and classifies forward recovery as `INVALID_QUARANTINED`, never accepted.
- E: Report 058-a at `4bbdfc1` declares implementation `34c8112`, but its actual
  first parent is `4d6e1ef`; `verify_report` and CI reproduce `REPORT_PARENT`.
  The parent is the one-path research counter commit 136→137.
- I: Strategic inspection independently confirmed the exact commit, report/order
  byte identities, one-path intermediate commit, strict checker error and failed
  report-history check.
- C: This is a D1 trust-boundary judgment recorded as CRIT-0001 below; it does not
  grant merge or deployment authority.

## Current verified state

PR #65 remains open at `4bbdfc192740bcccd3ac2e30e84aa46f34930e1a`. The immutable
058-a report and all earlier order/implementation/counter commits remain on the
branch. Research reproducibility passed at this head; OAP report history failed
with `REPORT_PARENT`; Application baseline and OAP bootstrap acceptance were
pending at the last observation. Do not treat any of those statuses as final-head
results. The Qwen collection controller remains active. Mistral staged plans and
archives remain preserved; its supervisor is stopped because the saved plans pin
the pre-edit teacher hash. This order does not restart or re-pin that work.

## Publication recovery context

The existing publisher recovery verifier does not represent a commit-parent mismatch: its allowed report-body validation errors are `REPORT_CHECK` and `REPORT_FIELD`, while the exact immutable 058-a body validates and the failure is at the report commit parent. Strategy independently verified the exact report/order bytes, the single intervening counter commit and changed path, the open same-repository PR and branch head, and the complete receipt. Use one of the owner-authorized publication recoveries to activate this exact same-PR successor. The report remains `INVALID_QUARANTINED`; this is not acceptance, merge or deployment.

## Governance

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Preserve these accepted governance sources and all protected scientific sources.
The existing forward-recovery policy is extended only as scoped below. The exact
D1 entry is an open merge gate until the owner appends ACCEPTED.

## Goal and dependencies

Preserve report 058-a as immutable and explicitly invalid, prove its exact
parent-mismatch history, allow the next same-PR order to proceed, and make the
final report-history checks pass without changing strict report validation or
claiming the 058-a report was valid. Update the report counter for the 058-b
report. This depends on the already-published 058-a report and its exact bytes.

## Scope

- `oap/bin/oap_core.py`: recognize only a receipt-proven parent-mismatch report
  as quarantined; preserve all strict validation for other reports and errors.
- `oap/tests/test_forward_recovery.py` and
  `oap/tests/test_report_history_cache.py`: focused positive and negative proofs
  for the exact report-parent recovery and immutable-history behavior.
- `oap/GENERATED-FILES.json`: refresh the existing `oap/bin/oap_core.py` entry
  only, without changing inventory membership or classes.
- `research/RESEARCH-STATE.md`: change only
  `identities.oap_reports_reviewed` from 137 to 138 for the 058-b report.
- Publish this order and set `oap/active` to `058-b`; append the exact CRIT-0001
  payload below; publish `oap/reports/058-b-gams-report-recovery.md` as the sole
  path in the final report commit.

## Non-goals

No product proxy, teacher, training data, labels, archived exchanges, collection
controller/supervisor, deployment, full local suite, workflow behavior, CI gate,
research result, report-history incident-manifest rewrite, or rewrite/amendment of
058-a. The 058-a report remains `INVALID_QUARANTINED`; it is never accepted.

## Files and boundaries

Inspect only the current forward-recovery implementation, exact report-history
checks/tests, generated-file fingerprint entry, report-count field, immutable
058-a order/report/commit chain, and the same PR. Do not read or publish private
model text or responses. Preserve all untracked files and private collection data.

## Requirements

1. Keep ordinary report validation strict. `REPORT_PARENT` may enter forward
   recovery only when an exact successor-order receipt proves the immutable
   report bytes, order bytes, publication commit, PR/branch, claimed implementation
   head, actual first parent, and every intervening commit and changed path.
2. For this recovery, require the exact 058-a report/order identities named in
   metadata. The only intervening commit is `4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a`,
   whose only path is `research/RESEARCH-STATE.md`; the receipt names claimed
   head `34c8112b7114a45362c8f71d7f416f38351f19c6` and actual report parent
   `4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a`.
3. Report history and transcript checks must prove this exact prior report is
   `INVALID_QUARANTINED` under 058-b, never include it among accepted reports,
   and reject missing, duplicate, mismatched, disconnected or broadened recovery
   receipts. Every other report-parent mismatch remains a hard failure.
4. Keep report 058-a, its order, and all prior commits byte-for-byte unchanged.
   Add only 058-b’s own report and counter entry. All final checks must run on
   the final 058-b report head.
5. The D1 entry remains open until the owner’s latest attributable disposition
   is `ACCEPTED`; do not merge PR #65 while CRIT-0001 is unresolved.

## Acceptance criteria

The exact 058-a report remains byte-identical and is reported only as quarantined.
The exact recovery receipt passes; its negative mutations fail closed. Report
history and transcript checks pass at the final 058-b report head. The existing
report-count assertion sees 138 counted reports and counter 138. All four existing
required CI checks pass at that final head. No other history, data, product or
CI behavior changes.

## Verification

Run focused existing tests only:

- `.venv/bin/python -B -m pytest oap/tests/test_forward_recovery.py -q`
- `.venv/bin/python -B -m pytest oap/tests/test_report_history_cache.py -q`
- `.venv/bin/python -B -m pytest research/tests/test_research_state_consistency.py -q -k registry_and_report_counts`
- `OAP_ROLE=coding python3 -B oap/bin/check_transcript.py --repo-root . --revision HEAD --expected-id 058-b`
- `OAP_ROLE=coding python3 oap/bin/verify_report.py --repo-root . --id 058-b --repository ulfe-lmi/slaif-llm-response-language-repair`

Run the existing Application baseline, Research reproducibility, OAP bootstrap
acceptance and OAP report history checks on the final report head. Do not run a
full local suite or claim pending checks passed.

## Local setup and constraints

Use the existing branch and PR only. No model calls, data generation, installation,
network/service changes or deployment. Preserve exact raw data and staged plans.

## Documentation

No product documentation change. The final OAP report states that 058-a remains
quarantined and records this exact recovery boundary and its outstanding human gate.

## Git and report publication

Update PR #65 only. Publish the scoped implementation commit, then publish the
058-b report as the final report-only commit with the implementation commit as its
first parent. Verify exact remote report bytes, parent, changed path, PR head and
final checks. Strategy reviews. Do not merge while CRIT-0001 is open; no deployment.

## Decision classification

D1 — a contained provisional extension to an OAP trust-recovery boundary.

## Deferred human adjudication

- Decision: APPEND CRIT-0001

```critical-entry
## CRIT-0001 — Exact quarantine for one immutable report-parent mismatch

- **Status:** OPEN — HUMAN ADJUDICATION REQUIRED
- **Introduced by:** PR #65 / OAP objective 058-b
- **Category:** data integrity
- **Severity:** high
- **Decision confidence:** medium
- **Required human gate:** Before development merge of PR #65
- **Affected components:** OAP report validation, forward recovery, report history, transcript checking

### Dilemma
The immutable 058-a report has a valid body but names implementation head 34c8112 while its report-only commit's actual first parent is 4d6e1ef. The 4d6e1ef commit is a single-path report-counter update. The existing recovery contract excludes REPORT_PARENT and cannot transition to a corrective same-PR order.

### Decision taken
Provisionally allow an exact, receipt-bound REPORT_PARENT recovery only for the 058-a report described in order 058-b. The original report remains INVALID_QUARANTINED and is never accepted.

### Reasoning
A strict, immutable quarantine preserves the report-history invariant and permits a later order to correct the counter and finish the same PR. The implementation will pin the prior report/order bytes, publication commit, claimed implementation head, actual parent and the one intervening counter commit. It will not relax ordinary report validation or accept the invalid report.

### Alternatives considered
Block PR #65 permanently; rewrite or amend the immutable report; bypass the report-history check; or add a narrowly receipt-proven quarantine path. Rewriting and bypassing violate the OAP integrity contract. Permanent blocking leaves no safe route for the already-published error. The constrained quarantine is reversible before merge and preserves the invalid classification.

### Strongest argument that this decision is wrong
Even a narrow parent-mismatch recovery may normalize a broken publication chain or provide a pattern that future authors use to launder invalid report ancestry. The safer policy may be to reject all parent mismatches and close the PR without merge.

### Assumptions
The receipt can prove exact original bytes and the complete first-parent chain; the only intervening commit is the counter-only commit named by 058-b; the strict validator remains unchanged; quarantine never counts as acceptance. Any unlisted commit, path, byte or report validation error falsifies these assumptions.

### Failure mode and blast radius
If the receipt or matching is weak, report history could accept a false or disconnected report. Impact is to OAP audit trust and PR #65's record; no proxy behavior, model data or deployment changes.

### Mitigations and evidence
Use immutable Git object identities, exact byte hashes, same-repository PR and branch checks, exact single-commit/path proof, successor suffix binding, unique recovery linkage, and negative tests for every mismatch. Keep the report explicitly INVALID_QUARANTINED and block PR #65 merge until human ACCEPTED.

### Reversibility and rollback
Before merge, reject the order or change the code/order under a later same-PR correction while preserving all historical bytes. If rejected, do not merge PR #65; no production state changes.

### Safe autonomous continuation
Implement and test the isolated recovery and counter correction, publish an accurate 058-b report, and complete final-head CI. Do not merge PR #65, deploy, alter private teacher plans or classify the 058-a report as valid.

### Exact human gate
Development merge of PR #65 after final review and required CI; no deployment authority is implied.

### Exact question for the human adjudicator
Do you accept the narrowly bounded REPORT_PARENT recovery for the exact immutable 058-a report, with the receipt proof and merge restriction stated above?

### Strategic attestation
ALL FIVE CRITICAL-ENTRY CONDITIONS SATISFIED

### Human disposition
PENDING — append separately; do not edit this entry.

### Resolution
PENDING — cleared only by the latest appended human ACCEPTED disposition.
```

```oap-metadata
{
  "id": "058-b",
  "title": "Quarantine the immutable 058-a report and restore exact report history",
  "objective": "058",
  "status": "FINAL",
  "phase": "GAMS_DATASET_PROVENANCE",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "branch": "oap/058-gams-retry-provenance",
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 65,
  "dependencies": ["057"],
  "local_work": "Preserve all 058-a commits and report bytes, private data and unrelated untracked work; update PR #65 only.",
  "prior_review": "Exact 058-a report head 4bbdfc192740bcccd3ac2e30e84aa46f34930e1a is remotely observed. OAP report history failed REPORT_PARENT; Research reproducibility passed; OAP report history and OAP bootstrap acceptance failed; Application baseline remained in progress at the recorded observation.",
  "provenance": [
    {"kind": "H", "reference": "Owner-authorized ten needed publication recoveries; use one exact recovery on PR #65."},
    {"kind": "A", "reference": "OAP strict report parent, immutable report history and forward-recovery contracts."},
    {"kind": "E", "reference": "Immutable 058-a report claims 34c8112; actual report commit parent is 4d6e1ef, and report history fails REPORT_PARENT."},
    {"kind": "I", "reference": "Strategic exact-byte and commit-chain review confirmed the report/order identities and sole counter-only intervening commit."},
    {"kind": "C", "reference": "This order appends CRIT-0001; the merge gate remains human-controlled."}
  ],
  "decision_class": "D1",
  "safe_preparation": true,
  "real_boundary_blocked": true,
  "lr": ["LR-003", "LR-004", "LR-006", "LR-008", "LR-009"],
  "relevant_gates": ["CRIT-0001"],
  "required_checks": ["Application baseline", "Research reproducibility", "OAP bootstrap acceptance", "OAP report history"],
  "governance_ref": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "19841e478c5ea6a9fd711add8a88eacffa5fadb9e21e37a07f21a92df69bfdf4",
    "ARCHITECTURE.md": "503f417d7d54279ce2112927aa65b278cb155794491b1b05c0fee3f4467df124",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "2af82b31613d6e321da0d08e01c4a76e129f4df987dc977fa4787be7e785dc06",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "prior_report_recovery": {
    "schema_version": 1,
    "prior_id": "058-a",
    "classification": "INVALID_QUARANTINED",
    "corrective_id": "058-b",
    "reason": "Immutable 058-a report declares implementation_head 34c8112, but the report-only commit 4bbdfc1 has actual first parent 4d6e1ef; a single counter-only commit lies between the declared code head and report parent. Preserve the bytes and quarantine, never accept.",
    "repository": "ulfe-lmi/slaif-llm-response-language-repair",
    "branch": "oap/058-gams-retry-provenance",
    "pr": 65,
    "report_path": "oap/reports/058-a-gams-retry-provenance.md",
    "order_path": "oap/orders/058-a-gams-retry-provenance.md",
    "publication_commit": "4bbdfc192740bcccd3ac2e30e84aa46f34930e1a",
    "implementation_parent": "4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a",
    "reported_implementation_head": "34c8112b7114a45362c8f71d7f416f38351f19c6",
    "parent_delta_commits": ["4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a"],
    "parent_delta_paths": ["research/RESEARCH-STATE.md"],
    "validation_error": "REPORT_PARENT",
    "authority": "Owner authorized ten needed publication recoveries; this is one, with exact prior-report bytes and quarantine only.",
    "evidence_scope": "Exact report-parent mismatch quarantine for 058-a only; no scientific, product, merge or deployment acceptance.",
    "report_sha256": "80674ce65a850c345ae3f9957c256207d5a419fe36f00d15055b365de77574cb",
    "order_sha256": "a4c93c4b2c5c3bad9d52a6fda9d68315e2364039c8c6db40a20303e340357e64",
    "report_blob": "b380f8eb4445cfe9169eca5b340a3f15bacef986"
  },
  "critical_payload_bytes": 4016,
  "critical_payload_sha256": "24dc33c9291d78e1fe86e917769f17b09089f4874b9e01bfc5ca651446303975",
  "critical_prior_bytes": 10684,
  "critical_prior_sha256": "a9ea5fa5db2affabf0f85710f41e37e73b108c0236a58b7efb9c17cb36a07e9e"
}
```
