# FINAL REPORT 051-b - Correct the optional Hunspell CLI integration

```oap-report
{
  "id": "051-b",
  "result": "COMPLETE",
  "order_path": "oap/orders/051-b-hunspell-wire.md",
  "order_sha256": "f08491479fb098c74e76551c8f07e636f5b883d944eaf11f2b997a9d0d14c928",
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
  "implementation_head": "58bb2815db01fa59796dce0c70363cf0fcb3b562",
  "publication_verified": false,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 57,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/57",
  "pr_state": "open",
  "branch": "oap/051-grammar-repair",
  "base_sha": "6cc90d5fcc3c6ce986c50cd210e42c5624015408",
  "starting_remote_sha": "50929620e67ec8c91f8c8ab09eae326aaadc4177",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/051-b-hunspell-wire.md --order-sha256 f08491479fb098c74e76551c8f07e636f5b883d944eaf11f2b997a9d0d14c928 --accepted-ref 50929620e67ec8c91f8c8ab09eae326aaadc4177 --order-id 051-b",
      "result": "PASSED",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 re-run at HEAD 58bb2815db01fa59796dce0c70363cf0fcb3b562 (the counter commit; the only delta from 94b768011c6356cbdda2f196d15c05b3b4eed087 is the single research/RESEARCH-STATE.md counter line and every in-scope byte is identical): 'candidate review valid', structure valid, allowed_changes exactly the four carried-forward authorized governance paths. No governance bytes changed in this round: every canonical identity is byte-identical to the trusted 50929620e67ec8c91f8c8ab09eae326aaadc4177 blobs (the inherited 051-a architecture 2.12 state), so the canonical deltas are empty by construction and proven through Git."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 94b768011c6356cbdda2f196d15c05b3b4eed087",
      "result": "PASSED",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 94b768011c6356cbdda2f196d15c05b3b4eed087: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 94b768011c6356cbdda2f196d15c05b3b4eed087",
      "result": "PASSED",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 94b768011c6356cbdda2f196d15c05b3b4eed087: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/mypy src tests/contract; .venv/bin/ruff check concept-verification/foreign_detection.py concept-verification/review_policy.py concept-verification/tests/test_foreign_detection.py",
      "result": "PASSED",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "All actual EXIT=0 at the final bytes (the working tree identical to 94b768011c6356cbdda2f196d15c05b3b4eed087): lock resolves 31 packages, ruff 'All checks passed!' on the configured repo scope and on the three touched concept-verification Python files, mypy 'Success: no issues found in 14 source files'. Configured repo scopes unchanged and not broadened."
    },
    {
      "command": "Focused suite at the final bytes from concept-verification with the pinned Pandoc via CONCEPT_PANDOC and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_foreign_detection test_review_policy test_owned_startup test_gams_integration",
      "result": "PASSED",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 on the final working-tree bytes (identical to 94b768011c6356cbdda2f196d15c05b3b4eed087): Ran 181 tests in 46.667s, OK, zero failures, zero errors, zero skips. Includes the 21-test foreign suite (15 prior deadline/budget/route tests plus 6 new: selector stem derivation, selector pair rejection, acceptance marker, negative verdicts, malformed fail-closed, startup incompatible-pair cases), the startup wiring, the owned-startup suite and the GaMS integration suite; the whole-scan cumulative deadline and disabled-by-default behavior stay green from 051-a."
    },
    {
      "command": "Real installed Hunspell 1.7.2 (/usr/bin/hunspell) marker and verdict smoke with the installed sl_SI pair and a synthetic hr pair, no live reviewer calls",
      "result": "PASSED",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Content-free marker protocol captured by the primary pane before the fix (byte-exact, exit 0): a single version-banner line, then exactly one verdict line - a lone '*' for a known word, '& word count pos: suggestions' for an unknown word with suggestions, '# word 0' for an unknown word without suggestions, trailing blank line; and the 051-a defect reproduced: a '.dic'-suffixed selector is rejected with exit 1. After the fix, secondary pane23's smoke (cited from the private note): selector derivation from the installed pair, a known word yields True, an unknown word yields False, a '.dic'-suffixed selector raises FOREIGN_TOOL_FAILED, and end-to-end foreign_word_options with the real subprocess returns the spelling-gate option. Recorded tool version: Hunspell 1.7.2."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Not duplicated locally per the order's non-goals (no full local suite); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "94b768011c6356cbdda2f196d15c05b3b4eed087",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The workflow candidate-review pins are the unchanged 051-a pins (order-bound to the 051-a order sha and accepted base 6cc90d5), preserved byte-for-byte per this order; the carried-forward 051-a candidate check passed locally on the final bytes. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-14T04:13:28Z",
  "report_written_at": "2026-12-14T04:17:32Z",
  "implementation": "Same-PR correction round on PR #57 (AMEND_EXISTING_PR), branch oap/051-grammar-repair, from the published and independently verified 051-a head 50929620e67ec8c91f8c8ab09eae326aaadc4177 (accepted main 6cc90d5fcc3c6ce986c50cd210e42c5624015408). Forward history exactly: activation commit 2c605a61dcdb8296aa98cec9fee4d6d998a4e099 (order + oap/active only); implementation commit 94b768011c6356cbdda2f196d15c05b3b4eed087 with exactly 4 paths (the scoped secondary pane23 fix, credited in the commit): (1) Hunspell selector - review_policy.py _validate_foreign_pair plus its hook in validate_foreign_selection refuse at startup, with a fixed content-free 'incompatible pair' label, any hr/sl pair whose .aff and .dic are not colocated under one common stem; foreign_detection.py _hunspell_selector derives the bare stem from the validated pair and fails closed (FOREIGN_TOOL_FAILED) if unprovable at runtime; foreign_word_options now passes the derived selectors to _hunspell_known, which runs 'hunspell -d stem -a' (Hunspell 1.7.x rejects a '.dic'-suffixed selector - the reproduced 051-a defect); (2) strict single-input analyze verdict - foreign_detection.py _parse_analyze_verdict accepts at most one version-banner line then EXACTLY ONE verdict: a lone '*' acceptance marker, or an '& word ...' / '# word 0' negative verdict whose echoed word matches the input; any malformed result (empty output, extra lines, other-word verdict, banner-only) is the existing FOREIGN_TOOL_FAILED auxiliary failure, unchanged from the 051-a fail-closed behavior; (3) tests/test_foreign_detection.py fixtures now model the real CLI protocol (21 tests, 6 new); (4) INSTALL.md documents the colocated common-stem pair requirement for the [foreign] keys. Counter commit 58bb2815db01fa59796dce0c70363cf0fcb3b562 (exactly one file, one line): research/RESEARCH-STATE.md oap_reports_reviewed 126 to 127, paired with this report. No governance bytes changed (the inherited 051-a authorization is carried forward byte-for-byte at the pinned PR head), no CI pin changes, no architecture or compact projection changes, no Apertium argv change (a narrow same-PR follow-up round is being arranged by the owner), no merge, no history rewrite.",
  "documentation": "INSTALL.md only, as directly affected: the four dictionary path rows now reference the colocated common-stem pair requirement, and a new short paragraph states that each language pair must be colocated under one common stem - the affix file of one language next to its dictionary file in the same directory (for example sl_SI.aff next to sl_SI.dic) - that this is a hard startup requirement because the real Hunspell dictionary selector is exactly that bare stem and Hunspell 1.7.x rejects a '.dic'-suffixed selector, and that an incompatible pair (different stem, different directory or a missing extension) fails startup clearly like a missing resource. No other operator docs, architecture or compact projections changed (the order authorizes no new governance edits; 051-a's 2.12 projections remain byte-for-byte).",
  "criteria": "R1 PASSED: the actual Hunspell stem selector is derived from the validated operator pair - colocated '.aff'/'.dic' under one directory is a hard startup requirement (fixed content-free 'incompatible pair' refusal, no path echoed) and the runtime selector is the bare stem (an unprovable pair fails closed); the single-input analyze-mode acceptance marker (lone '*') and negative verdicts ('& word ...' with suggestions, '# word 0' without) are parsed strictly with the echoed word required to match, and malformed results plus tool failure keep the existing fail-closed FOREIGN_TOOL_FAILED behavior. Verified against the real installed Hunspell 1.7.2 (byte-exact marker capture, '.dic' selector rejection exit 1, post-fix known/unknown verdicts and end-to-end foreign_word_options with the real subprocess). R2 PASSED: the whole-scan cumulative deadline (051-a R5 tests green inside the 181-test run), exact-span checks, optional disabled-by-default behavior and configured tools are unchanged; the focused fixtures model the real CLI protocol; known and unknown words verified through installed Hunspell with the approved local sl_SI dictionary plus a synthetic hr pair; the exact marker observations are retained as content-free evidence (marker shapes and exit codes, no raw corpus text). R3 PASSED: primary pane83 owned publication; secondary pane23 owned the scoped fix and tests and reported evidence (private notes secondary-hunspell-wire.txt and hunspell-independent-051b.txt); exactly one report counter update (126 to 127) and one separate SELF report with literal parent; 051-a bytes, report and CI pins preserved; remote verified then one exact response signal. Apertium verification scope, reported accurately: the Apertium hbs-slv stage is UNTOUCHED in this round and no Apertium success is claimed; real-tool verification (private strategy evidence, Apertium 3.9.12 / lttoolbox 3.8.2 / hbs-slv 0.5.1 extracted privately) showed the 051-a Apertium argv defect (lt-proc launched with the bin dir prefixed to the -w flag, and generation mode -g not enabled on the autogen stage) - a real-pipeline diagnostic yielded the documented test word translation only with both changes; the narrow same-PR correction for that defect is a separately arranged follow-up round.",
  "negative_paths": "No Apertium argv change (deferred to the separately arranged same-PR follow-up), no other product behavior change, no CI behavior or pin change (051-a pins preserved byte-for-byte), no governance, architecture, compact projection, map or manifest edit, no full local suite, no deployment, no live model or reviewer calls, no training. No new PR, no branch change, no merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions. No secrets, no private host paths, no raw corpus text or customer data in this report or any public file. All 051-a artifacts, orders, reports and the immutable history remain byte-for-byte unchanged.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 051-b order bytes (digest-pinned in the command) and the actual final working tree at the counter commit 58bb2815db01fa59796dce0c70363cf0fcb3b562: the helper compares every canonical identity against the trusted 50929620e67ec8c91f8c8ab09eae326aaadc4177 git blobs, and since this round changes no governance bytes the canonical deltas are empty and proven through Git (allowed_changes remains exactly the four carried-forward authorized paths, all unchanged). Both whitespace bases ran at the literal 94b768011c6356cbdda2f196d15c05b3b4eed087 commit and passed with exactly the six pinned incident paths. The configured statics and the touched-file ruff ran at the final bytes. The focused evidence is this pane's 181-test run at the final bytes (zero skips, pinned Pandoc). The real-CLI marker protocol was captured byte-exact by the primary pane directly on the installed Hunspell 1.7.2 before the fix (content-free: banner shape, lone '*' verdict, '& word ...' and '# word 0' verdicts, trailing blank line, exit 0; '.dic'-suffixed selector rejected exit 1), and the post-fix real smoke is cited from secondary pane23 (private note): selector derivation, known True, unknown False, '.dic' suffix FOREIGN_TOOL_FAILED, end-to-end foreign_word_options with the real subprocess, tool version recorded. The Apertium boundary is reported as evidence, not success: the defect observation is private strategy verification, and the 051-b tree leaves the Apertium stage untouched.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the pinned Pandoc 3.7.0.2 for the pandoc-dependent focused runs via CONCEPT_PANDOC. Real-tool evidence used the installed system Hunspell 1.7.2 (/usr/bin/hunspell) with the installed /usr/share/hunspell sl_SI and en_US pairs plus a synthetic hr aff/dic pair built in /tmp by the secondary pane (no customer data). The Apertium verification (defect observation only) used privately extracted Apertium 3.9.12, lttoolbox 3.8.2 and hbs-slv 0.5.1 packages - no system install, no change in this round. Private umask 077 with 0600 coordination notes under workorders/grammar-051/ (interface-051b.md, secondary-hunspell-wire.txt, hunspell-independent-051b.txt, apertium-wire-review.md, apertium-051c-scope.md). No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 4 in-scope paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file (dictionary and test words are common public words used as synthetic fixtures; marker observations are content-free shapes). Private coordination notes and logs remain under workorders/grammar-051/ at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the order's non-goals. No Apertium success is claimed: the Apertium stage is untouched in this round, its fixture-level coverage is unchanged, and the real-pipeline defect (argv flag prefix and missing generation mode) is recorded as verification evidence for the separately arranged follow-up correction. No live model quality is claimed; the real-Hunspell verdicts are tool-level wire evidence only. The concept-verification tree remains outside the configured ruff and mypy scopes (pre-existing tree-naming constraint); the touched-file ruff was applied without broadening the configured scope.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh; the owner is arranging the narrow same-PR Apertium follow-up round. No deployment, no new permission or milestone claim in this round.",
  "scope": "051-b, AMEND_EXISTING_PR, PR #57 (open, non-draft), same branch oap/051-grammar-repair, base main at 6cc90d5fcc3c6ce986c50cd210e42c5624015408. The remote branch was at 50929620e67ec8c91f8c8ab09eae326aaadc4177 at PR observation (state OPEN at 2026-12-14T04:13:28Z) and is advanced to this report's commit by the single push after this report. Forward commits: activation 2c605a61dcdb8296aa98cec9fee4d6d998a4e099 (2 paths), implementation 94b768011c6356cbdda2f196d15c05b3b4eed087 (4 paths, secondary pane23 fix credited) and counter 58bb2815db01fa59796dce0c70363cf0fcb3b562 (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 58bb2815db01fa59796dce0c70363cf0fcb3b562, followed by one push, REMOTE verification and one exact response OK. The 051-a report, its bytes and the CI pins are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
