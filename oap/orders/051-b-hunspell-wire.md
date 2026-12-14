# Work order 051-b — Correct the optional Hunspell CLI integration

Status: FINAL

## Identity

051-b AMEND_EXISTING_PR 57, branch oap/051-grammar-repair, current PR head 50929620e67ec8c91f8c8ab09eae326aaadc4177, accepted main 6cc90d5fcc3c6ce986c50cd210e42c5624015408.

## Provenance

H: owner requests tested grammar and foreign route. A: 051-a R2/R3. E: independently reproduced actual Hunspell CLI integration failure.

## Current verified state

PR57 open at 50929620e67ec8c91f8c8ab09eae326aaadc4177. Prior 051-a report independently verified. Real Hunspell check failed at configured selector and known-word parsing. Keep all 051-a artifacts and unrelated/untracked files. Forward commits only.

## Governance

No new governance edits. Carry forward the inherited 051-a authorization pinned at reviewed PR head 50929620e67ec8c91f8c8ab09eae326aaadc4177:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

## Goal and dependencies

Finish objective 051 and preserve the separate Chat Completions order.

## Scope

Correct only the optional real Hunspell selector and analyze-mode response handling, affected focused fixtures and operator docs, plus OAP publication files.

## Non-goals

No other product behavior, CI behavior, full local suite, deployment, or live model requests.

## Files and boundaries

Foreign detection, foreign dictionary validation, focused foreign tests and directly affected install/config references. No edits to prior orders, reports or CI pins.

## Requirements

1. Use the actual Hunspell stem selector derived from the validated operator pair. Reject incompatible pair paths at startup and document the expected colocated common stem if needed. Parse actual single-input analyze-mode acceptance markers and negative verdicts. Treat malformed results and tool failure as existing fail-closed behavior.
2. Keep whole-scan cumulative deadline, exact-span checks and optional default behavior. Update the existing focused fixture to represent actual CLI markers. Verify a known and unknown word through installed Hunspell using approved local or synthetic dictionaries. Retain the exact marker observations in content-free evidence.
3. Primary owns publication. Secondary owns scoped fix/tests and reports evidence to primary. Update only the existing report counter and publish one separate SELF report with literal parent. Keep 051-a bytes and CI pins. Verify remote then signal once.

## Acceptance criteria

Actual Hunspell opens the configured dictionary pair; recognized words and unknown words yield correct verdicts. Failure remains fail-closed. Focused tests pass and required existing CI passes at final head before development merge.

## Verification

Focused foreign tests, installed Hunspell smoke, Ruff on touched Python and existing candidate and report checks. Report Apertium verification scope accurately.

## Local setup and constraints

Use the two existing foreground panes only, OAP_ROLE=coding. No unrelated work, history rewriting, secrets, or customer data.

## Documentation

Update only operator paths or pair requirements directly affected.

## Git and report publication

Same PR57, same branch. Preserve 051-a report and history. No coding merge.

## Decision classification

D0 bounded CLI compatibility bug fix.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "051-b",
  "title": "Correct the optional Hunspell CLI integration",
  "objective": "051",
  "status": "FINAL",
  "phase": "DOMAIN_DETECTION",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
  "branch": "oap/051-grammar-repair",
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 57,
  "dependencies": [
    "050"
  ],
  "local_work": "Keep all 051-a artifacts and unrelated/untracked files. Forward commits only.",
  "prior_review": "PR57 open at 50929620e67ec8c91f8c8ab09eae326aaadc4177. Prior 051-a report independently verified. Real Hunspell check failed at configured selector and known-word parsing.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner requests implementation of the tested grammar and foreign repair pipeline in this PR."
    },
    {
      "kind": "A",
      "reference": "051-a R2/R3 and exact-span safety in architecture 2.12."
    },
    {
      "kind": "E",
      "reference": "Real Hunspell 1.7.2 rejects selector ending .dic; bare selector returns * for valid Slovenian words and & for unknown words at pinned 051-a head."
    }
  ],
  "decision_class": "D0",
  "lr": [
    "LR-001",
    "LR-002",
    "LR-003",
    "LR-004",
    "LR-005",
    "LR-006",
    "LR-007",
    "LR-008",
    "LR-009",
    "LR-010",
    "LR-011",
    "LR-012",
    "LR-013",
    "LR-014"
  ],
  "relevant_gates": [],
  "required_checks": [
    "Application baseline",
    "Research reproducibility",
    "OAP bootstrap acceptance",
    "OAP report history"
  ],
  "governance_ref": "50929620e67ec8c91f8c8ab09eae326aaadc4177",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "36f4d23462c89267bf594a7cf61a593ae53fb69d7fd079de8cd7347ea790a27a",
    "ARCHITECTURE.md": "b318e3f54b66470ba43c13162e1f6fb9b59eb395aed9787b0d7cf9b7d5186122",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "02ce9af4352c9af4637e6ccc5e29fc53f6ff02965b906785bbd95343ad0bf670",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "architecture_revision": {
    "authorized": true,
    "source": "Carry forward the precise independently reviewed 051-a architecture 2.12 on PR57. No additional architecture changes.",
    "accepted_ref": "50929620e67ec8c91f8c8ab09eae326aaadc4177",
    "old_sha256": "b318e3f54b66470ba43c13162e1f6fb9b59eb395aed9787b0d7cf9b7d5186122",
    "scope": "Only inherited 051-a changes. Preserve accepted candidate projections byte-for-byte from pinned PR57 head."
  }
}
```
