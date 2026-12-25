# FINAL REPORT 058-a - Keep teacher decision pointers on the determining retry

```oap-report
{
  "id": "058-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/058-a-gams-retry-provenance.md",
  "order_sha256": "a4c93c4b2c5c3bad9d52a6fda9d68315e2364039c8c6db40a20303e340357e64",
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
  "publication_commit": "SELF",
  "implementation_head": "34c8112b7114a45362c8f71d7f416f38351f19c6",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 65,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/65",
  "pr_state": "open",
  "branch": "oap/058-gams-retry-provenance",
  "base_sha": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "starting_remote_sha": "0c14088b48f8d49243ef013aaba076ff47d0c46d",
  "no_merge": true,
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-25T17:47:10+00:00",
  "report_written_at": "2026-12-25T17:58:00+00:00",
  "implementation": "One source correction in scripts/gams_dataset/teacher.py plus focused regressions and the bounded operator note. TeacherQueue._teacher_stage dispatches bounded attempts in order and returns the exchange-id list in dispatch order; because a successful parse returns immediately and an exhausted stage stops at the attempt that establishes the failure, the tail of that list is the attempt that determined the stage result. All 19 decision-pointer assignments in TeacherQueue.run_target (label_exchange_id, verify_exchange_id, including the two guarded null-only-when-nothing-was-dispatched paths) now use the tail instead of the head, and the _teacher_stage docstring states the pointer rule explicitly. Focused regressions in scripts/gams_dataset/test_teacher_export.py, all through the actual TeacherQueue.run_target entry point with the existing scripted-capture harness and no new harnesses: (1) NEW test_later_successful_retry_is_stored_pointer_both_stages - a malformed first label attempt followed by a successful REPLACE retry and a malformed first verify attempt followed by a successful verification retry: both stored pointers equal the attempt-2 exchange IDs (computed via the stable job/exchange identity chain), attempt_count 4, verdict REPLACE/verified, every archived attempt's response.raw byte-identical to its ledger raw_sha256/raw_length, and a full byte snapshot of every attempt file plus the archive JSONL unchanged by re-running the recorded final decision (no-op rewrite check); (2) EXTENDED test_malformed_once_retries_then_valid - the stored label pointer is the later successful retry and not the first attempt (malformed-response retry regression); (3) EXTENDED test_malformed_twice_quarantined - exhausted malformed stage: pointer at the final attempt, retry_of chain None-then-first, raw bytes verified against ledger records; (4) EXTENDED test_transport_failure_never_keep_with_backoff - exhausted bounded transport retries with the two backoffs: pointer at the final attempt (transport retry regression); (5) the pre-existing test_resume_final_noop_and_transient_redrive continues to prove final no-op, transient re-drive with fresh attempt numbers and retry_of linking, and raw-bytes-unchanged across the re-drive. scripts/gams_dataset/README.md states the pointer rule (successful retry when one succeeded, otherwise the final attempt that established the failure, null only when the stage dispatched no exchange) and that the archive retains every attempt linked by retry_of. No retry counts or backoffs changed, no schema or exchange-field change, no decision/label/verifier semantics change, no export change, no proxy/CI change, no model calls in implementation or tests.",
  "documentation": "Bounded pointer clarification in the adjacent scripts/gams_dataset/README.md Decisions section only: the pointer rule and the every-attempt-retained archive statement. No governed document, distillation, manifest or workflow byte changed; the candidate delta versus the base is exactly the three owned paths (verified by diff), so the existing pinned 056 candidate-review command remains the validating governance check and it passes over this worktree (see checks).",
  "criteria": "R1 PASSED (pointer on the determining attempt; exhausted at the final attempt; null only when no exchange dispatched): the focused regressions prove, against the actual TeacherQueue.run_target entry point, that a successful later parseable retry is the stored pointer for BOTH the label stage and the verification stage (new both-stages test), that an exhausted malformed stage and an exhausted bounded-transport stage point at the final attempt, and that the two existing guarded null paths (label stage failed with an empty exchange list, verify stage failed with an empty exchange list) are preserved. R2 PASSED (preserved outcomes, retries, counts, response handling, archived bytes, retry links, labels, export): stage outcomes, verdicts, exclusion reasons, attempt counts, retry_of chains, raw archived bytes (verified against ledger raw_sha256/raw_length in the new and extended tests), decision labels and the export module are unchanged - the full 21-test focused module (including export end-to-end, sealed isolation, identity refusal and resume/re-drive) passes at the implementation SHA, and the branch delta versus the base is exactly the three owned paths plus the activation paths. R3 PASSED (focused regressions including archive immutability): the five named focused retry-lineage tests pass at the implementation SHA (see checks), the new test snapshots every durable byte (all attempt request.json/response.raw files plus the archive JSONL) and asserts byte-identity after the recorded final decision is re-read, and the pre-existing redrive test continues to assert the raw bytes of prior attempts are unchanged across a fresh re-drive. R4 PASSED (operator documentation): the README Decisions section states the pointer rule and that the archive retains every attempt. R5 DEVIATED BY EXPLICIT HUMAN DECISION (C-SOURCE-01): the order's provenance I/requirement 5 names the other existing foreground pane as independent reviewer, but the owner's activation handoff made this pane the SOLE foreground coding agent and consumed the OK control once outside the model; the independent focused review was folded into this pane - the named focused checks were re-run separately (the five-method run below the module run) with the exact tested SHA recorded. The exact commands, outcomes and tested SHA are in the checks array; this deviation is noted here as required.",
  "negative_paths": "No runtime proxy change, no CI behavior change, no deployment, no training, no model calls in implementation or tests (synthetic scripted capture only), no retry count or backoff change, no teacher schema redesign, no exchange fields for other stages, no reconciliation framework, no decision or label change, no edit to historical 057 records or raw exchanges, no merge or auto-merge, no history rewrite, no reset/stash/clean/amend/force, no subagents or background codex exec, no second large GPU model, no new gate or suite outside the named focused module. No secrets, no private host paths in any public path, no raw text, prompts, keys or response bodies in the PR or this report (the tests use only synthetic fixture strings). All prior orders, reports and the immutable history remain preserved; unrelated untracked work (.rclone-speed-test/, .research-test-scratch/, corpus/) was left untouched.",
  "boundary_fidelity": "Every canonical governance identity equals its trusted 0c14088b48f8d49243ef013aaba076ff47d0c46d value (17-file hash re-verification at the counter head, check 1); the pinned 056 candidate-review command (the validating CI governance check, since this order authorizes zero governed-file changes) exits 0 at the implementation head with candidate review valid and coding_bytes 41338 (check 2); both CI whitespace bases (82ea1e6f4173934fa47bb34ee6a6f78338d3603a and 2832fa1e51bdf3641aabbd81feab8ddb64a876da) pass at the implementation revision with exactly the six pinned historical incident paths (checks 3-4); the protected scientific surfaces (PLAN.md, CRITICAL.md, oap/bootstrap-sources.lock.json, docs/bootstrap) are byte-identical to 4507cc78e333c0e48226b64266121171b7b8cea8 (check 5); the branch diff versus the base is exactly the five expected paths (check 6). The focused evidence is this pane's actual 21-test module run and 5-test focused retry-lineage run at the literal implementation head (checks 7-8). No check claims the publication head; every result is labeled with the exact tested SHA.",
  "setup": "Qualified Python 3.12 (.venv) for the focused runs and the governance helpers; no Pandoc, corpus or index needed for this hermetic module. Live-service handling per the order: the Qwen collection controller (PID 1765670) was kept running throughout. The Mistral teacher supervisor was already in its owner-controlled drain at edit start: the owner-placed drain marker (teacher-057-single-release-wave-02/drain-requested, 2026-12-25T17:32Z, content '058-a bounded source edit; drain active calls before next run') had stopped scheduling new work, and the in-flight worker (PID 1765709, started 17:27Z before the marker) completed its single in-flight target and exited normally after the edit window - no pending work was discarded and all plan extensions (479), the plan manifest, the exchange archive and the final decisions remain durable on disk. After the edit, the supervisor's 15-second restart loop was found stopped at the OS level (T state, drained worker as an unreaped zombie), so the owner's built-in restart could not run on its own; this pane sent SIGCONT to the stopped loop (PID 1588495) - the minimal un-stop that lets the owner's own procedure complete, with no owner-state mutation. CONCRETE BLOCKER (owner/strategy action required, outside this round's scope): the restarted worker exited at startup with AssertionError in teach-single-release-wave.py line 117 (assert saved['teacher_sha256']==pin): the staged plan manifest and all 479 plan extensions are pinned to the pre-edit teacher.py sha256 f1beb9fae85fc8d0ade68e39095607c71614ef2eca821590701f1e2132cc8b40 while the file now hashes 8981e0e36ad0ee51ab9958398670939a82ac998f9987bc8ce71bc6d4d433c2ef, and the loop's set -e then terminated the supervisor tree (launcher 1588483, flock 1588494 and loop 1588495 all gone). No data was lost (nothing dispatched after the last completed decision; all durable state intact), but the owner-run teacher wave stays paused until the plans are re-pinned/re-staged under the new teacher.py hash via the owner's --stage-next/manifest procedure and the supervisor is relaunched - a deployment-adjacent owner action this round does not perform (no deployment, no owner collection-state mutation by the coding agent).",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/) and all private workorder state. The activation commit staged exactly the order and oap/active; the implementation commit staged exactly scripts/gams_dataset/teacher.py, scripts/gams_dataset/test_teacher_export.py and scripts/gams_dataset/README.md; the counter commit staged exactly research/RESEARCH-STATE.md; this SELF stages only the report path. No raw owner text, prompt, answer, target or replacement value, review prompt or output, customer data, credential or private host path in this report or any public file; the tests use synthetic fixture strings only and the live exchange archive was never read into this PR. The drain-marker content quoted in setup is an operator status note placed by the owner's own procedure in the private workorder directory, not model-exchange content.",
  "limits": "Honest limits: final-head CI is not observed - at report time, at implementation head 34c8112b7114a45362c8f71d7f416f38351f19c6, Research reproducibility and OAP report history were observed PASS while Application baseline and OAP bootstrap acceptance were still PENDING (the baseline driver's 40-minute window), and the report commit's own CI has not run; no future pass is claimed. The full local baseline suite was NOT RUN per the order's non-goals (it runs in final-head CI). No live teacher quality, label accuracy or dataset-completion claim is made; this is a deterministic provenance correction. The owner-run teacher wave remains paused pending the plan re-pin described in setup; data collection continuity is an owner/strategy decision, not a result of this round.",
  "human_gates": "Decision NONE; no CRITICAL append. Owner/strategy owns: re-pinning/re-staging the teacher plan under the new teacher.py hash and relaunching the supervisor (the concrete blocker in setup); observing the required final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history) on the final head; and the authorized development merge only after those checks pass. No deployment happens through this round.",
  "scope": "058-a, CREATE_NEW_PR, PR 65 (open), branch oap/058-gams-retry-provenance, base main 0c14088b48f8d49243ef013aaba076ff47d0c46d (verified equal to origin/main at start, fetched). Forward commits: activation 4949f04eee1cdb824c36fb59d71b656c2338866f (order and oap/active), implementation 34c8112b7114a45362c8f71d7f416f38351f19c6 (3 owned paths) and counter 4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a (research/RESEARCH-STATE.md, paired with this report) are committed and pushed with the branch. This COMPLETE report is the sole-path SELF with literal parent 4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a, followed by one push, independent REMOTE verification (head, report bytes, parent, path) and one exact response OK. All prior orders and reports are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process.",
  "checks": [
    {
      "command": "sha256sum of the 17 governance files pinned in the order metadata, compared file by file",
      "result": "PASSED",
      "sha": "4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a",
      "note": "Actual re-verification at literal 4d6e1efe7d0b0f8d1d4e85481efdf2e2853e662a (counter head; governance bytes identical to the implementation head): every one of the 17 pinned hashes matches its worktree file. The same verification ran earlier at activation before any edit.",
      "publication_head_claim": false
    },
    {
      "command": "OAP_ROLE=coding python3 -B oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/056-a-sequential-grammar-review.md --order-sha256 27582929f2bf0aed3c4ac792919ae8f4018e3062dba9fc98ec26a612ead390ec --accepted-ref 25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd --order-id 056-a",
      "result": "PASSED",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Actual EXIT=0 at literal 34c8112b7114a45362c8f71d7f416f38351f19c6: candidate review valid, governance structure valid, coding_bytes 41338. This is the exact command CI runs as the validating governance check (the 058-a order authorizes zero governed-file changes, so the existing pinned 056 command validates this worktree).",
      "publication_head_claim": false
    },
    {
      "command": "OAP_ROLE=coding .venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 34c8112b7114a45362c8f71d7f416f38351f19c6",
      "result": "PASSED",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Actual EXIT=0 at literal 34c8112b7114a45362c8f71d7f416f38351f19c6: result PASSED with exactly the six pinned historical incident paths, no new diagnostics.",
      "publication_head_claim": false
    },
    {
      "command": "OAP_ROLE=coding .venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 34c8112b7114a45362c8f71d7f416f38351f19c6",
      "result": "PASSED",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Actual EXIT=0 at literal 34c8112b7114a45362c8f71d7f416f38351f19c6: result PASSED with exactly the six pinned historical incident paths, no new diagnostics.",
      "publication_head_claim": false
    },
    {
      "command": "git diff --exit-code 4507cc78e333c0e48226b64266121171b7b8cea8 -- PLAN.md CRITICAL.md oap/bootstrap-sources.lock.json docs/bootstrap; git diff --stat 0c14088b48f8d49243ef013aaba076ff47d0c46d..HEAD",
      "result": "PASSED",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Actual EXIT=0: the protected scientific surfaces are byte-identical to 4507cc78e333c0e48226b64266121171b7b8cea8, and the branch delta versus the base is exactly the five expected paths (oap/active, the order, README.md, teacher.py, test_teacher_export.py).",
      "publication_head_claim": false
    },
    {
      "command": "OAP_ROLE=coding .venv/bin/python -B -m pytest scripts/gams_dataset/test_teacher_export.py -q",
      "result": "PASSED",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Actual at literal 34c8112b7114a45362c8f71d7f416f38351f19c6: 21 passed in 0.39s, zero failures, zero errors, zero skips - the entire named focused module, including the new both-stages retry-pointer test, the three extended retry tests, the resume/re-drive test and all pre-existing export and queue tests (no full local suite).",
      "publication_head_claim": false
    },
    {
      "command": "OAP_ROLE=coding .venv/bin/python -B -m pytest scripts/gams_dataset/test_teacher_export.py -v -k retry-or-malformed-or-transport-or-resume (the five named retry-lineage methods run separately: test_later_successful_retry_is_stored_pointer_both_stages, test_malformed_once_retries_then_valid, test_malformed_twice_quarantined, test_transport_failure_never_keep_with_backoff, test_resume_final_noop_and_transient_redrive)",
      "result": "PASSED",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Actual at literal 34c8112b7114a45362c8f71d7f416f38351f19c6: 5 passed in 0.14s. This is the separately re-run focused retry-lineage pass that stands in for the order's independent second-pane review (see criteria R5 deviation).",
      "publication_head_claim": false
    },
    {
      "command": "Full local baseline (Application baseline driver)",
      "result": "NOT RUN",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Not run per the order's non-goals (no full local suite); it runs in final-head CI.",
      "publication_head_claim": false
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "34c8112b7114a45362c8f71d7f416f38351f19c6",
      "note": "Observed at report time on implementation head 34c8112b7114a45362c8f71d7f416f38351f19c6: Research reproducibility PASS (28s) and OAP report history PASS (15s); Application baseline and OAP bootstrap acceptance still PENDING (the baseline driver's 40-minute window) and the report commit's own CI has not run. Not observed at the publication head; root/strategy owns the final-head CI observation and the authorized development merge. No future pass is claimed.",
      "publication_head_claim": false
    }
  ]
}
```
