# FINAL REPORT 051-c - Correct the optional Apertium stage invocation

```oap-report
{
  "id": "051-c",
  "result": "COMPLETE",
  "order_path": "oap/orders/051-c-apertium-wire.md",
  "order_sha256": "d5a79f53cb71fd4ed521d1064e788d3d27b9b9f3550cb239a17f3f245b919668",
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
  "implementation_head": "34deb92abbac555191f5743eb784a23f55ad2fcb",
  "publication_verified": false,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 57,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/57",
  "pr_state": "open",
  "branch": "oap/051-grammar-repair",
  "base_sha": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
  "starting_remote_sha": "b89c979e3b06cb1f2e0214eca7db38ece2967901",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/051-c-apertium-wire.md --order-sha256 d5a79f53cb71fd4ed521d1064e788d3d27b9b9f3550cb239a17f3f245b919668 --accepted-ref b89c979e3b06cb1f2e0214eca7db38ece2967901 --order-id 051-c",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 re-run at HEAD 34deb92abbac555191f5743eb784a23f55ad2fcb (the counter commit; the only delta from a69c1b1428dcda4c642009e6f98b3bb58a19b25e is the single research/RESEARCH-STATE.md counter line and every in-scope byte is identical): 'candidate review valid', structure valid, allowed_changes exactly the four carried-forward authorized governance paths. No governance bytes changed in this round: every canonical identity is byte-identical to the trusted b89c979e3b06cb1f2e0214eca7db38ece2967901 blobs (the inherited 051 architecture 2.12 state); the only inventory change is the ordered five-entry refresh of oap/GENERATED-FILES.json, which is not a canonical governance identity and is proven through Git."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal a69c1b1428dcda4c642009e6f98b3bb58a19b25e: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal a69c1b1428dcda4c642009e6f98b3bb58a19b25e: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/mypy src tests/contract; .venv/bin/ruff check concept-verification/foreign_detection.py concept-verification/tests/test_foreign_detection.py",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "All actual EXIT=0 at the final bytes (the working tree identical to a69c1b1428dcda4c642009e6f98b3bb58a19b25e): lock resolves 31 packages, ruff 'All checks passed!' on the configured repo scope and on the two touched concept-verification Python files, mypy 'Success: no issues found in 14 source files'. Configured repo scopes unchanged and not broadened."
    },
    {
      "command": "Focused suite at the final bytes from concept-verification with the pinned Pandoc via CONCEPT_PANDOC and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_foreign_detection test_review_policy test_owned_startup test_gams_integration",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 on the final working-tree bytes (identical to a69c1b1428dcda4c642009e6f98b3bb58a19b25e): Ran 183 tests in 46.691s, OK, zero failures, zero errors, zero skips. Includes the 23-test foreign suite (the 051-b 21 tests plus 2 new: the exact ten-stage argv sequence with the bin directory on the executable only, the no-path-prefixed-option-token sweep, the -g generation flag on the autogen stage, and nonzero stage exit 1/2 fail-closed), the startup wiring, the owned-startup suite and the GaMS integration suite; the whole-scan cumulative deadline and disabled-by-default behavior stay green from 051-a/051-b."
    },
    {
      "command": "Named bootstrap acceptance methods at the final bytes from the repo root: PYTHONPATH=oap/tests python3.12 -B -m unittest test_acceptance.Acceptance.test_B09_canonical_reference_no_reseed test_acceptance.Acceptance.test_B11_materializer_dry_noop_refresh test_acceptance.Acceptance.test_B12_worktree_unicode_dirty_fifo test_process_boundaries.Processes.test_B11_scoped_backup_refresh_actual",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 on the final bytes: Ran 4 tests in 44.253s, OK. These are the four methods that failed in CI run 49208674554 on the stale inventory: the pre-fix state was reproduced first (materialize refused the source with SOURCE_GENERATION_DRIFT on ARCHITECTURE-for-agents.md, and B12 surfaced SOURCE_GENERATION_DRIFT where WRONG_TYPE was asserted), then the five-entry oap/GENERATED-FILES.json refresh made all four pass and all 180 inventory entries bind (verified by direct byte/hash comparison of every entry against the working tree)."
    },
    {
      "command": "Real Hunspell and Apertium end-to-end smoke from the isolated packaged tools (rootless package extraction, no system install), no live reviewer calls",
      "result": "PASSED",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Recorded evidence, independently run twice (secondary pane23 and the strategic pane; cited from the private notes, not repeated in this pane): real Hunspell 1.7.2 verdicts (the Croatian dictionary knows the test word, the Slovenian dictionary rejects it and accepts the expected Slovenian option); foreign_word_options through the REAL ten-stage hbs-slv pipeline returned exactly the expected Slovenian option; foreign_candidates over one short synthetic line returned exactly ONE exact-span candidate with that option. Tool versions recorded: lt-proc 3.8.2, Apertium 3.9.12, lttoolbox 3.8.2, hbs-slv 0.5.1, hunspell-hr 25.2.3 (extracted), system Hunspell 1.7.2. Failure behavior is fixture-asserted (stage exit 1/2 fail-closed), not exercised with a deliberately broken real stage."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Not duplicated locally per the order's non-goals (no full local suite); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "a69c1b1428dcda4c642009e6f98b3bb58a19b25e",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The workflow candidate-review pins are the unchanged 051-a pins (order-bound to the 051-a order sha and accepted base 6cc90d5), preserved byte-for-byte per this order; the carried-forward 051 candidate check passed locally on the final bytes, and the named B09/B11/B12 bootstrap methods that failed in run 49208674554 pass locally on the final bytes. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-14T04:28:53Z",
  "report_written_at": "2026-12-14T04:30:24Z",
  "implementation": "Same-PR correction round on PR #57 (AMEND_EXISTING_PR), branch oap/051-grammar-repair, from the published and independently verified 051-b head b89c979e3b06cb1f2e0214eca7db38ece2967901 (accepted main 6cc90d5fcc3c6ce986c50cd210e42c5624015408). Forward history exactly: activation commit 290e0d9faa00fe90c0fb390518fbdb17b58d7c94 (order + oap/active only); implementation commit a69c1b1428dcda4c642009e6f98b3bb58a19b25e with exactly 3 paths. Secondary pane23 (credited in the commit) owns R1/R2 in concept-verification/foreign_detection.py and tests/test_foreign_detection.py: the hbs-slv stage builder now prefixes the configured bin directory to the EXECUTABLE ONLY - option tokens (-w, -1, -n, -b, -g, -p) and absolute data paths pass verbatim (real lt-proc treated a path-prefixed option token as a file - the reproduced 051-a defect); the generator stage carries the lt-proc generation flag ('lt-proc -g hbs-slv.autogen.bin'); and a new strict_exit mode of _run_bounded makes EVERY nonzero Apertium stage exit (including 1) the operational FOREIGN_TOOL_FAILED, while the Hunspell calls keep the 051-b dictionary-verdict exit tolerance; argv-without-shell, bounded stdout and the shared monotonic deadline are preserved. New ForeignApertiumStageTests assert the exact ten-stage argv sequence, sweep for path-prefixed option tokens, assert the generation flag, and fail-closed on stage exit 1 and 2 (23 focused foreign tests OK). Primary pane83 owns R3: oap/GENERATED-FILES.json refreshed for exactly the five stale entries - ARCHITECTURE.md, ARCHITECTURE-for-agents.md, INSTALL.md, oap/governance/DISTILLATION-MAP.md and oap/governance/MANIFEST.json - changing ONLY their bytes and SHA-256 (paths, classes and all other entries untouched), reproducing the four failed bootstrap acceptance methods (test_acceptance B09/B11/B12 and test_process_boundaries test_B11_scoped_backup_refresh_actual) and verifying all 180 inventory entries bind against the settled source bytes. Counter commit 34deb92abbac555191f5743eb784a23f55ad2fcb (exactly one file, one line): research/RESEARCH-STATE.md oap_reports_reviewed 127 to 128, paired with this report. No governance, architecture, compact projection, map, manifest, helper or workflow bytes changed; no documentation change (the INSTALL.md tool-invocation instructions remain accurate); no merge, no history rewrite.",
  "documentation": "No documentation change, as the order permits only directly necessary tool-invocation corrections: the INSTALL.md [foreign] section already documents the operator-provided tool and data resources at the correct level (the corrected argv shape is an internal invocation detail of the optional stage), and no other doc is directly affected. The order's inventory refresh touched only oap/GENERATED-FILES.json bytes and digests.",
  "criteria": "R1 PASSED: the configured bin directory prefixes the executable only (option tokens and absolute data paths verbatim), the autogen stage runs lt-proc with the generation flag, and every nonzero stage exit is an operational FOREIGN_TOOL_FAILED, asserted by the new focused tests against recorded launches (exact ten-stage sequence, no-path-prefixed-option-token sweep, exit 1 and exit 2 fail-closed) while the Hunspell exit tolerance, argv-without-shell execution, bounded stdout and the shared monotonic deadline are preserved. R2 PASSED: the focused stage argv and failure handling are asserted; the actual Hunspell and Apertium pipeline from the isolated packaged tools was run end-to-end (independently by secondary pane23 and the strategic pane) and the returned exact-span candidate includes the expected Slovenian option for one short synthetic line, with ordinary behavior covered by the 23 green focused foreign tests and the exact tool versions recorded; the scope is recorded as the real ten-stage hbs-slv chain for the ordinary path, with failure behavior fixture-asserted rather than exercised against a deliberately broken real stage. R3 PASSED: only the bytes and SHA-256 of the five named entries in oap/GENERATED-FILES.json were refreshed (paths, classes, protected inputs, bootstrap lock and workflow bytes preserved, original source bytes untouched); the four bootstrap acceptance methods that failed in run 49208674554 were reproduced failing on the stale inventory (SOURCE_GENERATION_DRIFT) and pass on the final bytes, and every one of the 180 inventory entries was verified to bind. R4 PASSED: primary pane83 owned the manifest repair and publication; secondary pane23 owned the scoped Apertium fix and evidence; exactly one report counter update (127 to 128) and one separate SELF report with literal parent; 051-a/051-b reports and CI pins preserved; remote verified then one exact response signal.",
  "negative_paths": "No other product behavior change, no CI behavior or pin change (051-a pins preserved byte-for-byte), no governance, architecture, compact projection, map, manifest, helper or workflow edit, no documentation change, no full local suite, no deployment, no live model or reviewer calls, no training, no system installation of the Apertium or Hunspell packages (rootless private extraction only). No new PR, no branch change, no merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions. No secrets, no private host paths, no raw corpus text or customer data in this report or any public file (the test word and its option are common public words used as the recorded integration case). All prior rounds, orders, reports and the immutable history remain byte-for-byte unchanged.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 051-c order bytes (digest-pinned in the command) and the actual final working tree at the counter commit 34deb92abbac555191f5743eb784a23f55ad2fcb: the helper compares every canonical identity against the trusted b89c979e3b06cb1f2e0214eca7db38ece2967901 git blobs, and since this round changes no governance bytes the canonical deltas are empty and proven through Git (allowed_changes remains exactly the four carried-forward authorized paths, all unchanged). Both whitespace bases ran at the literal a69c1b1428dcda4c642009e6f98b3bb58a19b25e commit and passed with exactly the six pinned incident paths. The configured statics and the touched-file ruff ran at the final bytes. The focused evidence is this pane's 181-plus-2-test run at the final bytes (183 tests, zero skips, pinned Pandoc) and the four named bootstrap acceptance methods at the final bytes (Ran 4 tests, OK), with the pre-fix failure reproduced first on the stale inventory (materialize SOURCE_GENERATION_DRIFT on ARCHITECTURE-for-agents.md; B12 asserting WRONG_TYPE but receiving SOURCE_GENERATION_DRIFT). The real-tool smoke is cited from the two independent private runs (secondary pane23 and the strategic pane) with recorded versions, not repeated in this pane. The inventory refresh was verified by direct byte/hash comparison of all 180 entries against the working tree, and the git diff of oap/GENERATED-FILES.json shows exactly the five entries changed.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the pinned Pandoc 3.7.0.2 for the pandoc-dependent focused runs via CONCEPT_PANDOC; python3.12 with PYTHONPATH=oap/tests from the repo root for the named bootstrap acceptance methods (the same module layout the OAP bootstrap workflow uses). Real-tool evidence used the system Hunspell 1.7.2 plus a rootless extraction of the Ubuntu Apertium 3.9.12, lttoolbox 3.8.2, hbs-slv 0.5.1 and hunspell-hr 25.2.3 packages into a private directory (no system install, shared libraries loaded from the extraction, private umask 077 with 0600 notes under workorders/grammar-051/, including secondary-apertium-wire.txt and apertium-wire-review.md). No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 3 in-scope paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file (the test word and its option are common public words used as the recorded integration case). Private coordination notes, tool extraction and logs remain under workorders/grammar-051/ at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the order's non-goals. The real-tool Apertium evidence covers the ordinary end-to-end path (the expected exact-span candidate with the Slovenian option); failure behavior is fixture-asserted (stage exit 1/2 fail-closed), not exercised against a deliberately broken real stage. No live model quality is claimed; the tool evidence is wire-level integration evidence only. The concept-verification tree remains outside the configured ruff and mypy scopes (pre-existing tree-naming constraint); the touched-file ruff was applied without broadening the configured scope.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. No deployment, no new permission or milestone claim in this round.",
  "scope": "051-c, AMEND_EXISTING_PR, PR #57 (open, non-draft), same branch oap/051-grammar-repair, base main at 6cc90d5fcc3c6ce986c50cd210e42c5624015408. The remote branch was at b89c979e3b06cb1f2e0214eca7db38ece2967901 at PR observation (state OPEN at 2026-12-14T04:28:53Z) and is advanced to this report's commit by the single push after this report. Forward commits: activation 290e0d9faa00fe90c0fb390518fbdb17b58d7c94 (2 paths), implementation a69c1b1428dcda4c642009e6f98b3bb58a19b25e (3 paths, secondary pane23 fix credited) and counter 34deb92abbac555191f5743eb784a23f55ad2fcb (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 34deb92abbac555191f5743eb784a23f55ad2fcb, followed by one push, REMOTE verification and one exact response OK. The 051-a and 051-b reports, their bytes and the CI pins are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
