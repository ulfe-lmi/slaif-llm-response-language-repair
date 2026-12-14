# FINAL REPORT 051-d - Reconcile three baseline integration tests with the implemented runtime contracts

```oap-report
{
  "id": "051-d",
  "result": "COMPLETE",
  "order_path": "oap/orders/051-d-baseline-contract-tests.md",
  "order_sha256": "aaec277927e30087e6f7c0c50c7b9380bd99e88846145b611e30d9b02f0c2c98",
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
  "publication_commit": "SELF",
  "implementation_head": "2dfd3077d0500889e27984bd653247c17cc5c3d3",
  "publication_verified": false,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 57,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/57",
  "pr_state": "open",
  "branch": "oap/051-grammar-repair",
  "base_sha": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
  "starting_remote_sha": "843992c58d83a061f49b1995a8ec74828144b361",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/051-d-baseline-contract-tests.md --order-sha256 aaec277927e30087e6f7c0c50c7b9380bd99e88846145b611e30d9b02f0c2c98 --accepted-ref 843992c58d83a061f49b1995a8ec74828144b361 --order-id 051-d",
      "result": "PASSED",
      "sha": "79cb4abf76640c9051486d37be298d4e4cf5e67b",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at HEAD 2dfd3077d0500889e27984bd653247c17cc5c3d3 (the counter commit; the only delta from 79cb4abf76640c9051486d37be298d4e4cf5e67b is the single research/RESEARCH-STATE.md counter line and every in-scope byte is identical): 'candidate review valid', structure valid, allowed_changes exactly the four carried-forward authorized governance paths. No governance bytes changed in this round: every canonical identity is byte-identical to the trusted 843992c58d83a061f49b1995a8ec74828144b361 blobs, so the canonical deltas are empty and proven through Git."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 79cb4abf76640c9051486d37be298d4e4cf5e67b",
      "result": "PASSED",
      "sha": "79cb4abf76640c9051486d37be298d4e4cf5e67b",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 79cb4abf76640c9051486d37be298d4e4cf5e67b: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 79cb4abf76640c9051486d37be298d4e4cf5e67b",
      "result": "PASSED",
      "sha": "79cb4abf76640c9051486d37be298d4e4cf5e67b",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 79cb4abf76640c9051486d37be298d4e4cf5e67b: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "2dfd3077d0500889e27984bd653247c17cc5c3d3",
      "publication_head_claim": false,
      "note": "All actual EXIT=0 at the final bytes (working tree identical to 2dfd3077d0500889e27984bd653247c17cc5c3d3): lock resolves 31 packages, ruff 'All checks passed!' on the configured repo scope, mypy 'Success: no issues found in 14 source files'. Configured scopes unchanged and not broadened."
    },
    {
      "command": "The three named failed tests at the final bytes from concept-verification with CONCEPT_PANDOC set to the qualified Pandoc 3.7.0.2 executable and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_repair_details_integration.DetailsComposedRollbackTests.test_conflicting_group_rollback_delivers_empty_edits test_scaled_review_integration.CrossBatchInteractionTests.test_conflicting_edits_in_separate_batches_rejected_as_group test_review_transport.ConstructorWiringTests.test_main_wires_validated_real_constructor",
      "result": "PASSED",
      "sha": "79cb4abf76640c9051486d37be298d4e4cf5e67b",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 on the final bytes (identical to 79cb4abf76640c9051486d37be298d4e4cf5e67b): Ran 3 tests in 1.292s, OK, zero failures, zero errors, zero skips. The pre-fix state was reproduced first at 843992c58d83a061f49b1995a8ec74828144b361 with the same pinned Pandoc: three FAILED - the two composed rollback tests with 502 != 200 (the recording observer raised TypeError on the keyword-only domain_recheck argument the real validator passes) and the constructor test with SlotLimitedReviewer is not an instance of Recorder (the 051-a R4 wrapper). The strategic pane independently re-ran the same three tests 3/3 with the system pandoc in 1.82s and recorded that the diff is limited to the three named tests (cited from the private note baseline-independent-051d.txt, not repeated in this pane)."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "2dfd3077d0500889e27984bd653247c17cc5c3d3",
      "publication_head_claim": false,
      "note": "Not run per the order's non-goals (no full local suite); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "2dfd3077d0500889e27984bd653247c17cc5c3d3",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The workflow candidate-review pins are the unchanged 051-a pins (order-bound to the 051-a order sha and accepted base 6cc90d5), preserved byte-for-byte per this order. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-14T04:41:01Z",
  "report_written_at": "2026-12-14T04:41:01Z",
  "implementation": "Test-only reconciliation round on PR #57 (AMEND_EXISTING_PR), branch oap/051-grammar-repair, from the published and independently verified 051-c head 843992c58d83a061f49b1995a8ec74828144b361. The implementation commit 79cb4abf76640c9051486d37be298d4e4cf5e67b stages exactly the three authorized test paths (scoped test edits by secondary pane23, credited; this pane reviewed the diff and ran the evidence): (1) test_repair_details_integration.py and test_scaled_review_integration.py - in the two failing composed rollback tests the recording validate_composed observers now accept the keyword-only domain_recheck=None argument that the real composed validator carries since the 051-a grammar route and forward it unchanged; every other assertion (request, record, rollback, wire) is byte-identical, the diff being exactly +2 lines per file. (2) test_review_transport.py - ConstructorWiringTests.test_main_wires_validated_real_constructor now verifies the 051-a R4 process-wide slot wrapper: the engine holds a proxy.SlotLimitedReviewer, the wrapper's inner is exactly the recorded validating Recorder (created count 1, REVIEWER_HTTP_TIMEOUT_SECONDS timeout retained, is-identity on the recorded instance), and the wrapper's pool limit equals the created reviewer's policy.review_max_concurrency; all existing port, fileno, engine-type and lifecycle assertions are retained. Counter commit 2dfd3077d0500889e27984bd653247c17cc5c3d3 (exactly one file, one line): research/RESEARCH-STATE.md oap_reports_reviewed 128 to 129, paired with this report. No runtime, proxy, validator, CI, governance, architecture or documentation bytes changed; no merge, no history rewrite.",
  "documentation": "No operator documentation change, as the order's Documentation section requires none and the reconciliation is internal test compatibility only.",
  "criteria": "R1 PASSED: the two composed rollback tests accept the real domain_recheck keyword and forward it unchanged to the real composed validator, with all exact request, record, rollback and wire assertions retained and passing. R2 PASSED: the constructor wiring test verifies the actual SlotLimitedReviewer, the actual Recorder inside it, and the configured slot limit, keeping all existing constructor and lifecycle assertions. R3 PASSED: the exact three failed tests were run with CONCEPT_PANDOC set to the qualified 3.7.0.2 executable and pass on the final bytes (Ran 3 tests, OK, zero skips), with no full local suite, prior reports and CI pins preserved, one SELF report with literal parent, and remote verified before the response. Acceptance: all three formerly failing methods pass with their original behavioral assertions; the final existing CI is required before development merge (PENDING, root-owned).",
  "negative_paths": "No other product behavior change, no CI behavior or pin change (051-a pins preserved byte-for-byte), no governance, architecture, compact projection, map, manifest, helper or workflow edit, no documentation change, no full local suite, no deployment, no live model or reviewer calls, no training. No new PR, no branch change, no merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions. No secrets, no private host paths, no raw corpus text or customer data in this report or any public file. All prior rounds, orders, reports and the immutable history remain byte-for-byte unchanged.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 051-d order bytes (digest-pinned in the command) and the actual final working tree at the counter commit 2dfd3077d0500889e27984bd653247c17cc5c3d3: the helper compares every canonical identity against the trusted 843992c58d83a061f49b1995a8ec74828144b361 git blobs, and since this round changes no governance bytes the canonical deltas are empty and proven through Git (allowed_changes remains exactly the four carried-forward authorized paths, all unchanged). Both whitespace bases ran at the literal 79cb4abf76640c9051486d37be298d4e4cf5e67b commit and passed with exactly the six pinned incident paths. The configured statics ran at the final bytes. The diff is limited to the three named test paths (git diff --stat: 17 insertions, 3 deletions across exactly those files) and was reviewed line-by-line before the implementation commit. The three named tests were first reproduced failing at 843992c58d83a061f49b1995a8ec74828144b361 with the pinned Pandoc 3.7.0.2 (502 != 200 twice, SlotLimitedReviewer is not an instance of Recorder) and pass on the final bytes with the same pinned Pandoc (Ran 3 tests in 1.292s, OK); the strategic pane's independent 3/3 run with the system pandoc (1.82s) is cited from the private note, not repeated. Pre-existing ruff findings in the three touched files (present at HEAD, outside the edited regions) were verified against git show HEAD: and left untouched as out of scope; the configured-scope ruff passes.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the pinned Pandoc 3.7.0.2 for the three named runs via CONCEPT_PANDOC, invoked from concept-verification with PYTHONPATH=.:tests and ../.venv/bin/python. The strategic pane's independent run used the system pandoc. No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the three in-scope test paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file. Private coordination notes remain under workorders/grammar-051/ at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the order's non-goals. No live model quality is claimed; the evidence is the three named behavioral tests plus the configured statics. The concept-verification tree remains outside the configured ruff and mypy scopes (pre-existing tree-naming constraint); the pre-existing findings in the three touched files are at HEAD, outside the edited regions, and left untouched.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. No deployment, no new permission or milestone claim in this round.",
  "scope": "051-d, AMEND_EXISTING_PR, PR #57 (open, non-draft), same branch oap/051-grammar-repair, base main at 6cc90d5fcc3c6ce986c50cd210e42c5624015408. The remote branch was at 843992c58d83a061f49b1995a8ec74828144b361 at PR observation (state OPEN at 2026-12-14T04:41:01Z) and is advanced to this report's commit by the single push after this report. Forward commits: activation 942de60fd1e763867b19961f8a949dd8236e16f9 (2 paths: the order and oap/active), implementation 79cb4abf76640c9051486d37be298d4e4cf5e67b (3 paths, secondary pane23 scoped test edits credited) and counter 2dfd3077d0500889e27984bd653247c17cc5c3d3 (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 2dfd3077d0500889e27984bd653247c17cc5c3d3, followed by one push, REMOTE verification and one exact response OK. The 051-a, 051-b and 051-c reports, their bytes and the CI pins are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
