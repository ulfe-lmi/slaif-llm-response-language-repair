# FINAL REPORT 047-a — Load the reviewer instruction from a shipped or operator-selected external file

```oap-report
{
  "id": "047-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/047-a-external-reviewer-prompt.md",
  "order_sha256": "a24171cd3d186b43141e70d2ddb7bf49c83a0764ab25c6656c4c7b061ec3c5d8",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "03233fb2561334b0a716c6b6118efd975576244ff267fa6c2f29f0c11e5511e9",
    "ARCHITECTURE.md": "3e88843fa36a76f04cac8e82795b100a2eeb9ce9cc78dfdb1c881ad1022fd79c",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "a472455620d4174af237dd3726e3114d7cdce054ec029645af6961bac1aee069",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 53,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/53",
  "pr_state": "open",
  "branch": "oap/047-external-reviewer-prompt",
  "base_sha": "2a66ccdda776e7c4006826f7f23ad8e741620602",
  "starting_remote_sha": "2a66ccdda776e7c4006826f7f23ad8e741620602",
  "no_merge": true,
  "checks": [
    {
      "command": "cd concept-verification && CONCEPT_PANDOC=/usr/bin/pandoc ../.venv/bin/python -m unittest -v tests.test_review_policy",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Primary focused run: 60/60 OK, ACTUAL_EXIT=0 (primary-focused-review-policy.log). Includes the new PromptFileTests (13 cases: omitted-key shipped default, external absolute, relative-vs-TOML-dir with chdir, missing/nonregular/invalid-UTF8/blank/oversized explicit and omitted-key configured-bound refusals, wrong-type, immutable snapshot, default-missing refusal, no baked-in literal) and the extended RealEntrypointWiringTests (missing prompt file refuses startup before bind; prompt_file survives the real main() dataclasses.replace channel)."
    },
    {
      "command": "cd concept-verification && CONCEPT_PANDOC=/usr/bin/pandoc ../.venv/bin/python -m unittest -v tests.test_review_batch.BuildPromptTests tests.test_review_batch.TransportTests",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Primary focused run: 16/16 OK, ACTUAL_EXIT=0 (primary-focused-batch-prompt-transport.log). New BuildPromptTests.test_prompt_uses_policy_instruction_snapshot, BuildPromptTests.test_no_baked_in_instruction_literal_in_active_code and TransportTests.test_external_prompt_file_reaches_actual_request_body (external file -> real ResponsesReviewer -> actual request body == build_prompt(targets, policy)) pass; the pre-existing benign BrokenPipeError artifact in the timeout test remains a passing test."
    },
    {
      "command": "cd concept-verification && CONCEPT_PANDOC=/usr/bin/pandoc ../.venv/bin/python -m unittest -v tests.test_post_llm_verification",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Primary focused run of the existing 046-a verification-option module: 28/28 OK, ACTUAL_EXIT=0 (primary-focused-post-llm-guards.log); the affected PolicyFieldTests true/false guards pass unchanged, preserving the default-true corpus-acceptance behavior and the false-mode stage-skip proof. A pre-existing SyntaxWarning from importing test_responses_contract.py appears in the output; the run result is OK."
    },
    {
      "command": "Secondary independent read-only focused run: cd concept-verification && CONCEPT_PANDOC=/usr/bin/pandoc ../.venv/bin/python -m unittest -v tests.test_review_policy tests.test_review_batch.BuildPromptTests tests.test_review_batch.TransportTests",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Secondary pane %23 (read-only): 76 tests, 10.442s, EXIT=0 (047a-focused-policy-batch.log), verdict CLEAR in secondary-focused-clear.md, including the five WIP loader corrections probe-verified (helper ordering, omitted-key configured bound, content-free refusal details, fresh-import missing-file refusal, UTF-8 *4+2 boundary) and the real-wire external-prompt integration; the six product/test SHA-256 bindings in that artifact are verified identical at I_a."
    },
    {
      "command": ".venv/bin/ruff check src scripts tests",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "RC=0, 'All checks passed!' (primary-r4-static.log). Run on the worktree before I_a was cut; the commit was made immediately after with no intervening edit, so the checked bytes equal I_a."
    },
    {
      "command": ".venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "RC=0, strict, 14 source files, no issues (primary-r4-static.log); worktree byte-identical to I_a at run time."
    },
    {
      "command": "uv lock --check",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "RC=0 (primary-r4-static.log); uv.lock unchanged in this round (worktree byte-identical to I_a at run time)."
    },
    {
      "command": "python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/047-a-external-reviewer-prompt.md --order-sha256 a24171cd3d186b43141e70d2ddb7bf49c83a0764ab25c6656c4c7b061ec3c5d8 --accepted-ref 2a66ccdda776e7c4006826f7f23ad8e741620602 --order-id 047-a",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Primary run, RC=0 (primary-candidate-review.log): governance structure valid, coding_bytes 41338, allowed_changes exactly the four Governance bullet paths (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json). Run on the worktree immediately before I_a with no intervening edit, so the checked bytes equal I_a."
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Run at literal I_a, actual EXIT=0; only the six pre-existing pinned incident paths (primary-whitespace-2832.log)."
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "result": "PASSED",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Run at literal I_a, actual EXIT=0; only the six pre-existing pinned incident paths (primary-whitespace-82ea.log)."
    },
    {
      "command": "Full local 13-command baseline and cleanup",
      "result": "NOT RUN",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Not duplicated locally per the order's acceptance design (A4) and the owner's bounded-PR constraint; it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history; full 13-command baseline and cleanup)",
      "result": "PENDING",
      "sha": "ce1fb6e6fc1ce616739d9b37685ec52af7029090",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the existing final-head CI and the authorized development merge. Both workflow candidate-review steps at I_a are bound to the exact 047-a bytes (a24171cd...) and that check passed locally. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-11-30T14:58:15Z",
  "report_written_at": "2026-11-30T15:00:57Z",
  "implementation": "One coherent implementation commit I_a ce1fb6e6fc1ce616739d9b37685ec52af7029090 on branch oap/047-external-reviewer-prompt (parent: 047-a activation 0e0a3cab559f873c01f5022e90a28abf20988d10, oap/active -> 047-a + order file), pushed to the newly created PR #53 (CREATE_NEW_PR; main was at the trusted accepted N 2a66ccd... at round start and remains there). Product: the active BATCH_INSTRUCTION literal is deleted from concept-verification/batch_review.py; build_prompt now uses the policy's immutable instruction snapshot (policy.prompt_text + \"\\n\" + unchanged batch-v1 compact JSON framing). concept-verification/reviewer-prompt.txt is the new shipped default file (accepted 1,055-character wording, SHA-256 c0936dfd0c8cb8cecb567e080cc8beb6145d342351c9384b1efb8564d2f94211, plus one documented terminal line feed). concept-verification/review_policy.py gains the optional [review] prompt_file selector (appended default field, 10-positional construction unchanged), startup load with a bound derived from the configured max_prompt_codepoints enforced for both omitted and explicit selections, absolute/relative-to-selected-TOML-dir resolution, one-terminal-LF trim convention, fixed content-free refusals (missing/unreadable/nonregular/invalid-UTF-8/blank/oversized, including the shipped default itself), and no literal fallback; the SAME policy instance still reaches the repair engine and the reviewer (qwen_client.py/proxy.py untouched). concept-verification/repair-proxy.toml carries a comment-only prompt_file documentation block (key intentionally unset; same 10 keys/values). Tests: tests/test_review_policy.py (+PromptFileTests, extended ShippedFileTests/RealEntrypointWiringTests) and tests/test_review_batch.py (+BuildPromptTests/TransportTests snapshot, no-literal and real-wire external-file cases); existing assertions preserved. Normal round metadata: both workflow candidate-review steps rebound to 047-a (order sha a24171cd..., accepted-ref 2a66ccd..., order-id 047-a); research/RESEARCH-STATE.md oap_reports_reviewed 117 -> 118 paired with this report (119 physical, 007-o exclusion; registry_entries 42 and frozen_report_history_incidents 2 unchanged).",
  "documentation": "INSTALL.md: new prompt_file row in the [review] field table plus a 'Reviewer instruction file' subsection (key, shipped file, external/relative examples, restart requirement, fixed refusals, machine protection mandatory). concept-verification/README.md: review_policy bullet extended with reviewer-prompt.txt/prompt_file semantics. QUICKSTART.md: the stale literal 'ten settings' count corrected to 'review settings' (one line, no redesign). Architecture 2.7 -> 2.8 authorized by the order: ARCHITECTURE.md header table (Revision 2.8 2026-11-30, prior 2.7 3e88843f..., authorized base 2a66ccd...), opening revision paragraph replaced with the 2.8 delta, section 10 policy paragraph updated to eleven operator [review] keys with a new paragraph for the eleventh prompt_file key, and a concise 18.10 record appended; historical 18.1-18.9 bytes preserved exactly. ARCHITECTURE-for-agents.md: header line now ARCHITECTURE 2.8 2417f1880fb8c59323a16f6fbdd95e55674e750b77fa556771be8619e264e488 / Order047-a;history:root section18.10., and A-CONFIG-01 re-stated with the exact strategy-supplied 768-byte clause (all prior obligations preserved, file contract added); total 19,996 bytes, within the 20,000 cap. DISTILLATION-MAP.md: identity line 2.8/047-a and the A-CONFIG-01 row (status UPDATED 047-a, appended update note). MANIFEST.json: the three canonical identities plus the A-CONFIG-01 coverage obligation/comparison, coding_bytes 41,338 (unchanged) and strategic_core_bytes 183,014 (182,546 + 468 ARCH delta, same delta convention as 046). CONTEXT-BUDGET.md: compact line and total re-measured, values unchanged (19,996 / 41,338). GENERATED-FILES.json: fingerprints refreshed for the already-listed changed files (INSTALL.md, QUICKSTART.md, ARCHITECTURE.md, ARCHITECTURE-for-agents.md, DISTILLATION-MAP.md, MANIFEST.json, CONTEXT-BUDGET.md); the 180-record inventory membership and classes are unchanged, no product entries added.",
  "criteria": "A1 PASSED: the default reviewer prompt is the shipped file (reviewer-prompt.txt, accepted 1,055-character wording + documented terminal LF) and the external selection reaches the actual request unchanged in intent (TransportTests.test_external_prompt_file_reaches_actual_request_body records the real ResponsesReviewer request body == build_prompt(targets, policy)); no active baked-in instruction or fallback remains (test_no_baked_in_instruction_literal_in_active_code, zero BATCH_INSTRUCTION references in active code). A2 PASSED: the startup snapshot, path resolution (absolute honored, relative against the selected TOML directory, omitted key keeps the shipped file including older TOMLs), immutable-snapshot and fixed startup refusals (missing, default-missing, wrong type, invalid UTF-8, blank, oversized/nonregular) are proven by bounded focused checks before listener/reviewer/model work; old configs/defaults and every machine safeguard (batch-v1 framing, strict parser/schema, spans, protection, all configured limits) are preserved and unchanged. A3 PASSED: operator docs, source identities (four canonical/projection paths synchronized, CONTEXT-BUDGET re-measured, GFI fingerprints only), old records and local preservation are valid, and the one new PR #53 was created with this report as the sole-path SELF; publication_verified false and no future publication claimed. A4 PENDING: the existing four final-head checks and the actual 13 baseline commands + cleanup are not observed at this head; no local duplication, no new gate, no merge claim.",
  "negative_paths": "No changed reviewer wording (accepted 1,055-character bytes verbatim), no changed defaults (targets_per_call 1, post_llm_verification true, effort low and every other [review] value untouched), no response schema/IDs/context-layout change, no main-generation instruction, detector/selection/batch or timeout/network/auth change, no new test suite or full local run, no new gate or CI behavior change (only the two existing candidate-review order bindings), no hot reload, templating or code execution, no fallback, no live model call, no deployment, no history rewrite, no reset/stash/clean/amend/force, no new agent or process. The frozen historical research prompt helpers (qwen_client.prompt(), research/curated) are byte-untouched, and all issued orders/reports prior to this round remain immutable.",
  "boundary_fidelity": "No fakes inside the loader/prompt boundary: the external-prompt wire test uses a real load_review_policy over an external TOML, a real ResponsesReviewer and the real review_batch transport against a fake external HTTP peer outside the boundary, and the recorded request body matches build_prompt byte-for-byte; the entrypoint wiring tests exercise the actual proxy.main() constructor channel (including dataclasses.replace) with real local binds and pre-bind refusals. The shipped default file bytes equal the accepted instruction plus one documented terminal LF, and the six product/test SHA-256 bindings recorded by the secondary at its run are identical at I_a (source binding verified).",
  "setup": "Qualified Python 3.12.15 (.venv) and pinned Pandoc 3.7.0.2 via CONCEPT_PANDOC=/usr/bin/pandoc; focused runs and configured checks (ruff src scripts tests, strict mypy src tests/contract, uv lock --check, order-bound candidate-review, both whitespace bases) each retain complete private output and the actual process return code (umask 077, 0600 logs under workorders/external-review-prompt-047/). No new setup, dependency, service, port, network, auth, model or profile change.",
  "privacy": "Preserved the 5152 untracked files (NUL-list SHA256 73fe9ef2757fee5c06ff9cf6ec04a733de7688bb4ce0158521e10b8f), ignored unread key.txt 0600 (never staged, printed or read), and all branches, worktrees, issued orders/reports and private histories; the commit stages exactly the 17 intended paths plus the new shipped prompt file. No raw owner text, target/replacement, review prompt/output, customer data or credentials in this report or any public file. Private receipts/logs remain under workorders/external-review-prompt-047/ at 0700/0600 (primary-focused-review-policy.log, primary-focused-batch-prompt-transport.log, primary-focused-post-llm-guards.log, 047a-focused-policy-batch.log, secondary-focused-clear.md, primary-r4-static.log, primary-candidate-review.log, primary-whitespace-2832.log, primary-whitespace-82ea.log, 047a-source-hashes-before/after.txt, strategic-A-CONFIG-01.txt, strategic-architecture-wording.md).",
  "limits": "Honest limits: no full local suite was run (the 13-command baseline is NOT RUN; it runs in final-head CI), and final-head CI is PENDING and not observed at this head - no future pass is claimed. The primary ruff/mypy/uv/candidate-review runs happened on the worktree immediately before I_a was cut with no intervening edit (byte-identical), while both whitespace runs executed at literal I_a. The owner-directed bounded-PR constraint was honored: no wording improvement, no hot reload, no broad refactor, no module-suite repetition beyond the order's assigned focused set.",
  "human_gates": "Decision NONE; no CRITICAL append. Strategy/root owns the final-head CI observation, the authorized development merge after all four existing final-head checks and the actual 13 baseline commands + cleanup PASS, the local FF and the private accepted-view refresh; no deployment, new permission or milestone claim in this round.",
  "scope": "047-a, CREATE_NEW_PR, one new PR #53 on oap/047-external-reviewer-prompt, parent the 047-a activation. Non-report implementation commit I_a ce1fb6e6fc1ce616739d9b37685ec52af7029090 committed and pushed (17 modified paths + new concept-verification/reviewer-prompt.txt); this COMPLETE report is the sole-path SELF with literal implementation parent ce1fb6e6fc1ce616739d9b37685ec52af7029090. No new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process. A4/final CI PENDING until actually observed at the final head."
}
```
