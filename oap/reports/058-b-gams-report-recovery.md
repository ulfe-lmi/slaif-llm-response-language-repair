# FINAL REPORT 058-b - Receipt-bound quarantine for the immutable 058-a report-parent defect

```oap-report
{
  "base_sha": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "boundary_fidelity": "All 16 governance files pinned in the order metadata re-verified byte-identical at the counter head (check 5); the 058-a order and report bytes equal the receipt pins (check 5); check_transcript at the counter head returns valid with active=058-b=latest and 058-a quarantined (check 3); check_report_history --require-manifest at the counter head is valid with exactly one quarantined entry (check 4). Branch delta versus base 0c14088... is the preserved five 058-a commits plus exactly four 058-b commits (activation 72ddd39, implementation 3cf302c, scope binding 4cea47a, counter 68da60b), and this SELF commit changes only the report path (verify_report enforces sole-path and byte identity). No check claims the publication head; every result is labeled with its exact tested SHA.",
  "branch": "oap/058-gams-retry-provenance",
  "checks": [
    {
      "command": "OAP_ROLE=coding .venv/bin/python -B -m pytest oap/tests/test_forward_recovery.py oap/tests/test_report_history_cache.py -q",
      "note": "49 passed, 27 subtests passed in 196.59s: all 40 pre-existing tests (plus 14 pre-existing subtests) unchanged, 7 new ReportParentQuarantineTests (hard-failure-without-receipt, exact-receipt quarantine through proof/history/transcript, 13 receipt mutations with exact codes, duplicate receipt, body-invalid 059 pair, valid-body wrong-scope 060 pair) and 2 new history-guard tests (synthetic no-receipt REPORT_PARENT, real-history quarantined-report mutation). Run at the counter-head worktree whose only uncommitted file was research/RESEARCH-STATE.md (committed immediately after; not read by these tests).",
      "publication_head_claim": false,
      "result": "PASSED",
      "sha": "4cea47a2eb58b432ee20bbc994b486fea1c2c394"
    },
    {
      "command": "OAP_ROLE=coding .venv/bin/python -B -m pytest oap/tests/test_transcript_guard.py::TranscriptGuard::test_wrong_parent_report_is_rejected -q",
      "note": "1 passed in 9.72s: an ordinary report-parent mismatch with no successor receipt re-raises REPORT_PARENT from check_transcript instead of RECOVERY_LINKAGE_MISSING (the reviewer compatibility fix).",
      "publication_head_claim": false,
      "result": "PASSED",
      "sha": "3cf302c7ce72cc06fb43ad4df14691810d697211"
    },
    {
      "command": "OAP_ROLE=coding python3 -B oap/bin/check_transcript.py --repo-root . --revision HEAD --expected-id 058-b",
      "note": "exit 0 at the counter head: result valid, active=058-b=latest, 058-a excluded from the accepted reports list and present in quarantined_reports under corrective 058-b.",
      "publication_head_claim": false,
      "result": "PASSED",
      "sha": "68da60bfa5142d250e9af4645ea995d8b5bb44c5"
    },
    {
      "command": "OAP_ROLE=coding python3 -B oap/bin/check_report_history.py --repo-root . --revision HEAD --require-manifest",
      "note": "exit 0 at the counter head: report_count 138, the two frozen 006 incidents byte-frozen, exactly one quarantined_reports entry (prior 058-a, validation_error REPORT_PARENT, corrective 058-b, publication 4bbdfc192740bcccd3ac2e30e84aa46f34930e1a).",
      "publication_head_claim": false,
      "result": "PASSED",
      "sha": "68da60bfa5142d250e9af4645ea995d8b5bb44c5"
    },
    {
      "command": "sha256 re-verification of the 16 governance files pinned in the order metadata, compared file by file, plus 058-a order/report byte pins and CRITICAL.md state",
      "note": "All 16 pinned governance hashes match the worktree files at the counter head; the 058-a order (a4c93c4b...) and 058-a report (80674ce6...) bytes equal the receipt pins; the 058-b order file hashes e248dd06...; CRITICAL.md is 14700 bytes = 10684-byte accepted base (a9ea5fa5...) + the 4016-byte CRIT-0001 payload (24dc33c9...).",
      "publication_head_claim": false,
      "result": "PASSED",
      "sha": "68da60bfa5142d250e9af4645ea995d8b5bb44c5"
    }
  ],
  "criteria": "R1 PASSED (ordinary validation stays strict; REPORT_PARENT enters forward recovery only under a complete receipt proof): the 13 receipt-mutation negatives fail closed with exact codes (RECOVERY_REPORTED_HEAD, RECOVERY_PARENT_DELTA, RECOVERY_PARENT_DELTA_PATH, RECOVERY_REPORT_PARENT, RECOVERY_VALIDATION_ERROR, RECOVERY_IMPLEMENTATION_PARENT, RECOVERY_REPORT_PATH, RECOVERY_REPORT_BYTES), the duplicate successor receipt fails REPORT_PARENT, the synthetic wrong-scope pair fails RECOVERY_SCOPE, the body-invalid pair fails RECOVERY_VALIDATION_ERROR, and a synthetic-repo mismatch with no receipt stays a hard REPORT_PARENT in both check_report_history and check_transcript (checks 1-2). R2 PASSED (exact 058-a identities): the receipt pins report bytes 80674ce6..., order bytes a4c93c4b..., publication 4bbdfc1..., claimed head 34c8112..., actual first parent 4d6e1ef..., and the single intervening commit whose only path is research/RESEARCH-STATE.md; the positive test proves the whole chain (check 1). R3 PASSED (quarantine proven, never accepted; missing/duplicate/mismatched receipts rejected): at the counter head check_transcript excludes 058-a from accepted reports and lists it in quarantined_reports under corrective 058-b, and check_report_history reports exactly one quarantined entry (checks 3-4). R4 PASSED (bytes unchanged, only 058-b report and counter added): 058-a order/report bytes equal the receipt pins (check 5); the round's commits touch exactly the ordered paths and this SELF touches only the report path. R5 PASSED (D1 entry open, no merge): CRIT-0001 was appended with Status OPEN / Human disposition PENDING; nothing merged.",
  "critical_action": "APPENDED CRIT-0001",
  "documentation": "No product or governance documentation change, per the order. This final report is the only new document: it states that report 058-a remains INVALID_QUARANTINED (never accepted, never amended) and records the exact recovery boundary (one-off 058-a-under-058-b receipt proof) and the outstanding CRIT-0001 human gate.",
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
  "human_gates": "CRIT-0001 (category data integrity, severity high) is OPEN - HUMAN ADJUDICATION REQUIRED: the owner's latest attributable disposition must be ACCEPTED before any development merge of PR #65; this round appends the entry and performs no merge, deployment or disposition. Owner/strategy owns: final-head CI observation (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history), CRIT-0001 adjudication, and the authorized merge.",
  "id": "058-b",
  "implementation": "Only oap/bin/oap_core.py: (1) FORWARD_RECOVERY_VALIDATION_ERRORS gains REPORT_PARENT. (2) New _quarantine_recognition: for a report whose report-only commit first parent differs from its declared implementation_head, scan the selected tree's oap/orders for the unique successor order whose prior_report_recovery receipt names this exact report and return the full structural recovery proof only when it succeeds, else None so the caller fails closed. (3) check_report_history records a receipt-proven mismatch as a quarantined_reports entry instead of failing; every other mismatch stays a hard REPORT_PARENT, and the frozen 006 incident handling is untouched. (4) _historical_report_recovery gains a history_revision kwarg; a REPORT_PARENT receipt must additionally pin reported_implementation_head and the complete first-parent delta (parent_delta_commits/parent_delta_paths), the prior report body must fully validate (any body error fails closed as RECOVERY_VALIDATION_ERROR), the first-parent chain from the claimed head to the actual parent must equal the pinned delta exactly, and each delta commit must touch exactly its pinned path. A module-level in-flight set lets a nested history check inside the proof treat exactly the report path being proven as quarantined without re-proving or silently accepting it. (5) check_transcript routes REPORT_PARENT through the same receipt-bound recovery; when no successor receipt names the report it re-raises the original REPORT_PARENT instead of masking it with RECOVERY_LINKAGE_MISSING (reviewer compatibility fix). (6) One-off scope guard (CRIT-0001): after prior-report body validation the parent-mismatch route is authorized only for 058-b correcting 058-a; any other pair fails RECOVERY_SCOPE even with a fully valid body and a fully proven delta. Focused proofs added to oap/tests/test_forward_recovery.py (new ReportParentQuarantineTests: hard failure without a receipt; the exact 058-b receipt proves the quarantine through prove_forward_report_recovery, check_report_history and check_transcript; 13 receipt mutations fail with exact codes; a duplicate successor receipt fails closed; a synthetic 059 pair with a body-invalid report fails RECOVERY_VALIDATION_ERROR; a synthetic 060 pair with a valid body fails RECOVERY_SCOPE) and to oap/tests/test_report_history_cache.py (synthetic repo: mismatch without a receipt is a hard REPORT_PARENT; real-history clone: mutating the quarantined 058-a report is REPORT_HISTORY_MUTATION). CRITICAL.md received the exact 4016-byte CRIT-0001 payload via oap/bin/append_critical.py with --accepted-ref 0c14088 (open human gate). The oap_core.py entry in oap/GENERATED-FILES.json refreshed sha256/bytes only. research/RESEARCH-STATE.md changed the single field identities.oap_reports_reviewed from 137 to 138.",
  "implementation_head": "68da60bfa5142d250e9af4645ea995d8b5bb44c5",
  "limits": "Honest limits: final-head CI is not observed - no final-head CI run exists yet and no future pass is claimed; the report commit's own CI has not run at report time. research/tests/test_research_state_consistency.py -k registry_and_report_counts cannot pass before this report file exists (at the counter head it counts 137 reports against counter 138); at the final head it sees 138 counted reports (139 files minus the historical 007-o exclusion) and counter 138, which is where the order places it and is not claimed here. verify_report and the remote PR-head verification run after the push per the standard publication flow (publication_verified false).",
  "negative_paths": "No product, proxy, teacher, training-data, label, archived-exchange, collection controller/supervisor or deployment change; no full local suite run; no CI workflow, gate or research-result change; no report-history incident-manifest change; no rewrite, amend or force of any 058-a commit, report or order; no model calls, no data generation, no network or service change other than the single push to PR #65; no merge while CRIT-0001 is open; no subagents or background processes; unrelated untracked state (.rclone-speed-test/, .research-test-scratch/, corpus/) untouched; no private model text or responses in any public file.",
  "no_merge": true,
  "order_path": "oap/orders/058-b-gams-report-recovery.md",
  "order_sha256": "e248dd061d780a905fbb3b8047ce18b6970dd55bf4d58a802963fe2e1aa91ac2",
  "pr": 65,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr_observed_at": "2026-12-25T17:47:10+00:00",
  "pr_state": "open",
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/65",
  "privacy": "No raw model text, prompts, answers, exchanges, customer data, credentials or private host paths in this report or any public file; the synthetic fixtures derive only from the public order/report templates plus synthetic strings. All untracked private work preserved. The CRIT-0001 payload is the order's own critical-entry fence content (4016 bytes, sha256 24dc33c9...), appended from the order file with --accepted-ref 0c14088, leaving CRITICAL.md at 14700 bytes.",
  "publication_commit": "SELF",
  "publication_verified": false,
  "report_written_at": "2026-12-25T19:38:23+00:00",
  "result": "COMPLETE",
  "scope": "058-b, AMEND_EXISTING_PR, PR 65 (open), branch oap/058-gams-retry-provenance, base main 0c14088b48f8d49243ef013aaba076ff47d0c46d. Forward commits on the preserved 058-a head 4bbdfc1: activation 72ddd39f689c5891ca5b5b7a5a7a7a7cc3ba481f (order and oap/active), implementation 3cf302c7ce72cc06fb43ad4df14691810d697211 (oap/bin/oap_core.py, both named test files, CRITICAL.md, oap/GENERATED-FILES.json), scope binding 4cea47a2eb58b432ee20bbc994b486fea1c2c394 (oap/bin/oap_core.py, oap/tests/test_forward_recovery.py, oap/GENERATED-FILES.json), counter 68da60bfa5142d250e9af4645ea995d8b5bb44c5 (research/RESEARCH-STATE.md, single field 137 to 138). This COMPLETE report is the sole-path SELF with literal parent 68da60bfa5142d250e9af4645ea995d8b5bb44c5. Report 058-a remains INVALID_QUARANTINED. No new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process.",
  "setup": "Qualified Python 3.12 .venv for the focused pytest runs; OAP_ROLE=coding exported for every OAP helper CLI invocation. The new fixtures clone the full real history from this worktree into persistent scratch (TMPDIR outside /tmp) and detach at 4bbdfc1...; the synthetic 059/060 rounds exist only inside those disposable clones and in this file's test code. Live-service handling per the order: the Qwen collection controller kept running; the stopped Mistral supervisor was neither restarted nor re-pinned by this round.",
  "starting_remote_sha": "0c14088b48f8d49243ef013aaba076ff47d0c46d"
}
```
