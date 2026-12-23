# FINAL REPORT 053-a - Opt-in Markdown marking of repair spans

```oap-report
{
  "id": "053-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/053-a-markdown-marking.md",
  "order_sha256": "ffd33ee7c157ec41065dba742adeeaaf3afaf74baa075e812f2064a14a76ad3d",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "8fe9bcb66fddcb6bd52b00bb58f6c9e52adfa2e1e4ac6055dd5b72c805bb22e8",
    "ARCHITECTURE.md": "9729a7f5686e2e34bbb56c19ba10529ee9e7c42e79bb14ce0e1a834a578eeaed",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "920c9377d88c3c6203a6acd8dfe2ef3375b7abc6e2b33d6121621b2059d7a9b6",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 59,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/59",
  "pr_state": "open",
  "branch": "oap/053-markdown-marking",
  "base_sha": "25bab1fec935d8f87f2860add8fe356606135f53",
  "starting_remote_sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/053-a-markdown-marking.md --order-sha256 ffd33ee7c157ec41065dba742adeeaaf3afaf74baa075e812f2064a14a76ad3d --accepted-ref 25bab1fec935d8f87f2860add8fe356606135f53 --order-id 053-a",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: 'candidate review valid', structure valid, coding_bytes 41341, allowed_changes exactly the four order-authorized governance paths (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json). Every canonical identity was compared against the trusted 25bab1fec935d8f87f2860add8fe356606135f53 git blobs; the canonical deltas are limited to exactly those four paths (architecture revision 2.14, compact projection at 19,999 bytes within the 20,000-byte limit, map and manifest refresh, generated inventory), all proven through Git."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/ruff check concept-verification/markdown_marking.py concept-verification/demo_markdown_marking.py concept-verification/tests/test_markdown_marking.py; .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "All actual EXIT=0 at the final bytes (3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04): lock resolves 31 packages, ruff 'All checks passed!' on the configured repo scope and on the three new concept-verification files, mypy 'Success: no issues found in 14 source files'. Configured scopes unchanged and not broadened."
    },
    {
      "command": "From concept-verification with CONCEPT_PANDOC set to the qualified Pandoc 3.7.0.2 executable and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_review_policy test_repair_details test_markdown_marking test_chat_completion test_chat_completions_sse",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: 'Ran 238 tests, OK', zero failures, zero errors, zero skips, including the 28 new marking tests (20 unit plus 6 real-HTTP Responses and 2 real-HTTP Chat JSON/SSE) on top of the existing review policy, repair details and both chat suites."
    },
    {
      "command": "From concept-verification with the same CONCEPT_PANDOC and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_passthrough test_review_transport test_sse_prefix_streaming test_responses_contract",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: 'Ran 311 tests, OK', zero failures, zero errors, zero skips; the existing Responses transport and contract regressions are green at the final bytes. No full local suite."
    },
    {
      "command": "From concept-verification: ../.venv/bin/python -B demo_markdown_marking.py (offline, self-checking, R4)",
      "result": "PASSED",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: the local demonstration prints the exact expected Markdown and self-checks with no network - the JSON answer is delivered as 'To je ***tako*** zapisano.' with coordinate_basis pre_format_delivered and the accepted edit span (6,10), and the SSE stream carries the marked delta plus the terminal repair metadata. No remote deployment."
    },
    {
      "command": "Real gateway smoke",
      "result": "NOT RUN",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "No gateway smoke requirement exists in the 053-a scope; the real-HTTP listener tests and the offline demonstration cover both transports. No hosted LLM, no deployment."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Not run per the order's non-goals (no full new test suites); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The workflow candidate-review pins are the 053-a pins (order sha ffd33ee7c157ec41065dba742adeeaaf3afaf74baa075e812f2064a14a76ad3d, accepted ref 25bab1fec935d8f87f2860add8fe356606135f53, order-id 053-a) in both workflows. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-22T22:09:23Z",
  "report_written_at": "2026-12-22T22:21:29Z",
  "implementation": "New opt-in display marking of delivered repair spans, default off through the new [display] table shipped as mark_spans = false in repair-proxy.toml and defaulted for older TOMLs, parsed from the same policy snapshot as the review and protection tables with strict validation (unknown top-level sections rejected, and the allowed-section message now names the display table in both parsers). When enabled, a new pure module (concept-verification/markdown_marking.py) puts standard Markdown directly in the delivered assistant answer for stock Codex: italic for detection-only spans, bold for accepted edit spans, combined bold-italic on overlap, using the actual detector spans from before selection truncation with no extra detector or reviewer call. Marking runs on the pre-format delivered text as the coordinate basis: it merges adjacent same-style intervals, preserves every non-target byte, skips spans whose delimiter insertion is ambiguous at Markdown boundaries or abuts a different style that cannot be proven safe, and fails closed to the unmarked answer. The engine side: runtime_detection.py returns the pre-selection detection pool, the repair engine holds the pool and drains it exactly once per request (reset on begin and abort), proxy.py wires the display hook into all five transform and handler sites for Responses JSON, Responses SSE, chat JSON and chat SSE, and ChatSSEState.finish takes an optional display argument with the details attached once. repair_details.py documents the new fields and exposes the worst-case byte bound, which the hook re-checks and fails closed on. Forward commits: activation f129f1c0ed00299192aaa4be9e95e8fe43148e17 (order and oap/active), implementation ed80c6274bcbffd55987cf90b44545b119c71ee8 (22 paths, including the offline self-checking demo), counter 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04 (130 to 131, paired with this report). No merge, no history rewrite.",
  "documentation": "README.md: display-marking bullet (opt-in, default off, italic detections, bold edits, combined on overlap, pre-format coordinate basis, metadata field). INSTALL.md: new section on optional display marking of repaired spans with the [display] table and behavior. ARCHITECTURE.md revision 2.14: new section 13.2 (marking algorithm, coordinate basis, conservative skips, metadata contract) and revision record 18.16 citing the actual previous revision 2.13 9729a7f5686e2e34bbb56c19ba10529ee9e7c42e79bb14ce0e1a834a578eeaed. Compact projection at 19,999 bytes (within the 20,000-byte limit): A-DETAIL-01 carries the short pointer to the optional display.mark_spans and pre-format offsets, and the byte trims retain the A-FAIL-01 no-fabricated-terminal invariant as 'no fake end'; the header references the 2.14 root hash. Distillation map rows and manifest identities and coverage (including the UPDATED 053-a entries), generated inventory, and both workflow candidate-review pins refreshed to the 053-a pins with valid YAML.",
  "criteria": "R1 PASSED: the optional [display] table ships with mark_spans = false, defaults to off for older TOMLs, and validates strictly like the existing tables in both review and protection policy parsing; when true the normal HTTP entry points put standard Markdown in the delivered assistant answer using the actual detector spans including kept or not-reviewed ones before selection truncation, with no extra detector or reviewer call. R2 PASSED: the unformatted repaired answer and the original-offset proof stay distinct from display; marking uses exact original intervals and the accepted edit map across Unicode, length changes, overlap, no-edit and skipped elements; ambiguous delimiter insertions at Markdown boundaries, adjacent different-style abutments and unprovable cases skip the span or fail closed to the unmarked answer while non-target gaps keep their exact bytes; a style-only change is never recorded as a linguistic edit. R3 PASSED: shared finalization is reused on both inbound routes for JSON and SSE; visible formatting is added only after answer eligibility and repair have concluded; reasoning streaming, usage, IDs, capture, cancellation and unsupported bodies preserve current semantics (238 focused plus 311 regression tests green at the final bytes); the repair metadata carries the explicit coordinate_basis (pre_format_delivered) against the exact pre-format delivered text, marking happens only when the bounded metadata proof can accompany the answer, and the default-off wire shape and behavior are identical. R4 PASSED: focused existing-style tests cover config and default, detection without review, accepted edit and overlap, Unicode and protected text with fallback on real HTTP entry points (28 new tests), the offline self-checking demonstration prints the exact expected Markdown and exits 0 with no remote deployment, INSTALL and the current architecture plus projections document the switch, metadata and downstream Markdown history, and the governance edits are minimal with valid YAML on the existing CI pins. Acceptance: option false leaves the existing wire unchanged, option true styles the qualifying exact prose spans while preserving the semantic payload and early reasoning across the supported transports, the local stock Markdown rendering demonstration passes, and the required final-head CI is PENDING (root-owned) before development merge.",
  "negative_paths": "No Responses or Chat byte behavior change when the option is off (the default), no new route, protocol endpoint or client, no change to selection or thresholds, no extra reviewer call, no live deployment, no CI behavior change (both candidate pins rebound to this order with behavior unchanged), no new milestone gates. No merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions, no subagents or background codex exec. No secrets, no private host paths, no raw corpus text, target or replacement values, review prompt or output, customer data or credentials in this report or any public file. All prior orders, reports, the immutable history and untracked private data remain byte-for-byte preserved.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 053-a order bytes (digest-pinned in the command) and the actual final working tree at 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04: it compares every canonical identity against the trusted 25bab1fec935d8f87f2860add8fe356606135f53 git blobs, and the canonical deltas are exactly the four order-authorized governance paths, proven through Git. Both whitespace bases ran at the literal 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04 and passed with exactly the six pinned historical incident paths. The configured statics and the new-file ruff ran at the final bytes. The focused evidence is this pane's actual 238-test run at the final bytes (qualified Pandoc 3.7.0.2) plus the 311-test regression sweep on the same bytes, and the offline demonstration ran against the same bytes. Every check SHA is the literal final head 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04 and no check claims the publication head.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the qualified Pandoc 3.7.0.2 for the focused runs via CONCEPT_PANDOC, invoked from concept-verification with PYTHONPATH=.:tests and ../.venv/bin/python. Synthetic loopback fixtures only; the demonstration is offline. No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 22 in-scope paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file. Private coordination notes remain under the private workorders/markdown-marking-053 directory at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the order's non-goals; no gateway smoke was required by this order. No live model quality is claimed: all transport evidence is synthetic loopback and the demonstration is offline. The concept-verification tree remains outside the configured ruff and mypy scopes; the three new files pass ruff on their own scope. The display trial is off by default, and how a live client renders the marked Markdown is not measured in this round.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. The owner can trial the opt-in display locally by enabling the shipped [display] mark_spans switch. No deployment, no new permission or milestone claim in this round.",
  "scope": "053-a, CREATE_NEW_PR, PR #59 (open, non-draft), branch oap/053-markdown-marking, base main at 25bab1fec935d8f87f2860add8fe356606135f53. The remote branch was created by the pre-report push and was at 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04 at PR observation (state OPEN at 2026-12-22T22:09:23Z); the single push after this report advances it to this report's commit. Forward commits: activation f129f1c0ed00299192aaa4be9e95e8fe43148e17 (2 paths), implementation ed80c6274bcbffd55987cf90b44545b119c71ee8 (22 paths) and counter 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04 (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 3e87c0b47300abfbd6b25b18cd926ec2c0b2fc04, followed by one push, REMOTE verification and one exact response OK. All prior orders and reports are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
