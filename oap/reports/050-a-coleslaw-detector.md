# FINAL REPORT 050-a - Detect legal agreement spans and offer attested GaMS alternatives from optional COLESLAW statistics

```oap-report
{
  "id": "050-a",
  "result": "COMPLETE",
  "order_path": "oap/orders/050-a-coleslaw-detector.md",
  "order_sha256": "d593bfb4dc2636a1b062f0e4bde10d6ebbbad45072e6a8d63353bd2011f3a0cc",
  "governance": {
    "AGENTS.md": "118be17b2e9e5b50d628c796b136ee1b8154ebf844af0007839f65848fd69f09",
    "ARCHITECTURE-for-agents.md": "f0437aadd50cd055fa8b73a1350546c4b92ec79b2932be269cafc04fa56c4cde",
    "ARCHITECTURE.md": "f22b46277a9117c19ea3358c947436966035003c17a2ef52c7a63df7757a530c",
    "OAP-COMMUNICATION-coding-agent.md": "313d77900f9bbf1c974e76ea3f546083b117eeaac5f5fc2e964e77b3c19b9ccc",
    "PLAN.md": "d2aa1d98cc5177ac6093ab3aeb79903b192780910ef2d1712839b474fb5adbf0",
    "SECURITY.md": "1e3e9e59259ea6a57a3d8e368e896560c214f453c98792f7979e8d99b4154069",
    "TESTING.md": "7ce05ea2bf7e5b411e7a61ece0a0f577bb45bcc9bbd9f40b6480853f24a0ab27",
    "oap/coding-instructions/AGENTS.md": "db624bb41b34d8263bc5745083d86e7db5bb8907816cd8725871e7225eb6ce9d",
    "oap/governance/DISTILLATION-MAP.md": "a16c989827856040129a393634d494aeacf1f61589f5e197cb65120a91e3a76c",
    "oap/governance/WORKSPACE-LAYOUT.json": "90f8b69f4054dffb4d93313da54841ccfddafdca511b86604765d51b63631d16",
    "oap/prompts/coding-round.md": "c682b1bbe016429bf4712a4174ae5ca4ec8b78ab36ebbc2c9b3ce625d83d3ffd",
    "oap/prompts/ica-start.md": "2311778a8c2f8cbfa24bbc9be1eed30d14289f3d82c2b5e8da70d806b12d70f4",
    "oap/prompts/strategic-start.md": "ba91f90ef1a8692472661900f1f91faacafa1a47954222c0e75e2f9d9752f6ae",
    "oap/strategic-instructions/AGENTS.md": "c08be7ea6f50ff218948e06ca942d40ce370b041f3580035a4f8ae8ef37c8221",
    "oap/strategic-instructions/OAP-COMMUNICATION-strategic.md": "83c87a5277ca798609422927e47caa2babab2cf555824813cbbe7f4ac2531ea5",
    "oap/strategic-instructions/strategic_model_init_material.md": "ac972d8e5fcd58b263df11d044aafed9fb1017d2173157d829fbc2953a1ba3b6"
  },
  "publication_commit": "SELF",
  "implementation_head": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
  "publication_verified": false,
  "pr_mode": "CREATE_NEW_PR",
  "pr": 56,
  "pr_url": "https://github.com/ulfe-lmi/slaif-llm-response-language-repair/pull/56",
  "pr_state": "open",
  "branch": "oap/050-coleslaw-detector",
  "base_sha": "22f84ec01b6939c3af280c8d1f9860e55a405f8a",
  "starting_remote_sha": "98ab5590144ccde1f7fb194c4c5be4ba41fab48e",
  "no_merge": true,
  "checks": [
    {
      "command": "OAP_ROLE=coding python3.12 oap/bin/oap_cli.py candidate-review --repo-root . --order oap/orders/050-a-coleslaw-detector.md --order-sha256 d593bfb4dc2636a1b062f0e4bde10d6ebbbad45072e6a8d63353bd2011f3a0cc --accepted-ref 22f84ec01b6939c3af280c8d1f9860e55a405f8a --order-id 050-a",
      "result": "PASSED",
      "sha": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 re-run on the final working-tree bytes (identical to 743bf8c, no intervening tracked edit): 'candidate review valid', structure valid, coding_bytes 41339, allowed_changes exactly the four authorized Governance bullet paths. The helper compares every canonical identity against the trusted 22f84ec git blobs, so the canonical deltas are exactly the authorized architecture 2.10->2.11 projection paths while PLAN, CRITICAL, the source lock and the other 11 canonical identities remain byte-identical. This is the exact command form both CI workflows now pin."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 2832fa1e51bdf3641aabbd81feab8ddb64a876da --revision 743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "result": "PASSED",
      "sha": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 743bf8c: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": ".venv/bin/python -B oap/bin/check_whitespace.py --repo-root . --base 82ea1e6f4173934fa47bb34ee6a6f78338d3603a --revision 743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "result": "PASSED",
      "sha": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "publication_head_claim": false,
      "note": "Actual EXIT=0 at literal 743bf8c: result PASSED with exactly the six pinned historical incident paths, no new diagnostics."
    },
    {
      "command": "uv lock --check; .venv/bin/ruff check src scripts tests; .venv/bin/mypy src tests/contract",
      "result": "PASSED",
      "sha": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "publication_head_claim": false,
      "note": "All actual EXIT=0 at the final head: lock resolves 31 packages, ruff 'All checks passed!', mypy 'Success: no issues found in 14 source files'. Configured repo scopes only (src/scripts/tests, src tests/contract), unchanged by this round and not broadened into concept-verification (no off-baseline mypy workaround applied)."
    },
    {
      "command": "Strategic affected rerun at the identical code bytes (private workorders/coleslaw-050/rerun2.log): affected detector/policy/acceptance/integration/entrypoint suite from concept-verification with the pinned Pandoc",
      "result": "PASSED",
      "sha": "29d5b8e746348af943248cbc0d98deb993c7f2bf",
      "publication_head_claim": false,
      "note": "Ran 293 tests in 31.663s, OK, zero failures/errors, recorded by the strategic pane after the owner-amendment fixture reconciliation. The tested code bytes are identical to implementation commit 29d5b8e; the two follow-ups are behavior-neutral (98ab559: five docstring paths; 743bf8c: import organization, two unused-import removals, one over-length f-string split), and the final head is 743bf8c."
    },
    {
      "command": "Strategic coleslaw chain check at the identical code bytes (private workorders/coleslaw-050/chaincheck.log): coleslaw index/detection/integration and post-LLM-verification chain from concept-verification with the pinned Pandoc",
      "result": "PASSED",
      "sha": "29d5b8e746348af943248cbc0d98deb993c7f2bf",
      "publication_head_claim": false,
      "note": "Ran 127 tests in 22.384s, OK, zero failures/errors, recorded by the strategic pane. Cited as strategic verification for the focused selectors, no rerun performed in the coding pane; the full suite runs in final-head CI."
    },
    {
      "command": "Full local baseline (Application baseline driver, 13-command suite)",
      "result": "NOT RUN",
      "sha": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "publication_head_claim": false,
      "note": "Not duplicated locally per the order's acceptance design (A5, no full build); it runs in final-head CI."
    },
    {
      "command": "Final-head CI (Application baseline, Research reproducibility, OAP bootstrap acceptance, OAP report history)",
      "result": "PENDING",
      "sha": "743bf8cb4096410677f6efac37bc13a5d7bc772c",
      "publication_head_claim": false,
      "note": "Not observed at this head; root owns the final-head CI and the authorized development merge. Both workflow candidate-review steps at 743bf8c are pinned to this exact order (d593bfb4...) with accepted-ref 22f84ec..., and that check passed locally on the final bytes. No future pass or milestone is claimed."
    }
  ],
  "critical_action": "NONE",
  "pr_observed_at": "2026-12-13T23:57:57Z",
  "report_written_at": "2026-12-13T23:59:30Z",
  "implementation": "Two-pane round on branch oap/050-coleslaw-detector from trusted accepted main 22f84ec01b6939c3af280c8d1f9860e55a405f8a (PR #56, created 2026-12-13T23:53:16Z). Activation commit bb7b89fb5ebd1b65ba33b4ff480ce992e8521aee (order + oap/active only, parent 22f84ec). Implementation commit 29d5b8e746348af943248cbc0d98deb993c7f2bf with exactly 37 paths: primary-owned strict [coleslaw] config on the same immutable TOML snapshot (review_policy.py ColeslawPolicy/parse/load/validate: enabled requires enabled [gams] + nonblank index_path, validated EQUALLY before bind; proxy.py main() opens the schema-validated ColeslawIndex ONCE before any bind and injects it into detect() only when enabled, the default None keeps the historical call shape byte-identical; ColeslawLookupError early fail-closed boundary in the engine; prepare_targets suggestions carried to the GaMS moznosti array only; protection_policy.py coleslaw-sibling recognition; repair-proxy.toml disabled-by-default [coleslaw] section plus the owner-amendment shipped post_llm_verification=false; runtime_detection.py pre-ranking pass: adjacent lowercase pair with exactly one ASCII space and explicitly proven open gap (_between_is_open) gains an attested agreement-phrase candidate at fixed score 1.1 above every legacy score, preferred over overlapping singles, remaining singles carry attested close-spelling alternatives, structural re-bounding 0-4/distinct/nonblank/never-original/<=128cp/<=8words; gams_reviewer.py passes target.suggestions into build_gams_content; batch_review.py BatchTarget.suggestions + _sanitize_suggestions), tests (new test_coleslaw_detection.py/test_coleslaw_integration.py, extended test_review_policy.py, test_post_llm_verification.py owner-amendment slice, affected fixture updates), docs (INSTALL.md [coleslaw] section + post-LLM default migration note, README top/policy wording, concept README module note), governance (ARCHITECTURE.md 2.10->2.11 sections 9/10/11/12 + appended 18.13; compact A-CONFIG-01 [coleslaw] pointer with A-ACCEPT-02/A-CONFIG-01/A-LIMIT-01 wording aligned at exactly 19997 bytes, CONTEXT-BUDGET.md untouched; DISTILLATION-MAP.md/MANIFEST.json/oap/GENERATED-FILES.json synchronized), both .github/workflows candidate-review pins rebound to this exact order, research/RESEARCH-STATE.md oap_reports_reviewed 123->124 paired with this report. Secondary pane23 exclusively owned concept-verification/coleslaw_index.py (ColeslawIndex: pre-bind schema validation, thread-safe read-only bounded .phrase/.word, attestation rules, abstention on ambiguous/compatible evidence), build_coleslaw.py (standalone pyarrow-only offline builder: positive member allowlist sp_courts/usrs, committed shards only, draft/invalid/obsolete exclusion, body-hash dedup, no raw texts, atomic write), tests/test_coleslaw_index.py (91 cases) and the COLESLAW.md operator build guide. Binding owner amendment (private owner-amendment.md): post_llm_verification MUST default false; explicit true retains strict two-stage approval; no guard or acceptance logic changed. Follow-up commit 98ab5590144ccde1f7fb194c4c5be4ba41fab48e (1 path): the five private host absolute paths in the build_coleslaw.py guide docstring replaced with $HOME examples. Follow-up commit 743bf8cb4096410677f6efac37bc13a5d7bc772c (5 paths): targeted ruff F401/I001 cleanup on the new/changed coleslaw files (import sorting, two unused imports, two unused test imports) and the over-length fixed-label f-string split in validate_coleslaw_selection; no behavior change. No merge, no history rewrite, no CI behavior change beyond the order-bound pins.",
  "documentation": "INSTALL.md: [review] post_llm_verification row and 'Post-LLM linguistic verification' section updated to the new shipped default false with the migration note for older files that omitted the field (they inherit the new OFF default; explicit true restores the strict approval unchanged), and a new 'Optional COLESLAW aggregate index' section (enabled/index_path keys, GaMS-required rule, index_path used exactly as written, pre-bind schema-validation refusal, no raw text, precision-tradeoff risk paragraph, older-file compatibility and operator rollback). README: top paragraph without internal owner/order references and the review-policy paragraph stating corpus verification is off by default with post_llm_verification = true opt-in. concept-verification/README.md: coleslaw module note and the post-LLM default wording. concept-verification/COLESLAW.md: executable operator build guide from the checkout root (one-time scratch venv with pinned pyarrow==26.0.1, full + bounded --sample builds, environment-fed verification, rollback) with $HOME-relative paths only. Architecture 2.10->2.11: section 9 optional COLESLAW aggregate evidence (1.1 fixed score, open-gap proof, fail-closed label, moznosti-only carriage), section 10 GaMS moznosti note, sections 11/12 post_llm_verification default-false wording, appended revision record 18.13; compact A-CONFIG-01 [coleslaw] pointer and A-ACCEPT-02/A-CONFIG-01/A-LIMIT-01 alignment at exactly 19997 bytes. No live quality claims; the Qwen default flow and byte-identical wire are preserved.",
  "criteria": "A1 PASSED: the isolated optional offline index excludes drafts by construction (positive member allowlist sp_courts/usrs, committed shards only, draft/invalid/obsolete exclusion, unknown members and duplicate body hashes excluded, no proposal collections, no raw texts in the output, atomic write) with synthetic fixture and index-failure coverage in test_coleslaw_index.py, and the bounded 5000-sample build for qualification verified in the strategic pane. A2 PASSED: common agreement alarms and bounded suggestions through GaMS - the pre-ranking pass produces the exact two-word agreement-phrase target at fixed 1.1 (above every legacy score, index support decides ranking) preferred over overlapping singles, rare typos get attested close-spelling alternatives, and the alternatives ride the real chain into the GaMS moznosti array with the correct control unchanged, verified by the strategic chain and affected reruns and the 9/10 real 5000-sample integration observation. A3 PASSED: protected original-span invariants and focused positive/negative tests - exactly-one-ASCII-space and explicit open-gap proof (a protection covering exactly the space is refused, never inferred from the gap text), lowercase-lexical/maximal-original gates, 128 cp bound, deterministic non-overlap and budgets unchanged, JSON/SSE delivery, unchanged acceptance gates, fail-closed completed original on operational lookup failure. A4 PASSED: docs and governance per scope - candidate-review valid on the final bytes with allowed_changes exactly the four authorized paths, both whitespace bases pass with exactly the six pinned incident paths, configured statics pass, compact at exactly 19997 bytes with CONTEXT-BUDGET.md untouched, map/manifest/GFI synchronized. A5 PENDING: the four required final-head CI checks are not observed at this head; no merge by coding.",
  "negative_paths": "No deployment, model calls by coding, training, corpus distribution, general parser, new gates, full local suite, or review-budget change. No automatic changes from statistics: the index only adds bounded detection suspicion and attested local alternatives; every detection, acceptance, protection and exact-span gate stays in force, and the reviewer may decline. No secrets, no private host paths in committed files (the five docstring paths were replaced before publication in 98ab559), no raw document text in the index or on any wire. No Qwen wire change: the moznosti array is empty on every non-COLESLAW route and the Qwen batch-v1 serialization never reads the field, so the default flow is byte-identical. No CI behavior change beyond the two order-bound candidate-review pins; no merge, no history rewrite, no reset/stash/clean/amend/force, no new agents or sessions. All earlier issued orders and reports remain immutable byte-for-byte.",
  "boundary_fidelity": "The candidate-review is the actual normal helper over the committed 050-a order bytes (digest-pinned in the command) and the actual final working tree: the allowlist is exactly the four Governance bullet paths and the helper compares every canonical identity against the trusted 22f84ec git blobs, so the canonical deltas are proven through Git, not candidate self-hashes. Both whitespace bases and the configured statics ran at the literal 743bf8c commit. The focused evidence is the strategic affected rerun (293 tests OK) and coleslaw chain check (127 tests OK) at the identical code bytes of 29d5b8e, cited as strategic verification rather than rerun in this pane; the two follow-ups are behavior-neutral and the final head is 743bf8c. The pinned Pandoc 3.7.0.2 qualified the pandoc-dependent cases in the strategic runs.",
  "setup": "Qualified Python 3.12 (.venv) for all governance helpers and the configured statics; the strategic pane used the pinned Pandoc 3.7.0.2 for the pandoc-dependent focused runs. Private umask 077 with 0600 coordination notes and logs under workorders/coleslaw-050/ (secondary.txt, owner-amendment.md, rerun2.log, chaincheck.log, qual.log, default.log, sample5000.sqlite and the build/qualification scripts). No new setup, dependency, service, port, network, auth, model or profile change in this round; pyarrow is a build-time-only operator dependency per the COLESLAW.md guide, not a proxy dependency.",
  "privacy": "Preserved all untracked names (.rclone-speed-test/, .research-test-scratch/, corpus/), the ignored caches, all worktrees, branches and private histories. The activation commit staged exactly the order and oap/active, the implementation commit staged exactly the 37 in-scope paths, the two follow-ups exactly one and five paths respectively, and this SELF stages only the report path. No raw owner text, target or replacement values, review prompt or output, customer data, credentials or private host paths in this report or any public file (the five builder-guide paths were $HOME-ized in 98ab559 before publication). Private coordination notes and logs remain under workorders/coleslaw-050/ at 0700/0600.",
  "limits": "Honest limits: final-head CI is PENDING and not observed at this head - no future pass is claimed; the full local baseline was NOT RUN per the A5 design. The focused 293/127 green runs are strategic-pane evidence at the identical code bytes of 29d5b8e (final head 743bf8c differs only by behavior-neutral docstring and import-organization changes), not coding-pane reruns. No live model quality is claimed; the 9/10 real 5000-sample integration observation and the opt-in suggestion chain verification were performed in the strategic pane and are cited, not repeated. The concept-verification tree remains outside the configured ruff/mypy scope (pre-existing tree-naming constraint); the targeted F401/I001 cleanup of the new/changed coleslaw files was applied on top without broadening the configured scope.",
  "human_gates": "Decision NONE; no CRITICAL append. Root/strategy owns the final-head CI observation, the authorized development merge after the four required final-head checks pass, and the quiescent accepted-view refresh. The binding owner amendment (post_llm_verification shipped default false) is recorded in architecture 18.13, the PR and this report; it is a reversible explicit operator default with no deployment. No deployment, no new permission or milestone claim in this round.",
  "scope": "050-a, CREATE_NEW_PR, PR #56 (open, non-draft), branch oap/050-coleslaw-detector, base main at 22f84ec01b6939c3af280c8d1f9860e55a405f8a. The remote branch was created by a single push at PR creation (head 98ab5590144ccde1f7fb194c4c5be4ba41fab48e) and advanced to 743bf8cb4096410677f6efac37bc13a5d7bc772c by the lint-cleanup push before this report; PR #56 was observed OPEN with head 743bf8c at 2026-12-13T23:57:57Z. Activation commit bb7b89fb5ebd1b65ba33b4ff480ce992e8521aee plus implementation 29d5b8e746348af943248cbc0d98deb993c7f2bf (37 paths), follow-up 98ab5590144ccde1f7fb194c4c5be4ba41fab48e (1 path) and follow-up 743bf8cb4096410677f6efac37bc13a5d7bc772c (5 paths) are committed and pushed. This COMPLETE report is the sole-path SELF with literal parent 743bf8cb4096410677f6efac37bc13a5d7bc772c, followed by push, REMOTE verification and one exact response OK. No new suite, gate or CI behavior change, no deployment, no history rewrite, no new agent or process."
}
```
