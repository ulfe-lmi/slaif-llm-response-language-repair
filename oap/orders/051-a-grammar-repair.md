# Work order 051-a — Integrate COLESLAW grammar repair and bound concurrent external reviews

Status: FINAL

## Identity

051-a CREATE_NEW_PR on main 6cc90d5fcc3c6ce986c50cd210e42c5624015408, branch oap/051-grammar-repair. PR56 merged. Preserve all existing work and immutable records. H/A/E sources below.

## Provenance

Owner request and private prototype measurements are recorded in metadata.

## Current verified state

PR56 merged on accepted main. No open PR. Tracked tree clean before activation.

## Governance

Authorize these paths only against accepted N=6cc90d5fcc3c6ce986c50cd210e42c5624015408:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Architecture 2.10 to 2.11 only current detector, GaMS suggestions and config/index limits plus appended 18.13, affected compact clauses, map and manifest hashes/measurements. Preserve historical sections and other contracts. Compact <=20000 bytes, coding <=50000. Keep inventory stable. Preserve PLAN, CRITICAL, protocol, helpers and issued records.

## Goal and dependencies

Integrate the tested repair routes after 050 and bound concurrent model calls.

## Scope

Optional COLESLAW grammar, spelling and foreign-form repair and global reviewer concurrency.

## Non-goals

No deployment or unrelated research and CI changes.

## Files and boundaries

Private prototype is reference material. Implement production changes in concept-verification and affected contracts.

## Requirements

1. Secondary pane23 owns offline COLESLAW index builder, reader and their focused tests. Extend optional index with the lemma/POS/form/feature distributions and bounded lookup of alternative inflections plus pattern frequencies. Only the existing deduplicated court allowlist without drafts. Preserve supported legacy index/config behavior and explicit validation. Coordinate exact interface with primary immediately.
2. Primary pane83 owns proxy, policy, reviewer concurrency, focused integration tests, docs and publication. Port the demonstrated grammar route using private workorders/coleslaw-050/agreement/detect.py and recheck.py as reference for six constructions (numeral, adjective, determiner, preposition, participle, coordinated participle), same-lemma ranked options without requiring attestation of the whole new phrase, comma ambiguity veto and rechecking after interacting edits. Port the demonstrated spelling gate and Hunspell plus Apertium foreign-word route using triage/run.py and lemma.py as references. Use explicit validated optional tools/data for opt-in profile, preserve existing defaults and legacy behavior. No experimental texts/logs, raw corpus, model credentials or machine paths in PR. No CLASSLA runtime or universal missing-bigram alarms.
3. Keep GaMS wire, exact source spans, Pandoc, lexical/Unicode/protection checks and combined integrity. Domain routes require their own positive linguistic validation before applying optional edits. Respect explicit existing post_llm_verification behavior. Bound CPU work, proposals, review budgets and auxiliaries. Missing configuration fails clearly at startup when enabled, operational failure preserves original. Avoid shell execution of text; use bounded local subprocess interfaces where needed.
4. Add positive integer TOML max concurrency for external reviewer requests, default 1, applied process-wide across simultaneous client requests and to both review routes if supported. Permit independent GaMS targets to use configured slots within existing review budgets; preserve deterministic application order. Release slots on error and cancellation and preserve streaming semantics. Demonstrate two in flight and never a third using focused transport tests. Document configuring 2 for Titan pool.
5. Focused tests for six rules, foreign/lexical acceptance, comma and composition veto, startup compatibility, protected exact spans and reviewer limit. Preserve required existing CI, no new gates, no full local suite, no deployment. Accurate operator config and offline setup instructions. Update only affected architecture and compact projections per metadata.

## Acceptance criteria

All numbered requirements and existing protected response contracts pass focused verification.

## Verification

Focused builder, detector, reviewer and integration checks in Python 3.12 with pinned Pandoc.

## Local setup and constraints

Use existing foreground agents and preserve local work.

## Documentation

Update TOML examples and installation/runtime instructions for new optional resources.

## Decision classification

D0 reversible opt-in behavior and bounded concurrency.

## Git and report publication

Primary owns one PR and valid literal-parent SELF report with exact evidence. Preserve prior reports and reconcile existing required checks only. Strategy verifies and conditionally merges. OAP_ROLE=coding. Only existing foreground panes. No background coding agents. Signal one exact OK after remote valid report. Preserve dirty and untracked work. No secrets or private fixtures in publication.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "051-a",
  "title": "Integrate COLESLAW grammar repair and bound concurrent external reviews",
  "objective": "051",
  "status": "FINAL",
  "phase": "DOMAIN_DETECTION",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
  "branch": "oap/051-grammar-repair",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "050"
  ],
  "local_work": "Preserve all untracked files, keys, research, worktrees, existing branches and immutable records. Tracked clean on main.",
  "prior_review": "PR56 merged on accepted main. No open PR.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner requests implementing the tested grammar pipeline and configurable external model concurrency."
    },
    {
      "kind": "A",
      "reference": "Architecture 2.11 exact spans, GaMS protocol and opt-in COLESLAW."
    },
    {
      "kind": "E",
      "reference": "Private agreement/rezultati.md records six-rule prototype, 10/51 grammar corrections and composition regression."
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
  "governance_ref": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "5a0aea2ddd52e723c6d02ca1b49c002fb62e696ba54bbbd1337faa2feb2ed62a",
    "ARCHITECTURE.md": "9dc12a97a6ea30b976f7400c8fba0f99eeb98b8a5324fd1533a6a82d5fc0a31b",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "30ab4fd9ff40009be0efe0fe842a84979380abae1c5c53ca3c306735d3ef223e",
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
    "source": "Owner requests implementing the tested grammar pipeline and configurable external model concurrency.",
    "accepted_ref": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
    "old_sha256": "9dc12a97a6ea30b976f7400c8fba0f99eeb98b8a5324fd1533a6a82d5fc0a31b",
    "scope": "Current detector, optional repair evidence and global reviewer concurrency contracts only, with compact projections and manifest."
  }
}
```
