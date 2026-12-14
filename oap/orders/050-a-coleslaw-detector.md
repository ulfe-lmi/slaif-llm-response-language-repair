# Work order 050-a — Detect legal agreement spans and offer attested GaMS alternatives from optional COLESLAW statistics

Status: FINAL

## Identity

050-a CREATE_NEW_PR ulfe-lmi/slaif-llm-response-language-repair main 22f84ec01b6939c3af280c8d1f9860e55a405f8a, branch oap/050-coleslaw-detector. Primary pane83 owns commits, PR, report and response. Secondary pane23 edits disjoint index and tests. No other agents.

## Provenance

H: Owner requests urgent detector fix with local lemmatized COLESLAW excluding drafts, optional runtime profile and both existing foreground coding agents.
A: Architecture 2.10 exact detection, protected boundaries, bounded review, optional GaMS, two acceptance stages and LR-001 through LR-014.
E: Known inflected words escape word alarms. Empty suggestions missed seven isolated errors corrected with supplied options. Multiword targets can succeed. Local CLASSLA Parquet sentence schema verified.

## Current verified state

PR55 merged on accepted main after 049-a. Remote main and private references aligned. No open PR. Preserve all untracked files, keys, research, worktrees, existing branches and immutable records. Tracked clean on main. Both verified codex --yolo --profile early-beta foreground.

## Governance

Authorize these paths only against accepted N=22f84ec01b6939c3af280c8d1f9860e55a405f8a:

- ARCHITECTURE.md
- ARCHITECTURE-for-agents.md
- oap/governance/DISTILLATION-MAP.md
- oap/governance/MANIFEST.json

Architecture 2.10 to 2.11 only current detector, GaMS suggestions and config/index limits plus appended 18.13, affected compact clauses, map and manifest hashes/measurements. Preserve historical sections and other contracts. Compact <=20000 bytes, coding <=50000. Keep inventory stable. Preserve PLAN, CRITICAL, protocol, helpers and issued records.

## Goal and dependencies

Enable opt-in legal detection on accepted 049. No draft material. Keep normal Gigafida route.

## Scope

Pane23 exclusively concept-verification/coleslaw_index.py, build_coleslaw.py, tests/test_coleslaw_index.py and a short operator build guide there. Pane83 owns other necessary concept-verification detector, config, policy, proxy, batch, GaMS wiring, integration tests, INSTALL.md, governance and publication. Only normal registration if needed. No CI behavior changes. Standard workflow candidate-review pins to exact 050-a order/path/hash/N only. research/RESEARCH-STATE.md oap_reports_reviewed 123->124 with report. No other scope.

## Non-goals

No deployment, model calls by coding, training, corpus distribution, general parser, new gates, full local suite, changing post-verification or review budgets. Preserve all safeguards.

## Files and boundaries

Read compact router and mandatory sources and scoped files. Concurrent disjoint work. Secondary no git writes or FIFO. Primary checks combined diff, owns selective integration and publication. Use private notes for coordination.

## Requirements

1. Secondary build offline versioned aggregate SQLite index from CLASSLA output/shards under explicit corpus root. ONLY sp_courts and usrs decisions via positive allowlist, validate document membership and exclude draft categories, unknown members and duplicates by body hash. No proposal collections. Optional explicit bounded sample for qualification. Read batches with offline-only pyarrow via standalone documented pinned command (no proxy dependency), atomic output, record scope/counts. Never cross sentence/field, punctuation, ambiguous/markup or missing token boundaries. Use attested lowercase forms, lemmas, UPOS and Case/Number/Gender for agreeing adjacent ADJ NOUN pairs with distinct document support. No raw texts in output.
2. Secondary provides from coleslaw_index import ColeslawIndex, constructor ColeslawIndex(path: Path) validates schema before bind. Thread safe read-only bounded indexed methods .phrase(left: str, right: str) -> tuple[str,...] returning whole alternative pairs changing adjective form of same lemma with identical noun when positive morphology supports disagreement and repeated attested agreement, abstain on valid/ambiguous evidence. .word(form: str) -> tuple[str,...] returning only attested close spelling alternatives (one insertion/deletion/substitution or adjacent transposition for rare/unknown target). Deterministic 0-4 distinct bounded options, never original. No scans per token. Synthetic fixtures, positive/negative, draft exclusion and index failure checks. Share build invocation promptly.
3. Primary adds strict optional [coleslaw] enabled=false, index_path="" in TOML snapshot; disabled and older configs unchanged. Enabled requires GaMS and explicit validated index, start fails clearly on incompatible or missing. Inject optional index into existing detector. For eligible adjacent lowercase lexical words with single space and no protection or segmentation gaps use .phrase before ranking and cap even for common words. Prefer strongly supported phrase over overlapping singles. For eligible existing suspicious singles use .word. Keep exact source offsets, protection, deterministic nonoverlap and existing budgets. Bound work; operational lookup failure preserves original. No automatic changes from statistics.
4. Primary carry suggestions through selection into existing build_gams_content moznosti, no wire change outside opt-in. Test real path with synthetic index or controlled index interface and HTTP stub: common agreement error becomes exact two-word target with alternatives, correct control unchanged, rare typo offered, protected/Unicode/gap safety, JSON/SSE delivery, unchanged acceptance gates. Verify actual combined index integration before PR. No hardcoded example rules.
5. Primary document startup, build link, limitations, disabled rollback. Focused checks, one PR, truthful SELF report after implementation parent. No merge by coding.

## Acceptance criteria

A1 isolated optional offline index excludes drafts. A2 common agreement alarms and bounded suggestions through GaMS. A3 protected original-span invariants and focused positive/negative tests. A4 accurate docs and governance. A5 all four required checks green before strategic development merge.

## Verification

Python 3.12 and pinned Pandoc. Focused index, affected detector, GaMS integration and policy cases. Existing Ruff/mypy, lock, candidate-review, both whitespace bases as applicable. Existing CI handles full suite.

## Local setup and constraints

OAP_ROLE=coding. Primary only control already consumed externally. No other agents, background agents, resets, stash, clean, amend or force. Preserve private 0700/0600. No user text or credentials in reports. Coordinate via private strategic workorders/coleslaw-050 notes only. Report concrete blockers immediately.

## Documentation

INSTALL/config examples, active contract and architecture updates per scope.

## Git and report publication

One PR. Primary owns implementation parent, push, real PR evidence, sole-path SELF report, remote verification and one response OK. Strategy owns review and conditional development merge.

## Decision classification

D0 reversible owner-directed optional aggregate evidence and detection. No deployment.

## Deferred human adjudication

- Decision: NONE

## Metadata

```oap-metadata
{
  "id": "050-a",
  "title": "Detect legal agreement spans and offer attested GaMS alternatives from optional COLESLAW statistics",
  "objective": "050",
  "status": "FINAL",
  "phase": "DOMAIN_DETECTION",
  "repository": "ulfe-lmi/slaif-llm-response-language-repair",
  "default_branch": "main",
  "base_sha": "22f84ec01b6939c3af280c8d1f9860e55a405f8a",
  "branch": "oap/050-coleslaw-detector",
  "pr_mode": "CREATE_NEW_PR",
  "pr": null,
  "dependencies": [
    "049"
  ],
  "local_work": "Preserve all untracked files, keys, research, worktrees, existing branches and immutable records. Tracked clean on main.",
  "prior_review": "PR55 merged on accepted main after 049-a. Remote main and private references aligned. No open PR.",
  "provenance": [
    {
      "kind": "H",
      "reference": "Owner requests urgent detector fix with local lemmatized COLESLAW excluding drafts, optional runtime profile and both existing foreground coding agents."
    },
    {
      "kind": "A",
      "reference": "Architecture 2.10 exact detection, protected boundaries, bounded review, optional GaMS, two acceptance stages and LR-001 through LR-014."
    },
    {
      "kind": "E",
      "reference": "Known inflected words escape word alarms. Empty suggestions missed seven isolated errors corrected with supplied options. Multiword targets can succeed. Local CLASSLA Parquet sentence schema verified."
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
  "governance_ref": "22f84ec01b6939c3af280c8d1f9860e55a405f8a",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "f0437aadd50cd055fa8b73a1350546c4b92ec79b2932be269cafc04fa56c4cde",
    "ARCHITECTURE.md": "f22b46277a9117c19ea3358c947436966035003c17a2ef52c7a63df7757a530c",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "a16c989827856040129a393634d494aeacf1f61589f5e197cb65120a91e3a76c",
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
    "source": "Owner requests urgent detector fix with local lemmatized COLESLAW excluding drafts, optional runtime profile and both existing foreground coding agents.",
    "accepted_ref": "22f84ec01b6939c3af280c8d1f9860e55a405f8a",
    "old_sha256": "f22b46277a9117c19ea3358c947436966035003c17a2ef52c7a63df7757a530c",
    "scope": "Architecture 2.10 to 2.11 only current detector, GaMS suggestions and config/index limits plus appended 18.13, affected compact clauses, map and manifest hashes/measurements. Preserve historical sections and other contracts."
  }
}
```
