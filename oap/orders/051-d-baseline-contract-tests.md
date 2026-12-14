# Work order 051-d — Reconcile three baseline integration tests with the implemented runtime contracts

Status: FINAL

## Identity

051-d AMEND_EXISTING_PR 57, branch oap/051-grammar-repair, current PR head 843992c58d83a061f49b1995a8ec74828144b361, accepted main 6cc90d5fcc3c6ce986c50cd210e42c5624015408.

## Provenance

H: owner requests the tested production pipeline. A: 051-a R2/R3. E: three runtime integration test failures reproduced from existing baseline.

## Current verified state

Open PR57 at 843992c58d83a061f49b1995a8ec74828144b361, prior 051-c verified. Three Application baseline test premises independently reproduced and outstanding. Keep both prior rounds and unrelated work.

## Governance

No new governance edits. Carry forward inherited 051-a authorization pinned at 843992c58d83a061f49b1995a8ec74828144b361:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

## Goal and dependencies

Finish the existing PR57 baseline after 051-c with three scoped test corrections.

## Scope

Test-only reconciliation plus OAP publication. Preserve all runtime code and test behavior checks.

## Non-goals

No other product behavior, CI changes, full local suite, deployment, or live model requests.

## Files and boundaries

Only test_repair_details_integration.py, test_scaled_review_integration.py, test_review_transport.py and ordered OAP publication paths.

## Requirements

1. In the two failing composed rollback tests, accept the real domain_recheck keyword and forward it unchanged to the real composed validator. Retain all exact request, record, rollback and wire assertions.
2. In ConstructorWiringTests.test_main_wires_validated_real_constructor verify the actual SlotLimitedReviewer, the actual Recorder inside it, and the configured slot limit. Keep all existing constructor and lifecycle assertions.
3. Run the exact three failed tests with CONCEPT_PANDOC set to the qualified 3.7.0.2 executable. No full local suite. Primary owns publication, secondary scoped test edits and focused evidence. Preserve prior reports and CI pins. Publish one SELF report with literal parent and verify remote before response.

## Acceptance criteria

All three formerly failing methods pass with their original behavioral assertions. Require final existing CI before development merge.

## Verification

Run DetailsComposedRollbackTests.test_conflicting_group_rollback_delivers_empty_edits, CrossBatchInteractionTests.test_conflicting_edits_in_separate_batches_rejected_as_group, and ConstructorWiringTests.test_main_wires_validated_real_constructor. Existing candidate and report checks.

## Local setup and constraints

Existing foreground panes only, OAP_ROLE=coding. No customer data, secrets, or live models.

## Documentation

No operator documentation change.

## Git and report publication

Same PR57 and branch. Preserve issued records. No coding merge.

## Decision classification

D0 bounded test compatibility fix.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "051-d",
  "title": "Reconcile three baseline integration tests with the implemented runtime contracts",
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
  "prior_review": "Open PR57 at 843992c58d83a061f49b1995a8ec74828144b361, prior 051-c verified. Three Application baseline test premises independently reproduced and outstanding.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner requests the tested grammar and foreign repair pipeline."
    },
    {
      "kind": "A",
      "reference": "051-a R2/R3 bounded optional tool path and exact-span safety."
    },
    {
      "kind": "E",
      "reference": "Application baseline run 49208674609 and three independently reproduced focused failures on 051-c."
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
  "governance_ref": "843992c58d83a061f49b1995a8ec74828144b361",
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
    "source": "Carry forward the precisely reviewed 051 architecture on PR57. No architecture edits.",
    "accepted_ref": "843992c58d83a061f49b1995a8ec74828144b361",
    "old_sha256": "b318e3f54b66470ba43c13162e1f6fb9b59eb395aed9787b0d7cf9b7d5186122",
    "scope": "Only inherited 051-a changes, preserved byte-for-byte from 843992c58d83a061f49b1995a8ec74828144b361."
  }
}
```
