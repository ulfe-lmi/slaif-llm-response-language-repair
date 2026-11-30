# FINAL REPORT 048-a — Strict all-true protection and repair switches

```oap-report
{
  "id": "048-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/048-a-protection-policy-switches.md",
  "order_sha256": "2085aa60ad0845f360de28f9e3867a563f2fb03dfd1eb397474758d6a6b1d696",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "1383dfda58453352643c8f1139ace90132e07d57bcebb9db1cf187467c6fab01",
    "ARCHITECTURE.md": "2417f1880fb8c59323a16f6fbdd95e55674e750b77fa556771be8619e264e488",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "55107d7129c4d9d9e7a0d31c051a8feb7012a762275ea8afb579849fbbfb43cc",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 54,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/54",
  "pr_state": "open",
  "branch": "oap/048-protection-policy-switches",
  "base_sha": "df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9",
  "starting_remote_sha": "df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9",
  "no_merge": true,
  "checks": [
    {
      "command": "cd concept-verification && CONCEPT_PANDOC=/usr/bin/pandoc ../.venv/bin/python -m unittest tests.test_pandoc_protection.ProtectionSwitchResidualTests tests.test_pandoc_protection.ProtectionSwitchMapperTests -v",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Primary focused run at I: 9/9 OK, ACTUAL_EXIT=0 (root-switch-residual-mapper-fix.log). The first run of these two classes (9 tests, ACTUAL_EXIT=1) failed exactly two test-fixture expectations - the shell_commands TABLE row carried a -m flag span that the still-enabled shell_flags rule correctly keeps, and the TeX independence case asserted global absence of an inherited frozen reason label where the product behavior keeps the malformed opener's coordinates with its legacy label (secondary switch-residual-mapper.log); both fixtures were corrected to flag-less text and closed-5:12/unterminated-15:26 coordinate assertions, no product guard changed."
    },
    {
      "command": "cd concept-verification && CONCEPT_PANDOC=/usr/bin/pandoc ../.venv/bin/python -m unittest tests.test_review_policy.ProtectionPolicyWiringTests -v",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Primary focused run at I: 11/11 OK, ACTUAL_EXIT=0 (root-config-wiring-group.log). New ProtectionPolicyWiringTests: shipped file all 25 keys exact-bool true; absent sections/keys default true; unknown section/repair-key/protection-key refusals with fixed content-free details (attacker names never echoed); 1/0/'true'/string non-bool refusals; explicit false honored with the rest true; [review] accepted but never read by the protection parser; one decoded selected-file document feeds both strict parsers and the main() policy-replace channel binds the same protection instance; missing-binary control still fails startup qualification before proxy construction while pandoc_parsing=false reaches proxy construction with the same missing binary (R3 no-Pandoc startup off)."
    },
    {
      "command": "Secondary independent read-only focused runs: the two new switch classes plus the pre-fix exact failure re-runs, and private source-bound probes of the runtime/proof/JSON-SSE off modes",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Secondary pane %23 (read-only) final I-bound CLEAR (final-I-clear.md/json, verdict CLEAR at I): 18/18 active runtime/config/test blob SHA-256s of the reviewed worktree equal the committed blobs, so the 20/20 focused run (final-20-focused.log, EXIT=0), the 33/33 runtime probe (probe-final.log, EXIT=0), the 14/14 double-fix regression rerun and the reused static PASS set are bound to I without reruns; the committed ARCH SHA-256 1e45653db84d48344440fa569e1c5d8c1b44ceb8da27514a0f6916ee0fc68972 matches the canonical pre-publication receipt programmatically, the 25,580-byte historical 18.1-18.10 prefix is unchanged (74cbe0c0...), the compact is 19,990 B within cap, and the workflows carry the pin-only change; the two pre-fix fixture failures were diagnosed as test-expectation errors, not product defects, before any guard change."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Configured static/dependency checks (secondary static-check-tree-bind.txt): all RC=0 at the activation tree, where src/, scripts/, tests/, pyproject.toml and uv.lock were byte-untouched; this round changes no file inside those configured scopes, so the results are reused per the round guidance instead of re-running unchanged inputs."
    },
    {
      "command": "python3 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/048-a-protection-policy-switches.md --order-sha256 2085aa60ad0845f360de28f9e3867a563f2fb03dfd1eb397474758d6a6b1d696 --accepted-ref df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9 --order-id 048-a",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Primary run, RC=0: governance structure valid, coding_bytes 41332, allowed_changes exactly the four authorized canonical paths (ARCHITECTURE.md, ARCHITECTURE-for-agents.md, oap/governance/DISTILLATION-MAP.md, oap/governance/MANIFEST.json). Run on the worktree immediately before I with no intervening edit, so the checked bytes equal I."
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Run at literal I, actual EXIT=0; only the six pre-existing pinned incident paths (root-whitespace-2832-ab8df79.log)."
    },
    {
      "command": "python3 oap/bin/check_whitespace.py --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "result": "PASSED",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Run at literal I, actual EXIT=0; only the six pre-existing pinned incident paths (root-whitespace-82ea-ab8df79.log)."
    },
    {
      "command": "Full local 13-command baseline and cleanup",
      "result": "NOT RUN",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Not duplicated locally per the order's acceptance design (A5) and the owner's bounded-PR constraint; it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history; full 13-command baseline and cleanup)",
      "result": "PENDING",
      "sha": "ab8df79a335a2b9ce43a365a0cf6129f597e192d",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the existing final-head CI and the authorized development merge. Both workflow candidate-review steps at I are bound to the exact 048-a bytes (2085aa60...) and that check passed locally. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-11-30T18:43:08Z",
  "report_written_at": "2026-11-30T18:48:33Z",
  "implementation": "One coherent implementation commit I ab8df79a335a2b9ce43a365a0cf6129f597e192d on branch oap/048-protection-policy-switches (parent: 048-a activation 9e6e3d806c26e3d789b771ac860ea098e4ba8034, oap/active -> 048-a + order file), pushed to the newly created PR #54 (CREATE_NEW_PR; main was at the trusted accepted N df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9 at round start and remains there). Product: new concept-verification/protection_policy.py - frozen ProtectionPolicy dataclass (repair_enabled plus 24 protection keys, every field an exact-bool defaulting True), DEFAULT_PROTECTION_POLICY, exact type(value) is bool validation, strict parse_protection_policy_document (absent sections/keys keep the all-true defaults; [review] accepted but never read; unknown section/repair-key/protection-key and non-boolean values refuse with fixed content-free details that never echo the offending name) and load_protection_policy(explicit_path/document). concept-verification/review_policy.py: load_config_document() decodes the selected file ONCE (explicit > CONCEPT_CONFIG > shipped repair-proxy.toml) and both strict parsers now accept the shared document; the review parser's unknown-section/unknown-key refusals were made content-free to match (main() runs the review parser first, so these are the effective first refusals). The SAME selected-file snapshot reaches main(): one decoded document -> load_review_policy(document=...) + load_protection_policy(document=...), engine construction binds the protection instance, and the existing dataclasses.replace policy channel keeps it unchanged. Runtime propagation: protection_residuals gates each content recognizer before the protected-interval union (shell command lines vs standalone flags independent despite the shared legacy reason; closed vs unterminated TeX delimiters independent, the inherited malformed fallback gated by the unterminated flags); pandoc_protection skips resolution/check/subprocess when pandoc_parsing=false (whole original becomes candidate text, enabled residuals subtracted), gates the AST content grants (quoted text markers and HTML tag bytes stay denied), decodes off-mode geometry against the raw original line columns without the NFC provenance vetoes, and gates the grapheme guards; runtime_detection gates the Unicode-specific boundary vetoes while digit/underscore stay; batch_review gates the grapheme and stale-slice/overlap proofs in prepare_targets; runtime_acceptance gates slice/whole-token/stale-neighbor/replacement-grapheme at their real phase; composed_validation gates slice/token-identity and rebasing proof with typed in-range geometry always enforced; repair.apply_edits gates overlap/grapheme-split/final protected-slice verification; proxy.py carries the new engine field, the repair.enabled=false short-circuit before the analysis gate (fixed REPAIR_DISABLED literal through the existing fail-closed path, zero optional work, honest no-edit details) and the gated Pandoc startup qualification. All-true behavior is the accepted byte-identical default; qwen_client.py, the frozen research/curated recognizers, repair.accept and the 1,055-character reviewer prompt are byte-untouched. Tests: new ProtectionSwitchResidualTests (17-row per-key true/false table at the real residual_intervals boundary, overlap, shell/TeX independence), ProtectionSwitchMapperTests (off-geometry, grapheme grant, quoted/HTML/blockquote AST gates) in tests/test_pandoc_protection.py and ProtectionPolicyWiringTests in tests/test_review_policy.py; existing fake doubles gained narrow optional policy/protection keyword forwards with every payload, timing and assertion preserved. Normal round metadata: both workflow candidate-review steps rebound to 048-a (order sha 2085aa60..., accepted-ref df95c31e..., order-id 048-a); research/RESEARCH-STATE.md oap_reports_reviewed 118 -> 119 paired with this report (120 physical, 007-o exclusion; registry and incident counters unchanged).",
  "documentation": "INSTALL.md: new 'Repair and protection switches' subsection in Review policy configuration (restart requirement, single-snapshot semantics, per-key false-effect table, global bypass semantics) plus the all-true-default qualification of the reviewer-instruction and post-LLM-verification paragraphs (the reviewer prompt cannot override configured protection). concept-verification/README.md: review_policy bullet extended with the [repair]/[protection] reference. concept-verification/repair-proxy.toml: [repair] enabled plus the 24 [protection] keys shipped explicitly true with per-key effect comments (Pandoc-off AST-only keys named inert). Architecture 2.8 -> 2.9 authorized by the order: ARCHITECTURE.md header (Revision 2.9 2026-11-30, prior 2.8 2417f188..., authorized base df95c31e...), opening revision paragraph replaced with the 2.9 delta, section 3 all-enabled-default qualifier, short section 6/10/12 references, new section 7.1 switch contract and concise 18.11 record; historical 18.1-18.10 bytes preserved exactly. ARCHITECTURE-for-agents.md: header lines ARCHITECTURE 2.9 1e45653db84d48344440fa569e1c5d8c1b44ceb8da27514a0f6916ee0fc68972 / Order048-a;history:root section18.11., A-PROTECT-01 and A-CONFIG-01 re-stated with the exact strategy-supplied clauses (all prior default-mode obligations preserved, explicit off exceptions qualified); total 19,990 bytes, within the 20,000 cap. DISTILLATION-MAP.md: identity line 2.9/048-a and the two clause rows (status UPDATED 048-a, appended update notes). MANIFEST.json: the three canonical identities, the two coverage obligations/comparisons, coding_bytes 41,332 and strategic_core_bytes 188,673 (183,014 + 5,659 ARCH delta, same delta convention). CONTEXT-BUDGET.md: compact line 19,990, coding total 41,332, strategic core 188,673 re-measured. GENERATED-FILES.json: fingerprints refreshed for the six already-listed changed files; the 180-record inventory membership and classes are unchanged, no product entries added.",
  "criteria": "A1 PASSED: all 25 booleans ship true in repair-proxy.toml and parse to all-true (test_shipped_file_parses_all_true); absent sections/keys in older configs and direct callers keep true (test_absent_sections_and_keys_keep_all_true); the strict selected-file startup snapshot (one decoded document, both parsers) reaches the runtime and the same instance survives the main() replace channel (test_single_decoded_document_feeds_both_strict_parsers). A2 PASSED: each content rule gates only its own recognizer at the real residual boundary (17-row table), the overlap case keeps other enabled protection, shell/TeX independence holds, the four validation switches show their real effects (off-geometry, grapheme grants/vetoes, stale-slice/overlap and composed rebase proofs) in the new focused classes and the secondary's 33 source-bound runtime assertions, and no key is a no-op while all-true behavior is the accepted default. A3 PASSED: repair.enabled=false bypasses before the analysis gate with zero optional work and unchanged answer text (REPAIR_DISABLED fail-closed details), and pandoc_parsing=false reaches proxy construction without resolving, checking or running Pandoc while the missing-binary control still fails qualification. A4 PASSED: scope, docs, history and local preservation hold (unrelated untracked/ignored paths untouched, frozen files byte-untouched), the sole report-path SELF on PR #54 is prepared with publication_verified false and no future publication claimed. A5 PENDING: the existing four final-head checks and the actual 13 baseline commands + cleanup are not observed at this head; no local duplication, no new gate, no merge claim.",
  "negative_paths": "No changed reviewer prompt bytes (1,055-character file verbatim), no changed [review] defaults or wire fields, no response schema/IDs/context-layout change, no main-generation, transport, failure or cancellation semantics change, no detector scoring/ranking or new content rule, no new test suite, full local run or matrix, no CI behavior change (only the two existing candidate-review order bindings), no new gate, no hot reload, no live model call, no deployment, no history rewrite, no reset/stash/clean/amend/force, no new agent or process. The frozen historical research prompt helpers (qwen_client.prompt(), research/curated including the byte-frozen recognizers and repair.accept) and every issued order/report prior to this round remain immutable; the 2.8 architecture bytes are preserved in its 18.11 record and git history."
}
```
