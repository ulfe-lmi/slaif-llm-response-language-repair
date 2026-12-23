# FINAL REPORT 053-b - Request-scoped runtime trigger for Markdown marking

```oap-report
{
  "id": "053-b",
  "result": "COMPLETE",
  "order_path": "oap/orders/053-b-markdown-runtime-trigger.md",
  "order_sha256": "459a2f8bff808fdc768503c46f3f8f854f72e936e7e239cfe67aa70959c9dea6",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "8ead7bfdb23823208eda1d806c2b1856e908c54e7c0d32a5e0a8915d8f62e1d6",
    "ARCHITECTURE.md": "fa37861783a49d64b4c83b9c3a91a1b1f200cc690c782c0efef64de76acf69d2",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "acc3ecdb1cd63a275e8c7599d1ae5b64ba3d63c5a55c981ffa7ea4559772a6ed",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "4c80ba4e0915b556d84af5cdef72088b3dca9f5d",
  "publication_verified": false,
  "pr_mode": "AMEND_EXISTING_PR",
  "pr": 59,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/59",
  "pr_state": "open",
  "branch": "oap/053-markdown-marking",
  "base_sha": "25bab1fec935d8f87f2860add8fe356606135f53",
  "starting_remote_sha": "828986741009da17c22b2c2e396fbc66dc075328",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/053-b-markdown-runtime-trigger.md --order-sha256 459a2f8bff808fdc768503c46f3f8f854f72e936e7e239cfe67aa70959c9dea6 --accepted-ref 828986741009da17c22b2c2e396fbc66dc075328 --order-id 053-b",
      "result": "PASSED",
      "sha": "02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 02a1b42550a4b267189224e1f8c5f0d858f158ce: 'candidate review valid', structure valid, coding_bytes 41324, allowed_changes exactly the four order-authorized governance paths (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json). Every canonical identity was compared against the trusted 828986741009da17c22b2c2e396fbc66dc075328 git blobs; the canonical deltas are limited to exactly those four paths (architecture revision 2.15, compact projection at 19,982 bytes within the 20,000-byte limit, map and manifest refresh, generated inventory), all proven through Git."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "result": "PASSED",
      "sha": "02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 02a1b42550a4b267189224e1f8c5f0d858f158ce: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "result": "PASSED",
      "sha": "02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 02a1b42550a4b267189224e1f8c5f0d858f158ce: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/ruff check concept-verification/markdown_trigger.py concept-verification/proxy.py concept-verification/review_policy.py concept-verification/tests/test_markdown_marking.py concept-verification/tests/test_scaled_review_integration.py; .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "4c80ba4e0915b556d84af5cdef72088b3dca9f5d",
      "publication_head_claim": false,
      "note": "All actual at the final bytes (4c80ba4e0915b556d84af5cdef72088b3dca9f5d): lock resolves 31 packages, ruff 'All checks passed!' on the configured repo scope, mypy 'Success: no issues found in 14 source files'. The ruff pass over the five changed concept-verification Python files reports only the five pre-existing findings in tests/test_scaled_review_integration.py (I001 x3, UP035, F811), which already exist at the 7b467d82acd623cd89ad2a54fd949c5b892c2682 authorization commit, so this round adds no new lint. Configured scopes unchanged and not broadened."
    },
    {
      "command": "From concept-verification with CONCEPT_PANDOC set to the qualified Pandoc 3.7.0.2 executable and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_review_policy test_repair_details test_markdown_marking test_chat_completion test_chat_completions_sse",
      "result": "PASSED",
      "sha": "02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at 02a1b42550a4b267189224e1f8c5f0d858f158ce: 'Ran 245 tests, OK', zero failures, zero errors, zero skips - including the seven new runtime-trigger ingress tests (six ingress tests plus one real-HTTP Chat SSE passthrough) contributed by the secondary pane, on top of the existing review policy, repair details, marking and both chat suites."
    },
    {
      "command": "From concept-verification with the same CONCEPT_PANDOC and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_composed_validation test_review_batch test_runtime_acceptance test_markdown_marking",
      "result": "PASSED",
      "sha": "02a1b42550a4b267189224e1f8c5f0d858f158ce",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at 02a1b42550a4b267189224e1f8c5f0d858f158ce: 'Ran 253 tests, OK', zero failures, zero errors, zero skips. These are exactly the modules where the 053-a final-head CI run 51185319528 failed seven full-pytest tests on the unconditional selection_pool keyword argument; they are green at the 053-b bytes, which add that keyword to detect() only when self.display_mark_spans or self.display_runtime_enabled."
    },
    {
      "command": "From concept-verification with the same CONCEPT_PANDOC and PYTHONPATH=.:tests: ../.venv/bin/python -B -m unittest test_passthrough test_review_transport test_sse_prefix_streaming test_responses_contract",
      "result": "PASSED",
      "sha": "4c80ba4e0915b556d84af5cdef72088b3dca9f5d",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at the final head 4c80ba4e0915b556d84af5cdef72088b3dca9f5d: 'Ran 311 tests', OK, zero failures, zero errors, zero skips (one loopback-fixture socket teardown stderr artifact does not affect the suite result); the existing Responses transport, review transport, SSE prefix streaming and contract regressions are green at the final bytes. No full local suite."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "4c80ba4e0915b556d84af5cdef72088b3dca9f5d",
      "publication_head_claim": false,
      "note": "Not run per the order's non-goals (no full new test suites); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "4c80ba4e0915b556d84af5cdef72088b3dca9f5d",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. The 053-a final-head CI run 51185319528 FAILED seven full-pytest tests because RepairEngine passed the new selection_pool keyword argument to the old detect() call shape unconditionally; the 053-b implementation commit fixes that with the conditional keyword argument and the targeted rerun is green (see the 253-test entry). CI reruns at the published head; no future pass is claimed. The workflow candidate-review pins are the 053-b pins (order sha 459a2f8bff808fdc768503c46f3f8f854f72e936e7e239cfe67aa70959c9dea6, accepted ref 828986741009da17c22b2c2e396fbc66dc075328, order-id 053-b) in both workflows, behavior unchanged."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-22T22:09:23Z",
  "report_written_at": "2026-12-22T23:20:20Z",
  "implementation": "Request-scoped runtime trigger for the 053-a Markdown marking, default off, on the same PR. R1 config (review_policy.py): the [display] table gains the exact boolean allow_markdown_runtime (default false) and markdown_runtime_token (nonempty, single line, no CR or LF, no surrounding whitespace whenever present; enabled without a token refuses) with content-free validation labels, and omitted values stay compatible for older TOMLs. R2 ingress (new pure module concept-verification/markdown_trigger.py plus proxy.py): only the latest user text message is scanned, on eligible plain user text requests (Responses string, message and text parts; Chat Completions text parts), and only a line that equals the token exactly triggers (surrounding whitespace, quoted lines, fenced blocks, quoted-paragraph lazy continuations and token substrings never trigger); on match exactly that line plus one adjacent terminator is removed before upstream forwarding, the framing is rebuilt for the changed body, and the rest of the text, the message fields and the order are preserved byte for byte; bodies that do not strict-parse forward the original bytes; the whole classification is gated on the single startup-config read so the default-off path does zero parse work, and a matched trigger activates display for that request even with mark_spans false. R3 state: the runtime decision is handler-local (self._runtime_display reset at the top of do_POST and _relay) so it cannot persist across requests, concurrency, retries or cancellation; the engine keeps only the immutable startup config (display_runtime_enabled, display_runtime_token), and _display_hook_for(engine, runtime_display=False) combines the two switches at all five transform and handler sites, covering both buffered and streamed responses. CI fix: the 053-a final-head CI run 51185319528 failed seven full-pytest tests because RepairEngine passed the new selection_pool keyword argument to detect() unconditionally; it is now added to the detect kwargs only when self.display_mark_spans or self.display_runtime_enabled, with the detection-spans tuple collected only when a pool exists, so the default-off detect call shape stays exactly the historical one. Secondary pane %23 contributed the focused ingress tests (six RuntimeTriggerIngressTests plus one ChatRuntimeTriggerStreamTests) and the display_runtime_token keyword argument on the _Harness in tests/test_scaled_review_integration.py (None omits the engine keywords, leaving every existing test unchanged). repair-proxy.toml ships mark_spans = false, allow_markdown_runtime = false and a commented example markdown_runtime_token = MA77RK66DO55WN with its comment block. Forward commits: activation 7b467d82acd623cd89ad2a54fd949c5b892c2682 (order and oap/active), implementation 02a1b42550a4b267189224e1f8c5f0d858f158ce (15 paths), counter 4c80ba4e0915b556d84af5cdef72088b3dca9f5d (131 to 132, paired with this report). No merge, no history rewrite.",
  "documentation": "README.md: runtime-trigger bullet under the display marking bullet. INSTALL.md: the [display] three-key table, a runtime-trigger subsection with the precedence (a token line in the latest user message activates display for that single request even with mark_spans false, latest message only, exact line match) and a copyable stock Codex trial prompt: 'Dobesedno ponovi samo ta stavek: To je presenetliv zapisano, to je presenetliv zapisano.' followed by a blank line and the example token. ARCHITECTURE.md revision 2.15: the [display] three-key paragraph and the runtime-trigger paragraph in section 13.2 (exact line match, removal before forwarding, request-lifetime state, OR-semantics with the permanent switch) and revision record 18.17 citing the actual previous revision 2.14 fa37861783a49d64b4c83b9c3a91a1b1f200cc690c782c0efef64de76acf69d2. Compact projection at 19,982 bytes (within the 20,000-byte limit): A-DETAIL-01 carries the 99-byte pointer 'Optional [display] Markdown incl.request token defaults off;marked offsets are pre-format (§13.2).', the header references the 2.15 root hash c3b093b1affd64399fdc7343b8cff631f79cd0b512523c2f8043f84a49d2ac95, and the A-FAIL-01 no-fabricated-terminal invariant ('no fake end') is retained. Distillation map rows and manifest identities and coverage (including the UPDATED 053-b entries), generated inventory, and both workflow candidate-review pins refreshed to the 053-b pins with valid YAML.",
  "criteria": "R1 PASSED: the exact boolean [display].allow_markdown_runtime ships default false and [display].markdown_runtime_token is a configurable nonempty single-line token when enabled; omitted values remain compatible; the shipped TOML documents MA77RK66DO55WN as an example, and both keys validate strictly in both review and protection policy parsing with content-free labels. R2 PASSED: on eligible plain user text requests only, the token is matched exactly on an unquoted line of the latest user message across the supported Responses string, message and text parts and the Chat Completions text parts; on match only that line is removed before upstream forwarding (the listener tests record the upstream payload and show the token absent), the rest of the text, the message fields and the order are preserved, the byte framing is rebuilt for the changed body, and unmatched input sends the original bytes; older messages, developer, system and tool content, quoted and fenced literals, and token substrings are ignored. R3 PASSED: the runtime decision is handler-local, reset at the top of do_POST and _relay for both buffered and streamed responses, and cannot persist across requests, concurrency, retries or cancellation (the next request is unmarked and byte-identical); when disabled or unmatched the request bytes are unchanged; protected content and the 053-a metadata proof are preserved; the runtime switch works after the main display switch is false, and the permanent switch works alone. R4 PASSED: focused real-listener ingress tests record the upstream payload and verify marked delivery, plus negative cases for the disabled token, older messages, quoted and fenced text, and the next request, under pinned Pandoc 3.7.0.2 with the tested SHAs recorded in this report; INSTALL provides the copyable stock Codex trial prompt. Acceptance: the exact token is absent upstream for a valid trigger, the target response alone receives the proven display formatting, and default-off and unrelated inputs preserve wire behavior; the final existing CI is PENDING (root-owned) for the development merge.",
  "negative_paths": "No Responses or Chat byte behavior change when both display switches are off (the shipped default), no new route, protocol endpoint or client, no gateway or Codex patch, no model prompting change beyond the directive stripping, no live deployment, no CI behavior change (both candidate pins rebound to this order with behavior unchanged), no new milestone gates, no new PR (PR 59 amended). No merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions, no subagents or background codex exec. No secrets, no private host paths, no raw corpus text, target or replacement values, review prompt or output, customer data or credentials in this report or any public file. All prior orders, reports, the immutable history and untracked private data remain byte-for-byte preserved.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 053-b order bytes (digest-pinned in the command) and the actual working tree at 02a1b42550a4b267189224e1f8c5f0d858f158ce: it compares every canonical identity against the trusted 828986741009da17c22b2c2e396fbc66dc075328 git blobs, and the canonical deltas are exactly the four order-authorized governance paths, proven through Git. Both whitespace bases ran at the literal 02a1b42550a4b267189224e1f8c5f0d858f158ce and passed with exactly the six pinned historical incident paths. The configured statics and the five-file concept-verification ruff ran at the final bytes (4c80ba4e0915b556d84af5cdef72088b3dca9f5d). The focused evidence is this pane's actual 245-test and 253-test runs at 02a1b42550a4b267189224e1f8c5f0d858f158ce, the 311-test regression sweep at the final head 4c80ba4e0915b556d84af5cdef72088b3dca9f5d, and an independent exact reproduction by the secondary pane and strategy (the seven previously failing tests plus all 35 marking and ingress tests, 42/42 OK) at the same bytes, whose six changed-file digests (verified-runtime-053b.sha256 in the private workorder directory) match the current tree. Every check SHA is a literal committed head and no check claims the publication head.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the qualified Pandoc 3.7.0.2 for the focused runs via CONCEPT_PANDOC, invoked from concept-verification with PYTHONPATH=.:tests and ../.venv/bin/python. Synthetic loopback test fixtures only; no live model calls. No new setup, dependency, service, port, network, auth, model or profile change in this round.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 15 in-scope paths, the counter commit staged exactly research/RESEARCH-STATE.md, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file. Private coordination notes, the trusted environment file and the independent evidence remain under the private workorders/markdown-marking-053 directory at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the 053-a final-head CI run 51185319528 FAILED seven full-pytest tests on the unconditional selection_pool keyword argument, which the 053-b implementation commit fixes with the conditional keyword argument and the targeted rerun is green locally; the full local baseline was NOT RUN per the order's non-goals; the gateway is outside scope and no gateway smoke ran. No live model quality is claimed: all transport evidence is synthetic loopback. The concept-verification tree remains outside the configured ruff and mypy scopes; the five changed files pass ruff with only the five pre-existing findings in the historical fixture. The runtime trigger is off by default, and how a live client renders the marked Markdown is not measured in this round.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. The owner can trial the runtime trigger locally by enabling the shipped [display] allow_markdown_runtime with a token and sending the INSTALL.md trial prompt. No deployment, no new permission or milestone claim in this round.",
  "scope": "053-b, AMEND_EXISTING_PR, PR 59 (open), branch oap/053-markdown-marking, base main 25bab1fec935d8f87f2860add8fe356606135f53. The remote branch is at 828986741009da17c22b2c2e396fbc66dc075328 (state OPEN at observation 2026-12-22T22:09:23Z, unchanged since the 053-a publication); the single push after this report advances it to this report's commit. Forward commits: activation 7b467d82acd623cd89ad2a54fd949c5b892c2682 (2 paths), implementation 02a1b42550a4b267189224e1f8c5f0d858f158ce (15 paths) and counter 4c80ba4e0915b556d84af5cdef72088b3dca9f5d (1 path) are committed. This COMPLETE report is the sole-path SELF with literal parent 4c80ba4e0915b556d84af5cdef72088b3dca9f5d, followed by one push, REMOTE verification and one exact response OK. All prior orders and reports are preserved; no new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
