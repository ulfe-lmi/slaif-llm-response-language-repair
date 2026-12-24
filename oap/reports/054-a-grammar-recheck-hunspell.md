# FINAL REPORT 054-a - Repair grammar rechecks and bound batch dictionary scans

```oap-report
{
  "id": "054-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/054-a-grammar-recheck-hunspell.md",
  "order_sha256": "5eb65a724f68909f315a8242cf05f3b4e824c00898949e1d69795b9ec42dba6c",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "f4a8708b369d353da36bff2d678f5645c6986a2aa1b149740d08067c86da6f52",
    "ARCHITECTURE.md": "c3b093b1affd64399fdc7343b8cff631f79cd0b512523c2f8043f84a49d2ac95",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "e74d31e1ee934a94a30d1e20eb339836735eb8b280a6792498d7aca99ef694bf",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "2c57e0b99540ea9abdcd54c731359bfb69cfc3af",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 60,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/60",
  "pr_state": "open",
  "branch": "oap/054-grammar-recheck-hunspell",
  "base_sha": "39688b5a86e28fbe42d7d2877e0b760ef78bb2a3",
  "starting_remote_sha": "39688b5a86e28fbe42d7d2877e0b760ef78bb2a3",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/054-a-grammar-recheck-hunspell.md --order-sha256 5eb65a724f68909f315a8242cf05f3b4e824c00898949e1d69795b9ec42dba6c --accepted-ref 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3 --order-id 054-a",
      "result": "PASSED",
      "sha": "9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 9cb59a8298223f8d2e0c17293c9c227bd4014b0f: 'candidate review valid', structure valid, coding_bytes 41338, allowed_changes exactly the four order-authorized governance paths (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json). Every canonical identity was compared against the trusted 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3 git blobs; the canonical deltas are limited to exactly those four paths (architecture revision 2.16, compact projection at 19,996 bytes within the 20,000-byte limit, map and manifest refresh, generated inventory), all proven through Git."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "result": "PASSED",
      "sha": "9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 9cb59a8298223f8d2e0c17293c9c227bd4014b0f: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "result": "PASSED",
      "sha": "9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 9cb59a8298223f8d2e0c17293c9c227bd4014b0f: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/ruff check concept-verification/composed_validation.py concept-verification/foreign_detection.py concept-verification/proxy.py concept-verification/tests/test_foreign_detection.py concept-verification/tests/test_grammar_integration.py; .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "2c57e0b99540ea9abdcd54c731359bfb69cfc3af",
      "publication_head_claim": false,
      "note": "All actual at the final bytes (2c57e0b99540ea9abdcd54c731359bfb69cfc3af): lock resolves 31 packages, ruff 'All checks passed!' on the configured repo scope and on the five changed concept-verification files (after the in-round two-line lint cleanup: one import reordering and one unquoted forward reference), mypy 'Success: no issues found in 14 source files'. Configured scopes unchanged and not broadened."
    },
    {
      "command": "From concept-verification with CONCEPT_PANDOC set to the qualified Pandoc 3.7.0.2 executable and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_composed_validation test_grammar_detection test_grammar_integration test_foreign_detection test_runtime_acceptance test_runtime_corpus test_repair_details_integration test_scaled_review_integration test_review_batch",
      "result": "PASSED",
      "sha": "9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at 9cb59a8298223f8d2e0c17293c9c227bd4014b0f: 'Ran 373 tests in 173.481s, OK', zero failures, zero errors, zero skips - the composed validation, grammar detection, grammar integration (including the secondary-pane rebase regression with the exact rebased slice), foreign detection, runtime acceptance, runtime corpus, repair details, scaled review integration and review batch modules at the final bytes. No full local suite."
    },
    {
      "command": "Independent focused and real-tool evidence in the private workorder directory trubar-improvements (qualified local Hunspell hr_HR and sl_SI dictionaries, Apertium hbs-slv, COLESLAW schema v2 index, pinned Pandoc; no remote requests, no provider calls)",
      "result": "PASSED",
      "sha": "9cb59a8298223f8d2e0c17293c9c227bd4014b0f",
      "publication_head_claim": false,
      "note": "Independent rerun at the final bytes (five changed-file digests recorded in verified-054-final-runtime.sha256 and re-verified against the tree): 63 focused tests plus 4 subtests passed; the actual wired foreign_candidates on the qualified 2,289-code-point paragraph completed in 0.906 seconds with the shared 10-second deadline while the extended per-word scalar baseline needed 20.439 seconds to finish the same scan; both produced the same 16 ordered candidates with equal evidence dictionaries; the real Croatian conversion kazaliste to gledalisce passed; a full real-tool RepairEngine replay with BOTH grammar and foreign enabled and a controlled no-network reviewer completed without offset or deadline abort. Labeled scope: local diagnostic evidence on one original paragraph and synthetic cases, never a production performance or linguistic-quality guarantee."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "2c57e0b99540ea9abdcd54c731359bfb69cfc3af",
      "publication_head_claim": false,
      "note": "Not run per the order's non-goals (no duplicate local full suite); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "2c57e0b99540ea9abdcd54c731359bfb69cfc3af",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The workflow candidate-review pins are the 054-a pins (order sha 5eb65a724f68909f315a8242cf05f3b4e824c00898949e1d69795b9ec42dba6c, accepted ref 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3, order-id 054-a) in both workflows with the existing run line behavior unchanged. No future pass is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-24T02:36:47Z",
  "report_written_at": "2026-12-24T02:36:47Z",
  "implementation": "R1 (composed_validation.py plus proxy.py): the domain recheck hook now receives the immutable ComposedRecord identity and the rebased slice coordinates separately - domain_recheck(record, view, view_intervals, start, end) with the record's original bounds untouched and start/end only the exact slice of the composed view; the proxy hook dispatches on record.domain_route and passes the record identity straight through, so an earlier length-changing edit can no longer make the old coordinate-based lookup raise StopIteration; route dispatch and the membership veto stay on the proved composed view for BOTH grammar and foreign, exact-span and failure behavior preserved, and the StopIteration was reproduced in the actual engine before the fix with two accepted edits (an earlier length change plus a later domain candidate) and the rejection case is covered by a controlled re-derive refusing support. R2 (foreign_detection.py): foreign_candidates is two-phase - it first collects the eligible distinct units in source order, then resolves dictionary-known membership with one bounded batched Hunspell list-mode pass (_run_bounded_batch with a temp-file stdin payload, a selector-bounded stdout reader stopping one byte past the 65,536-byte cap, the shared monotonic 10-second deadline covering setup, read and reap, kill on deadline, exit-0-only acceptance, strict per-chunk echoed-unit membership with a missing final newline failing closed, and OSError on the temp-file path mapped to the content-free tool failure); _hunspell_unknown_batch chunks input so worst-case echoed UTF-8 bytes including newlines stay under the cap; Apertium translations run only for HR-known and SL-unknown units and legacy unsafe tokens keep the existing single-token check under the same deadline, preserving per-occurrence case adaptation from each token's own surface (no first-surface cache). The old single-input _run_bounded analyze path and the Apertium runner are unchanged, and runtime defaults are unchanged. Two-line lint cleanup in-round (import ordering in foreign_detection.py, one unquoted forward reference in proxy.py). Forward commits: activation fa25f9d0216fc72171ed0f32ba7f69d135bef61f (order and oap/active), implementation 9cb59a8298223f8d2e0c17293c9c227bd4014b0f (13 paths), counter 2c57e0b99540ea9abdcd54c731359bfb69cfc3af (132 to 133, paired with this report). No merge, no history rewrite.",
  "documentation": "INSTALL.md: the bounded batched foreign-route verdicts paragraph (secondary pane) describing the list-mode pass, the shared deadline and the fail-closed behavior. ARCHITECTURE.md revision 2.16: the affected exact-coordinate and subprocess behavior - domain rechecks keyed on the immutable composed-record identity with the rebased slice passed separately, and the bounded batched Hunspell list-mode pass with its finite input/output bounds - in the affected sections plus revision record 18.18 citing the actual previous revision 2.15 c3b093b1affd64399fdc7343b8cff631f79cd0b512523c2f8043f84a49d2ac95. Compact projection at 19,996 bytes (within the 20,000-byte limit): the A-DETECT-01 opt-in pointer now reads recheck by id, the header references the 2.16 root hash 96ca2129c1b6abdcb37fa86a8e904040f79c44052b3d186c1316ac783f8500f0 and the Order054-a history pointer. Distillation map A-DETECT-01 row and manifest coverage entry updated (UPDATED 054-a comparisons and identities, coding_bytes 41338), generated inventory refreshed (180 entries), and both workflow candidate-review pins refreshed to the 054-a pins with valid YAML. Only affected exact-coordinate and subprocess behavior was documented; the optional switches retain existing defaults.",
  "criteria": "R1 PASSED: the actual engine no longer raises StopIteration when an earlier accepted length change precedes a later domain candidate; the rebase regression (secondary pane, test_grammar_integration.py) proves expanding and shrinking earlier edits retain the original record identity, the exact rebased slice is passed to the route proof, and a veto on the exact rebased source preserves the grammar slice; the intended exact applied edits are asserted with no exception, and the rejection case (controlled re-derive refusing support) is covered. R2 PASSED: the batched list-mode pass is deterministic, avoids the per-word process cost (179 unique eligible words resolved in two list-mode calls plus Apertium on the qualified paragraph versus one Hunspell spawn per word), preserves per-scan cache/order/spelling/translation behavior and per-occurrence case adaptation, keeps the shared 10-second deadline, and fails closed on nonzero exit, truncated or malformed output, and missing dictionaries; real bulk-versus-legacy verdict and candidate parity holds over mixed, case and joiner input (the joiner fixture uses a joined input token with an unjoined output so the existing isalpha Apertium guard is unchanged). R3 PASSED: real tool transport and the short Croatian conversion (kazaliste to gledalisce) ran with qualified local tools, bulk-versus-legacy parity and the isolated medium-length benchmark completed under the existing 10-second deadline (0.906 to 1.043 seconds wired versus 20.439 seconds extended scalar baseline, 16 equal ordered candidates), explicitly labeled as local diagnostic scope with no remote requests. R4 PASSED: no untrusted or private deployed-text payload is in commits, public artifacts or logs; synthetic fixtures express the failure patterns; no selector default, post_llm_verification, GaMS protocol, model, candidate policy, corpus or CI behavior change. Acceptance: composed grammar and foreign proofs retain original record identity under both expanding and shrinking preceding edits, structurally valid answers and fail-closed outcomes remain correct, real Hunspell batching is demonstrably cheaper, and the final existing CI is PENDING (root-owned) for the development merge.",
  "negative_paths": "No runtime default change (the opt-in [grammar] and [foreign] switches retain their existing off defaults), no new route, protocol endpoint or client, no gateway or Codex patch, no model prompting change, no live deployment, no CI behavior change (both candidate pins rebound to this order with the existing run line behavior unchanged), no new milestone gates, no merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions, no subagents or background codex exec. No secrets, no private host paths, no raw corpus text, target or replacement values, review prompt or output, customer data or credentials in this report or any public file. All prior orders, reports, the immutable history and untracked private data remain byte-for-byte preserved.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 054-a order bytes (digest-pinned in the command) and the actual working tree at 9cb59a8298223f8d2e0c17293c9c227bd4014b0f: it compares every canonical identity against the trusted 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3 git blobs, and the canonical deltas are exactly the four order-authorized governance paths, proven through Git. Both whitespace bases ran at the literal 9cb59a8298223f8d2e0c17293c9c227bd4014b0f and passed with exactly the six pinned historical incident paths. The configured statics ran at the final bytes (2c57e0b99540ea9abdcd54c731359bfb69cfc3af). The focused evidence is this pane's actual 373-test run at 9cb59a8298223f8d2e0c17293c9c227bd4014b0f and the independent rerun at the final bytes (63 focused tests plus 4 subtests and the real-tool pipeline, with the five changed-file digests in verified-054-final-runtime.sha256 matching the committed tree). The strategy pane independently verified the candidate-review validation and the 180 exact generated file inventory records. Every check SHA is a literal committed head and no check claims the publication head.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the qualified Pandoc 3.7.0.2 for the focused runs via CONCEPT_PANDOC, invoked from concept-verification with PYTHONPATH=.:tests and ../.venv/bin/python. Qualified local Hunspell with hr_HR and sl_SI dictionaries, Apertium hbs-slv and the COLESLAW schema v2 index from operator-approved isolated paths; the read-only COLESLAW index and dictionaries were never written. Synthetic loopback test fixtures plus the actual local tools for the R3 evidence; no live model calls. No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 13 in-scope paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file. Private coordination notes and the independent evidence remain under the private workorders/trubar-improvements and workorders/deploy-39688b5-coleslaw directories at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the order's non-goals; the real-tool evidence is a local diagnostic on one qualified original paragraph plus synthetic cases with qualified local tools, never a production performance guarantee, and one paragraph cannot generalize live linguistic quality (sentence-by-sentence foreign work on adversarial outputs can still exceed the budget); the concept-verification tree remains outside the configured ruff and mypy scopes (the five changed files pass ruff clean after the in-round two-line cleanup). No live model quality is claimed: all transport evidence is synthetic loopback plus the controlled no-network reviewer replay.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. The previous live 39688b5 remains deployed; no deployment happens through this round and the routes stay explicit opt-ins, reversible by disabling the existing options.",
  "scope": "054-a, CREATE_NEW_PR, PR 60 (open), branch oap/054-grammar-recheck-hunspell, base main 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3. The remote main was at 39688b5a86e28fbe42d7d2877e0b760ef78bb2a3 at start and the branch was pushed from it; the single push after this report advances the branch to this report's commit. Forward commits: activation fa25f9d0216fc72171ed0f32ba7f69d135bef61f (2 paths), implementation 9cb59a8298223f8d2e0c17293c9c227bd4014b0f (13 paths) and counter 2c57e0b99540ea9abdcd54c731359bfb69cfc3af (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 2c57e0b99540ea9abdcd54c731359bfb69cfc3af, followed by one push, REMOTE verification and one exact response OK. All prior orders and reports are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
