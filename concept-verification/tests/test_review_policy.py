"""EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Review policy.

Order 040-a acceptance coverage for the focused typed policy/loader:
shipped default file, canonical discovery precedence (explicit path >
CONCEPT_CONFIG > shipped adjacent file, never historical search), strict
malformed-config failure BEFORE any listener/model/corpus work at the
actual main entrypoint (fixed content-free reason, no value echo),
length-scaled allowance math on Unicode code points, the wire
reasoning.effort default and nondefaults, configured batch/prompt/output
bounds reaching the pure batch builders, and the legacy
CONCEPT_REVIEWER_TIMEOUT precedence validated equally before bind.

Real HTTP, the owned transport child and live model calls stay outside
this file (test_review_batch / test_review_transport / the secondary
integration file own those boundaries).
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import shutil
import sys
import tempfile
import unittest
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import cast
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import batch_review  # noqa: E402
import protection_policy as pp  # noqa: E402
import proxy  # noqa: E402
import review_policy as rp  # noqa: E402
from batch_review import (  # noqa: E402
    build_prompt,
    build_request_body,
    prepare_targets,
)
from qwen_client import ResponsesReviewer  # noqa: E402

TEXT = "To je presenetliv zapisano, to je presenetliv zapisano."

#: Accepted 1055-character active instruction (order 047-a provenance
#: E); the shipped reviewer-prompt.txt must carry exactly this text.
SHIPPED_INSTRUCTION_SHA256 = (
    "c0936dfd0c8cb8cecb567e080cc8beb6145d342351c9384b1efb8564d2f94211"
)


def _write(tmp: Path, name: str, text: str) -> Path:
    path = tmp / name
    path.write_text(text, encoding="utf-8")
    return path


class ShippedFileTests(unittest.TestCase):
    def test_shipped_file_has_exact_eleven_fields_and_defaults(self) -> None:
        self.assertTrue(rp.SHIPPED_CONFIG_PATH.is_file())
        policy = rp.load_review_policy(rp.SHIPPED_CONFIG_PATH)
        # Order 046-a: the tenth field is the exact bool
        # post_llm_verification; shipped default false since the binding
        # owner direction under order 050-a (explicit true still opts
        # into the strict corpus behavior).
        self.assertIsInstance(policy.post_llm_verification, bool)
        self.assertFalse(policy.post_llm_verification)
        self.assertEqual(
            policy,
            rp.ReviewPolicy(
                characters_per_call=1024,
                # Owner steering 2026-11-30 (recorded under 046-a):
                # one span per review call.
                targets_per_call=1,
                context_codepoints=240,
                max_prompt_codepoints=16384,
                max_output_tokens=1536,
                max_request_bytes=32768,
                max_response_bytes=32768,
                timeout_seconds=15.0,
                reasoning_effort="low",
                post_llm_verification=False,
            ),
        )
        # Order 047-a: the appended instruction fields - omitted
        # prompt_file (shipped default) and the loaded snapshot, which
        # carries the accepted 1055-character instruction.
        self.assertIsNone(policy.prompt_file)
        self.assertEqual(
            hashlib.sha256(policy.prompt_text.encode("utf-8")).hexdigest(),
            SHIPPED_INSTRUCTION_SHA256,
        )
        # Positional construction of the ten original fields stays
        # compatible (order 047-a, requirement 2).
        self.assertEqual(
            rp.ReviewPolicy(
                1024, 1, 240, 16384, 1536, 32768, 32768, 15.0, "low", False
            ),
            policy,
        )

    def test_discovery_precedence_explicit_env_shipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            explicit = _write(
                tmp_path,
                "explicit.toml",
                "[review]\ncharacters_per_call = 512\n",
            )
            env_file = _write(
                tmp_path,
                "env.toml",
                "[review]\ncharacters_per_call = 2048\n",
            )
            with mock.patch.dict(os.environ, {rp.REVIEW_CONFIG_ENV: str(env_file)}):
                # Explicit supplied path wins over the environment.
                self.assertEqual(
                    rp.load_review_policy(explicit).characters_per_call, 512
                )
                # Environment wins over the shipped adjacent file.
                self.assertEqual(
                    rp.load_review_policy().characters_per_call, 2048
                )
            # Without explicit path or environment: ONLY the shipped
            # adjacent file, never a directory search.
            self.assertEqual(
                rp.load_review_policy().characters_per_call, 1024
            )

    def test_shipped_file_selected_when_env_unset(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(rp.REVIEW_CONFIG_ENV, None)
            self.assertEqual(
                rp.load_review_policy().characters_per_call,
                1024,
            )


class AllowanceMathTests(unittest.TestCase):
    def test_default_allowance_boundaries(self) -> None:
        policy = rp.DEFAULT_POLICY
        for n, expected in (
            (0, 0),
            (1, 1),
            (1023, 1),
            (1024, 1),
            (1025, 2),
            (2048, 2),
            (2049, 3),
            (32768, 32),
        ):
            self.assertEqual(policy.review_call_allowance(n), expected, n)

    def test_unicode_codepoints_not_bytes(self) -> None:
        # 512 U+0161 (s-caron) code points = 1024 UTF-8 bytes; the
        # allowance is on code points, so B = 1.
        text = "\u0161" * 512
        self.assertEqual(len(text.encode("utf-8")), 1024)
        self.assertEqual(rp.DEFAULT_POLICY.review_call_allowance(len(text)), 1)

    def test_selection_maximum_scales_with_targets_per_call(self) -> None:
        policy = rp.DEFAULT_POLICY
        self.assertEqual(policy.selection_maximum(0), 0)
        # Owner steering 2026-11-30 (recorded under 046-a): the
        # default targets_per_call is 1, so the default selection
        # maximum is B itself; at the default analysis gate
        # (32,768 cp) B <= 32 (order 045-a, R1; with the 045-a
        # default 20 the same gate allowed at most 640).
        self.assertEqual(policy.selection_maximum(1024), 1)
        self.assertEqual(policy.selection_maximum(1025), 2)
        self.assertEqual(policy.selection_maximum(32768), 32)
        scaled = replace(policy, characters_per_call=100, targets_per_call=3)
        self.assertEqual(scaled.selection_maximum(250), 9)

    def test_custom_characters_per_call_boundaries(self) -> None:
        policy = replace(rp.DEFAULT_POLICY, characters_per_call=100)
        for n, expected in (
            (0, 0),
            (1, 1),
            (99, 1),
            (100, 1),
            (101, 2),
            (200, 2),
            (201, 3),
        ):
            self.assertEqual(policy.review_call_allowance(n), expected, n)


class MalformedConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _expect(self, body: str, label: str, filename: str = "bad.toml") -> None:
        path = _write(self.tmp, filename, body)
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(path)
        self.assertEqual(ctx.exception.label, label)
        # No offending value echo: a unique sentinel value must not
        # appear in the diagnostic.
        self.assertNotIn("sentinel-value", str(ctx.exception))

    def test_missing_file(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(self.tmp / "absent.toml")
        self.assertEqual(ctx.exception.label, "file missing or unreadable")

    def test_unreadable_path_is_directory(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(self.tmp)
        self.assertEqual(ctx.exception.label, "file missing or unreadable")

    def test_malformed_toml(self) -> None:
        self._expect(
            "[review\ncharacters_per_call = 1024\n", "malformed toml"
        )

    def test_invalid_utf8_is_malformed_not_crash(self) -> None:
        path = self.tmp / "binary.toml"
        path.write_bytes(b"[review]\ncharacters_per_call = 1024\n\xff\xfe\n")
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(path)
        self.assertEqual(ctx.exception.label, "malformed toml")

    def test_missing_review_section(self) -> None:
        # A clean missing-[review] example is the empty document.
        self._expect("", "missing review section")

    def test_only_other_section_is_unknown_section(self) -> None:
        # A document containing only [other] is an unknown section,
        # not a missing review section.
        self._expect("[other]\nkey = 1", "unknown section")

    def test_review_not_a_table(self) -> None:
        self._expect("review = 5", "wrong type")

    def test_unknown_top_level_section(self) -> None:
        self._expect("[review]\n\n[other]\nkey = 1", "unknown section")

    def test_unknown_top_level_key(self) -> None:
        self._expect("topkey = 1\n\n[review]\n", "unknown section")

    def test_unknown_review_key(self) -> None:
        self._expect(
            "[review]\ncharacters_per_call = 1024\nunknown_key = 1\n",
            "unknown key",
        )

    def test_bool_as_int_rejected(self) -> None:
        self._expect(
            "[review]\ntargets_per_call = true\n", "wrong type"
        )

    def test_float_as_int_rejected(self) -> None:
        self._expect(
            "[review]\ntargets_per_call = 4.0\n", "wrong type"
        )

    def test_zero_int_rejected(self) -> None:
        self._expect(
            "[review]\ncharacters_per_call = 0\n", "invalid bound"
        )

    def test_negative_int_rejected(self) -> None:
        self._expect(
            "[review]\nmax_request_bytes = -1\n", "invalid bound"
        )

    def test_timeout_zero_rejected(self) -> None:
        self._expect("[review]\ntimeout_seconds = 0\n", "invalid bound")

    def test_timeout_negative_rejected(self) -> None:
        self._expect("[review]\ntimeout_seconds = -2.5\n", "invalid bound")

    def test_timeout_nan_rejected(self) -> None:
        self._expect("[review]\ntimeout_seconds = nan\n", "invalid bound")

    def test_timeout_inf_rejected(self) -> None:
        self._expect("[review]\ntimeout_seconds = inf\n", "invalid bound")

    def test_timeout_1e999_rejected(self) -> None:
        self._expect("[review]\ntimeout_seconds = 1e999\n", "invalid bound")

    def test_timeout_huge_int_rejected_not_crash(self) -> None:
        self._expect(
            f"[review]\ntimeout_seconds = {10**1000}\n", "invalid bound"
        )

    def test_timeout_bool_rejected(self) -> None:
        self._expect("[review]\ntimeout_seconds = true\n", "wrong type")

    def test_unknown_reasoning_effort(self) -> None:
        self._expect(
            '[review]\nreasoning_effort = "turbo"\n', "unknown reasoning effort"
        )

    def test_reasoning_effort_non_string(self) -> None:
        self._expect('[review]\nreasoning_effort = 3\n', "unknown reasoning effort")

    def test_all_standard_effort_names_accepted(self) -> None:
        for name in rp.REASONING_EFFORTS:
            path = _write(
                self.tmp,
                f"effort-{name}.toml",
                f'[review]\nreasoning_effort = "{name}"\n',
            )
            self.assertEqual(
                rp.load_review_policy(path).reasoning_effort, name
            )

    def test_absent_keys_take_defaults(self) -> None:
        path = _write(self.tmp, "partial.toml", "[review]\n")
        self.assertEqual(rp.load_review_policy(path), rp.DEFAULT_POLICY)

    def test_partial_override_keeps_other_defaults(self) -> None:
        path = _write(
            self.tmp, "partial2.toml", "[review]\ntargets_per_call = 8\n"
        )
        policy = rp.load_review_policy(path)
        self.assertEqual(policy, replace(rp.DEFAULT_POLICY, targets_per_call=8))

    def test_byte_cap_above_frame_field_rejected(self) -> None:
        self._expect(
            "[review]\nmax_response_bytes = 4294967296\n", "invalid bound"
        )


class PromptFileTests(unittest.TestCase):
    """Order 047-a: the active reviewer instruction is loaded from a
    file at startup - shipped default, external selection, path
    resolution, bounded fixed content-free refusals, immutable
    snapshot; no baked-in instruction or fallback remains.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _config(self, extra: str = "") -> Path:
        return _write(self.tmp, "cfg.toml", f"[review]\n{extra}")

    def _expect_prompt_refusal(self, toml_extra: str, label: str) -> None:
        path = self._config(toml_extra)
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(path)
        self.assertEqual(ctx.exception.label, label)
        # Fixed content-free detail: no operator path or content echo.
        self.assertNotIn("sentinel", str(ctx.exception))

    def test_omitted_key_uses_shipped_prompt(self) -> None:
        # An older external TOML without the key keeps working: the
        # shipped adjacent prompt file is selected deterministically.
        policy = rp.load_review_policy(self._config())
        self.assertIsNone(policy.prompt_file)
        self.assertEqual(
            hashlib.sha256(policy.prompt_text.encode("utf-8")).hexdigest(),
            SHIPPED_INSTRUCTION_SHA256,
        )

    def test_external_absolute_path_reaches_snapshot(self) -> None:
        external = _write(
            self.tmp,
            "external-prompt.txt",
            "Custom review instruction SENTINEL-WORDING.\n",
        )
        policy = rp.load_review_policy(
            self._config(f'prompt_file = "{external}"\n')
        )
        self.assertEqual(policy.prompt_file, str(external))
        self.assertEqual(
            policy.prompt_text, "Custom review instruction SENTINEL-WORDING."
        )

    def test_relative_path_resolves_against_selected_toml_dir(self) -> None:
        subdir = self.tmp / "conf"
        subdir.mkdir()
        (subdir / "local-prompt.txt").write_text(
            "Relative SENTINEL-WORDING.\n", encoding="utf-8"
        )
        toml = subdir / "local.toml"
        toml.write_text(
            '[review]\nprompt_file = "local-prompt.txt"\n', encoding="utf-8"
        )
        with tempfile.TemporaryDirectory() as elsewhere:
            previous = os.getcwd()
            os.chdir(elsewhere)
            try:
                policy = rp.load_review_policy(toml)
            finally:
                os.chdir(previous)
        self.assertEqual(policy.prompt_text, "Relative SENTINEL-WORDING.")

    def test_missing_explicit_rejected(self) -> None:
        self._expect_prompt_refusal(
            f'prompt_file = "{self.tmp / "absent-sentinel-prompt.txt"}"\n',
            "prompt file missing or unreadable",
        )

    def test_nonregular_rejected(self) -> None:
        self._expect_prompt_refusal(
            f'prompt_file = "{self.tmp}"\n', "prompt file not a regular file"
        )

    def test_invalid_utf8_rejected(self) -> None:
        bad = self.tmp / "binary-prompt.txt"
        bad.write_bytes(b"\xff\xfe\x00")
        self._expect_prompt_refusal(
            f'prompt_file = "{bad}"\n', "prompt file invalid utf-8"
        )

    def test_blank_rejected(self) -> None:
        blank = _write(self.tmp, "blank-prompt.txt", "   \n\t \n")
        self._expect_prompt_refusal(
            f'prompt_file = "{blank}"\n', "prompt file blank"
        )

    def test_oversized_explicit_rejected(self) -> None:
        big = _write(self.tmp, "big-prompt.txt", "w" * 300 + "\n")
        self._expect_prompt_refusal(
            f'max_prompt_codepoints = 64\nprompt_file = "{big}"\n',
            "prompt file oversized",
        )

    def test_omitted_key_enforces_configured_bound(self) -> None:
        # The shipped 1055-character instruction exceeds a 1000 code
        # point prompt bound: the startup load must refuse, not fall
        # back or truncate.
        self._expect_prompt_refusal(
            "max_prompt_codepoints = 1000\n", "prompt file oversized"
        )

    def test_wrong_type_rejected(self) -> None:
        self._expect_prompt_refusal("prompt_file = 5\n", "wrong type")
        self._expect_prompt_refusal('prompt_file = ""\n', "wrong type")

    def test_snapshot_immutable_after_file_rewrite(self) -> None:
        external = _write(
            self.tmp, "mutable-prompt.txt", "Original SENTINEL-WORDING.\n"
        )
        policy = rp.load_review_policy(
            self._config(f'prompt_file = "{external}"\n')
        )
        targets = prepare_targets(TEXT, ((6, 17, "presenetliv"),), ())
        assert targets is not None
        first = build_prompt(cast(tuple, targets), policy)
        external.write_text("Rewritten later.\n", encoding="utf-8")
        second = build_prompt(cast(tuple, targets), policy)
        self.assertEqual(first, second)
        self.assertTrue(first.startswith("Original SENTINEL-WORDING.\n{"))

    def test_default_missing_refuses_without_fallback(self) -> None:
        # A missing shipped default file is an error at policy
        # construction - never a baked-in fallback.
        absent = self.tmp / "absent-default-prompt.txt"
        with mock.patch.object(rp, "SHIPPED_PROMPT_PATH", absent):
            with self.assertRaises(rp.ReviewPolicyError) as ctx:
                rp.ReviewPolicy(
                    1024, 1, 240, 16384, 1536, 32768, 32768, 15.0, "low"
                )
        self.assertEqual(
            ctx.exception.label, "prompt file missing or unreadable"
        )

    def test_no_baked_in_instruction_literal_in_active_code(self) -> None:
        # The active batch module no longer carries the instruction.
        self.assertFalse(hasattr(batch_review, "BATCH_INSTRUCTION"))


class TimeoutOverrideValidationTests(unittest.TestCase):
    def test_valid_int_float_accepted(self) -> None:
        self.assertEqual(rp.validate_reviewer_timeout(7), 7.0)
        self.assertEqual(rp.validate_reviewer_timeout(7.5), 7.5)

    def test_invalid_values_rejected(self) -> None:
        for bad in (True, False, 0, -1, 0.0, float("inf"), float("nan"), 10**400, "x"):
            with self.assertRaises(rp.ReviewPolicyError, msg=repr(bad)):
                rp.validate_reviewer_timeout(bad)


class WireTests(unittest.TestCase):
    def test_default_wire_field_is_low(self) -> None:
        body = json.loads(build_request_body("m", "prompt"))
        self.assertEqual(body["reasoning"], {"effort": "low"})
        self.assertEqual(body["max_output_tokens"], 1536)
        self.assertIs(body["stream"], False)
        self.assertIs(body["store"], False)

    def test_nondefault_effort_and_tokens_reach_wire(self) -> None:
        policy = replace(
            rp.DEFAULT_POLICY,
            reasoning_effort="high",
            max_output_tokens=2048,
        )
        body = json.loads(build_request_body("m", "prompt", policy))
        self.assertEqual(body["reasoning"], {"effort": "high"})
        self.assertEqual(body["max_output_tokens"], 2048)

    def test_prompt_limit_from_policy(self) -> None:
        policy = replace(rp.DEFAULT_POLICY, max_prompt_codepoints=10)
        targets = prepare_targets(TEXT, ((6, 17, "presenetliv"),), ())
        self.assertIsNotNone(targets)
        self.assertIsNone(build_prompt(cast(tuple, targets), policy))
        self.assertIsNotNone(build_prompt(cast(tuple, targets), rp.DEFAULT_POLICY))

    def test_context_window_from_policy(self) -> None:
        # Long prefix: the window is exactly the configured code points.
        long_text = ("x" * 300) + " presenetliv"
        long_occurrences = ((301, 312, "presenetliv"),)
        default = prepare_targets(long_text, long_occurrences, ())
        assert default is not None
        self.assertEqual(len(default[0].before_target), 240)
        self.assertTrue(default[0].truncated_before)
        small = replace(rp.DEFAULT_POLICY, context_codepoints=3)
        targets = prepare_targets(long_text, long_occurrences, (), small)
        assert targets is not None
        self.assertEqual(len(targets[0].before_target), 3)
        self.assertTrue(targets[0].truncated_before)
        # Short prefix: bounded by the text start, never padded.
        short = prepare_targets(TEXT, ((6, 17, "presenetliv"),), ())
        assert short is not None
        self.assertEqual(len(short[0].before_target), 6)
        self.assertEqual(short[0].before_target, "To je ")
        self.assertFalse(short[0].truncated_before)

    def test_targets_per_call_from_policy(self) -> None:
        occurrences = _occurrences(TEXT)
        self.assertEqual(len(occurrences), 2)
        scaled = replace(rp.DEFAULT_POLICY, targets_per_call=1)
        self.assertIsNone(prepare_targets(TEXT, occurrences, (), scaled))
        # An explicitly wider capacity still fits both targets (the
        # shipped default is one target per call, owner steering
        # 2026-11-30).
        wider = replace(rp.DEFAULT_POLICY, targets_per_call=2)
        self.assertIsNotNone(prepare_targets(TEXT, occurrences, (), wider))

    def test_id_offset_keeps_ids_unique_across_batches(self) -> None:
        text = "a a a a a a"
        occurrences = _occurrences(text, "a")
        self.assertEqual(len(occurrences), 6)
        four = replace(rp.DEFAULT_POLICY, targets_per_call=4)
        first = prepare_targets(text, occurrences[:4], (), four, id_offset=0)
        second = prepare_targets(text, occurrences[4:], (), four, id_offset=4)
        assert first is not None and second is not None
        ids = [t.id for t in first] + [t.id for t in second]
        self.assertEqual(ids, ["t0", "t1", "t2", "t3", "t4", "t5"])


def _occurrences(text: str, word: str = "presenetliv") -> tuple[tuple[int, int, str], ...]:
    result: list[tuple[int, int, str]] = []
    start = text.find(word)
    while start != -1:
        result.append((start, start + len(word), word))
        start = text.find(word, start + 1)
    return tuple(result)


class RealEntrypointWiringTests(unittest.TestCase):
    """Actual proxy.main() constructor/main wiring boundary (order
    040-a, R3).  A malformed or invalid review configuration refuses
    startup at the named pre-bind point with a fixed content-free
    reason and no listener/model/corpus work; the real normal
    construction carries the SAME immutable policy instance to the real
    reviewer and the real engine, with the legacy environment timeout
    override validated equally before bind.

    Boundary label: constructor/main wiring with a real local bind on an
    owned ephemeral port and an intentionally stopped serve loop - not
    full network/model success; the secondary integration file owns
    full real-HTTP behavior."""

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.pandoc = configured
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        # A real index file keeps the environment a fully valid normal
        # startup except for the one invalid setting under test.
        self.index = self.tmp / "idx.sqlite"
        connection = sqlite3.connect(self.index)
        connection.executescript(
            """
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
                PRIMARY KEY(left_word,right_word,middle_word));
            """
        )
        connection.commit()
        connection.close()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _env(self, **extra: str) -> dict[str, str]:
        env = {
            "CONCEPT_INDEX": str(self.index),
            "CONCEPT_PANDOC": self.pandoc,
        }
        env.update(extra)
        return env

    @staticmethod
    def _prebind_guard(records: list[object], name: str) -> Callable[..., object]:
        # Named pre-bind boundary guard: any construction of the model
        # reviewer, the engine (corpus) or the server (listener/bind)
        # before the review policy is validated is a wiring failure.
        def guard(*args: object, **kwargs: object) -> None:
            records.append((args, kwargs))
            raise AssertionError(
                f"{name} constructed before the pre-bind review-policy boundary"
            )

        return guard

    def _expect_prebind_refusal(
        self, env: dict[str, str], fragment: str, must_not_contain: str
    ) -> None:
        reviewer_calls: list[object] = []
        engine_calls: list[object] = []
        server_calls: list[object] = []
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._prebind_guard(reviewer_calls, "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._prebind_guard(engine_calls, "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._prebind_guard(server_calls, "ConceptProxy"),
            ),
            self.assertRaises(SystemExit) as ctx,
        ):
            proxy.main()
        message = str(ctx.exception)
        self.assertIn(fragment, message)
        # No value echo of the invalid operator input.
        self.assertNotIn(must_not_contain, message)
        # No listener, model or corpus work at the named pre-bind point.
        self.assertEqual(reviewer_calls, [])
        self.assertEqual(engine_calls, [])
        self.assertEqual(server_calls, [])

    def test_malformed_config_refuses_startup_before_bind(self) -> None:
        bad = _write(
            self.tmp, "bad.toml", '[review]\nunknown_key = "sentinel-value"\n'
        )
        env = self._env(**{rp.REVIEW_CONFIG_ENV: str(bad)})
        self._expect_prebind_refusal(
            env, "review config: unknown key", "sentinel-value"
        )

    def test_invalid_legacy_timeout_refuses_startup_before_bind(self) -> None:
        env = self._env(CONCEPT_REVIEWER_TIMEOUT="sentinel-duration")
        self._expect_prebind_refusal(
            env, "CONCEPT_REVIEWER_TIMEOUT", "sentinel-duration"
        )

    def test_huge_legacy_timeout_refuses_startup_not_crash(self) -> None:
        huge = "1" + "0" * 400
        env = self._env(CONCEPT_REVIEWER_TIMEOUT=huge)
        self._expect_prebind_refusal(
            env, "CONCEPT_REVIEWER_TIMEOUT", huge
        )

    def test_missing_prompt_file_refuses_startup_before_bind(self) -> None:
        bad = _write(
            self.tmp,
            "bad-prompt.toml",
            '[review]\nprompt_file = "absent-sentinel-prompt.txt"\n',
        )
        env = self._env(**{rp.REVIEW_CONFIG_ENV: str(bad)})
        self._expect_prebind_refusal(
            env,
            "review config: prompt file missing or unreadable",
            "absent-sentinel-prompt",
        )

    def test_nondefault_policy_and_timeout_reach_engine_and_reviewer(
        self,
    ) -> None:
        # The loaded policy's instruction snapshot must survive the
        # normal main() dataclasses.replace(timeout_seconds=...) and
        # reach the same constructed reviewer instance (order 047-a,
        # requirements 2/3).
        wiring_prompt = _write(
            self.tmp,
            "wiring-prompt.txt",
            "Wiring SENTINEL-WORDING.\n",
        )
        config = _write(
            self.tmp,
            "nondefault.toml",
            "[review]\ncharacters_per_call = 512\ntimeout_seconds = 7.5\n"
            "review_max_concurrency = 2\n"
            f'prompt_file = "{wiring_prompt}"\n',
        )
        seen: dict[str, object] = {}
        created: list[proxy.ConceptProxy] = []
        reviewers: list[ResponsesReviewer] = []

        class Recorder(ResponsesReviewer):
            def __init__(
                self,
                base_url: str,
                model: str,
                timeout: float | None = None,
                api_key: str | None = None,
                profile: str | Path | None = None,
                policy: rp.ReviewPolicy = rp.DEFAULT_POLICY,
            ) -> None:
                super().__init__(
                    base_url,
                    model,
                    timeout=timeout,
                    api_key=api_key,
                    profile=profile,
                    policy=policy,
                )
                reviewers.append(self)

        class Port0Proxy(proxy.ConceptProxy):
            def __init__(
                self,
                address: tuple[str, int],
                upstream: str,
                engine: proxy.RepairEngine,
                timeout: float = 30.0,
                trace_dir: Path | None = None,
                usage_observer: (
                    Callable[[dict[str, object]], None] | None
                ) = None,
                *,
                header_timeout: float = proxy.MAIN_HEADER_TIMEOUT_SECONDS,
                client_timeout: float = proxy.CLIENT_REQUEST_TIMEOUT_SECONDS,
                delivery_timeout: float = proxy.CLIENT_DELIVERY_TIMEOUT_SECONDS,
                setup_timeout: float = proxy.MAIN_SETUP_TIMEOUT_SECONDS,
                passthrough_mode: bool = False,
            ) -> None:
                # The real constructor binds an owned ephemeral port
                # (never a fixed service port); the stopped serve loop
                # lets main() run its real owning close.
                super().__init__(
                    ("127.0.0.1", 0),
                    upstream,
                    engine,
                    timeout=timeout,
                    trace_dir=trace_dir,
                    usage_observer=usage_observer,
                    header_timeout=header_timeout,
                    client_timeout=client_timeout,
                    delivery_timeout=delivery_timeout,
                    setup_timeout=setup_timeout,
                    passthrough_mode=passthrough_mode,
                )
                seen["engine"] = engine
                created.append(self)

            def serve_forever(self, poll_interval: float = 0.5) -> None:
                return

        env = self._env(
            **{
                rp.REVIEW_CONFIG_ENV: str(config),
                "CONCEPT_REVIEWER_TIMEOUT": "9.25",
            }
        )
        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(proxy, "ResponsesReviewer", Recorder),
            mock.patch.object(proxy, "ConceptProxy", Port0Proxy),
        ):
            self.assertEqual(proxy.main(), 0)

        self.assertEqual(len(created), 1)
        self.assertEqual(len(reviewers), 1)
        server = created[0]
        # Actual local bind on the owned ephemeral port, never the fixed
        # default service port.
        self.assertEqual(server.server_address[0], "127.0.0.1")
        self.assertGreater(server.server_address[1], 1024)
        self.assertNotEqual(server.server_address[1], 18024)
        # The real constructed instances, observed transparently before
        # the stopped serve loop: the server holds exactly the recorded
        # engine, and that engine's reviewer is exactly the recorded
        # reviewer instance.
        self.assertIs(server.engine, seen["engine"])
        # Order 051-a, R4: main() wraps the route reviewer in the
        # process-wide slot bound; the engine holds exactly that
        # wrapper, and the wrapper holds exactly the recorded route
        # reviewer (the historical structural interface is kept by
        # pass-through).
        wrapped = server.engine.reviewer
        self.assertIsInstance(wrapped, proxy.SlotLimitedReviewer)
        reviewer = cast(ResponsesReviewer, wrapped.inner)
        self.assertIs(reviewer, reviewers[0])
        # Order 051-a, R4: the NON-DEFAULT process-wide slot limit
        # reached the real wrapper's pool, equal to the same policy
        # value the reviewer holds.
        self.assertEqual(reviewer.policy.review_max_concurrency, 2)
        self.assertEqual(wrapped.pool.limit, 2)
        # The environment override wins over the file (9.25 > 7.5) and
        # the file value (512) reached the real runtime; a dropped file
        # or environment setting changes one of these assertions.
        self.assertEqual(reviewer.timeout, 9.25)
        self.assertEqual(reviewer.policy.characters_per_call, 512)
        self.assertEqual(reviewer.policy.timeout_seconds, 9.25)
        self.assertEqual(reviewer.policy.reasoning_effort, "low")
        # The SAME immutable policy instance reaches engine and
        # reviewer (order 040-a interface checkpoint).
        self.assertIs(server.engine.policy, reviewer.policy)
        self.assertIsNot(server.engine.policy, rp.DEFAULT_POLICY)
        # Order 047-a: the external instruction snapshot survived the
        # replace() and is what the real reviewer sends.
        self.assertEqual(reviewer.policy.prompt_file, str(wiring_prompt))
        self.assertEqual(reviewer.policy.prompt_text, "Wiring SENTINEL-WORDING.")
        built = build_prompt(
            (prepare_targets(TEXT, ((6, 17, "presenetliv"),), ())[0],),
            reviewer.policy,
        )
        self.assertIsNotNone(built)
        self.assertTrue(cast(str, built).startswith("Wiring SENTINEL-WORDING.\n{"))


class ProtectionPolicyWiringTests(unittest.TestCase):
    """Order 048-a R1/R2: ONE decoded selected-file snapshot feeds both
    strict parsers; absent sections/keys keep the all-true defaults;
    unknown sections/keys and non-boolean values are refused with fixed
    content-free details that never echo the offending name."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_shipped_file_parses_all_true(self) -> None:
        policy = pp.load_protection_policy()
        self.assertEqual(policy, pp.DEFAULT_PROTECTION_POLICY)
        self.assertEqual(len(vars(policy)), 25)
        self.assertTrue(all(value is True for value in vars(policy).values()))

    def test_absent_sections_and_keys_keep_all_true(self) -> None:
        self.assertEqual(
            pp.parse_protection_policy_document(
                {"review": {"targets_per_call": 7}}
            ),
            pp.DEFAULT_PROTECTION_POLICY,
        )
        path = _write(self.tmp, "review-only.toml", "[review]\ntargets_per_call = 7\n")
        self.assertEqual(
            pp.load_protection_policy(path), pp.DEFAULT_PROTECTION_POLICY
        )

    def test_unknown_section_refused_without_echo(self) -> None:
        path = _write(self.tmp, "bad.toml", "[review]\n\n[attacker-section]\nx = 1\n")
        with self.assertRaises(pp.ProtectionPolicyError) as ctx:
            pp.load_protection_policy(path)
        self.assertEqual(ctx.exception.reason, "unknown section")
        self.assertEqual(
            ctx.exception.detail,
            # Order 050-a: the optional [coleslaw] sibling (parsed by its
            # own loader) joins the documented allowed section names;
            # order 051-a adds the [grammar] and [foreign] siblings,
            # order 053-a adds the [display] sibling.
            "only the review, display, gams, coleslaw, grammar, foreign,"
            " repair and protection tables are allowed",
        )
        self.assertNotIn("attacker-section", str(ctx.exception))

    def test_unknown_repair_key_refused_without_echo(self) -> None:
        path = _write(self.tmp, "bad.toml", "[repair]\nenabled = true\nextra-key = 1\n")
        with self.assertRaises(pp.ProtectionPolicyError) as ctx:
            pp.load_protection_policy(path)
        self.assertEqual(ctx.exception.reason, "unknown key")
        self.assertEqual(
            ctx.exception.detail, "[repair] accepts only the enabled key"
        )
        self.assertNotIn("extra-key", str(ctx.exception))

    def test_unknown_protection_key_refused_without_echo(self) -> None:
        path = _write(
            self.tmp, "bad.toml", "[protection]\nurls = true\nattacker-key = 1\n"
        )
        with self.assertRaises(pp.ProtectionPolicyError) as ctx:
            pp.load_protection_policy(path)
        self.assertEqual(ctx.exception.reason, "unknown key")
        self.assertEqual(
            ctx.exception.detail,
            "[protection] accepts only the documented protection keys",
        )
        self.assertNotIn("attacker-key", str(ctx.exception))

    def test_non_boolean_values_refused(self) -> None:
        bodies = (
            "[repair]\nenabled = 1\n",
            "[repair]\nenabled = 0\n",
            "[repair]\nenabled = 'true'\n",
            "[protection]\nurls = 'true'\n",
            "[protection]\nurls = 1\n",
        )
        for index, body in enumerate(bodies):
            path = _write(self.tmp, f"bad-{index}.toml", body)
            with self.assertRaises(pp.ProtectionPolicyError) as ctx:
                pp.load_protection_policy(path)
            self.assertEqual(ctx.exception.reason, "wrong type")

    def test_explicit_false_honored_rest_default_true(self) -> None:
        path = _write(
            self.tmp,
            "partial.toml",
            "[repair]\nenabled = true\n\n[protection]\npaths = false\n",
        )
        policy = pp.load_protection_policy(path)
        self.assertFalse(policy.paths)
        self.assertTrue(policy.urls)
        self.assertTrue(policy.pandoc_parsing)
        self.assertTrue(policy.repair_enabled)

    def test_review_table_accepted_but_never_read(self) -> None:
        document = {"review": {"targets_per_call": 7}, "repair": {"enabled": False}}
        policy = pp.parse_protection_policy_document(document)
        self.assertFalse(policy.repair_enabled)
        self.assertTrue(policy.urls)

    def test_single_decoded_document_feeds_both_strict_parsers(self) -> None:
        # The selected file is decoded ONCE and the same document object
        # is parsed strictly by both loaders, exactly as main() wires it.
        path = _write(
            self.tmp,
            "wiring.toml",
            "[review]\ntargets_per_call = 9\n\n"
            "[repair]\nenabled = true\n\n"
            "[protection]\nrelative_paths = false\n",
        )
        document = rp.load_config_document(path)
        review = rp.load_review_policy(document=document)
        protection = pp.load_protection_policy(document=document)
        self.assertEqual(review.targets_per_call, 9)
        self.assertFalse(protection.relative_paths)
        self.assertTrue(protection.urls)

        class _PassiveReviewer:
            def review(self, sentence: str, target: str, variant: str = "frozen-v1") -> object:
                raise AssertionError("reviewer must not be called")

            def review_batch(self, sentence: str, targets: object) -> object:
                raise AssertionError("reviewer must not be called")

        # main() replaces the parsed review policy (timeout override) and
        # then constructs the engine with the SAME protection snapshot
        # instance parsed from the one decoded document.
        replaced_policy = replace(review, timeout_seconds=12.5)
        self.assertEqual(replaced_policy.timeout_seconds, 12.5)
        self.assertEqual(replaced_policy.targets_per_call, 9)
        engine = proxy.RepairEngine(
            self.tmp / "absent.sqlite",
            _PassiveReviewer(),  # type: ignore[arg-type]
            policy=replaced_policy,
            protection=protection,
        )
        self.assertIs(engine.protection, protection)
        self.assertFalse(engine.protection.relative_paths)

    def test_pandoc_startup_qualified_when_on(self) -> None:
        # Control: with the shipped all-true selection, a missing binary
        # still fails the mandatory startup qualification BEFORE any
        # proxy construction.
        built: list[bool] = []

        class _ProbeProxy(proxy.ConceptProxy):
            def __init__(self, *args: object, **kwargs: object) -> None:
                built.append(True)
                raise AssertionError("proxy must not be built")

        env = {
            "CONCEPT_PANDOC": str(self.tmp / "missing"),
            "CONCEPT_INDEX": str(self.tmp / "absent.sqlite"),
        }
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(proxy, "ConceptProxy", _ProbeProxy), \
                self.assertRaises(SystemExit) as ctx:
            proxy.main()
        self.assertIn("pandoc startup failure", str(ctx.exception))
        self.assertEqual(built, [])

    def test_pandoc_parsing_off_skips_startup_qualification(self) -> None:
        # The SAME missing binary: with pandoc_parsing = false the
        # startup gate is skipped - main() proceeds to proxy
        # construction without resolving, checking or running Pandoc
        # (order 048-a, R3).
        config = _write(
            self.tmp,
            "pandoc-off.toml",
            "[review]\n\n[protection]\npandoc_parsing = false\n",
        )

        class _ReachedConstruction(Exception):
            pass

        class _ProbeProxy(proxy.ConceptProxy):
            def __init__(self, *args: object, **kwargs: object) -> None:
                raise _ReachedConstruction()

        env = {
            "CONCEPT_PANDOC": str(self.tmp / "missing"),
            "CONCEPT_INDEX": str(self.tmp / "absent.sqlite"),
            "CONCEPT_CONFIG": str(config),
        }
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(proxy, "ConceptProxy", _ProbeProxy):
            with self.assertRaises(_ReachedConstruction):
                proxy.main()




# ---------------------------------------------------------------------------
# Order 049-a: optional single-target GaMS reviewer selection
# ---------------------------------------------------------------------------


class GamsSelectionTests(unittest.TestCase):
    """Strict [gams] selection parsing and enabled validation (049-a R1).

    Disabled by default: older files without the section keep the
    existing Qwen flow unchanged.  Enabled requires the explicit valid
    HTTP(S) base ending /v1 (no userinfo/query/fragment), a nonblank
    model alias and targets_per_call = 1, all with fixed content-free
    refusals that never echo a value or credential.
    """

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    @staticmethod
    def _doc(
        review: dict[str, object] | None = None,
        gams: dict[str, object] | None = None,
    ) -> dict[str, object]:
        document: dict[str, object] = {"review": review if review is not None else {}}
        if gams is not None:
            document["gams"] = gams
        return document

    def test_absent_section_is_disabled_default(self) -> None:
        self.assertEqual(
            rp.parse_gams_policy_document({"review": {}}),
            rp.GamsPolicy(enabled=False, base_url="", model=""),
        )

    def test_explicit_disabled_default_values(self) -> None:
        self.assertEqual(
            rp.parse_gams_policy_document(
                self._doc(gams={"enabled": False, "base_url": "", "model": ""})
            ),
            rp.GamsPolicy(enabled=False, base_url="", model=""),
        )

    def test_shipped_file_selects_disabled_gams(self) -> None:
        document = rp.load_config_document()
        gams = rp.parse_gams_policy_document(document)
        self.assertFalse(gams.enabled)
        rp.validate_gams_selection(gams, rp.DEFAULT_POLICY)

    def test_unknown_gams_key_refused_without_echo(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_gams_policy_document(self._doc(gams={"enabled": False, "api-key": "sentinel"}))
        self.assertEqual(ctx.exception.label, "unknown key")
        self.assertNotIn("api-key", str(ctx.exception))
        self.assertNotIn("sentinel", str(ctx.exception))

    def test_non_table_gams_section_refused(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_gams_policy_document(self._doc(gams="sentinel"))  # type: ignore[dict-item]
        self.assertEqual(ctx.exception.label, "wrong type")

    def test_enabled_must_be_exact_bool(self) -> None:
        for bad in (1, 0, "true", None):
            with self.subTest(value=bad), self.assertRaises(rp.ReviewPolicyError) as ctx:
                rp.parse_gams_policy_document(self._doc(gams={"enabled": bad}))
            self.assertEqual(ctx.exception.label, "wrong type")

    def test_base_url_and_model_must_be_strings(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError):
            rp.parse_gams_policy_document(self._doc(gams={"base_url": 5}))
        with self.assertRaises(rp.ReviewPolicyError):
            rp.parse_gams_policy_document(self._doc(gams={"model": True}))

    def test_disabled_invalid_values_stay_inert(self) -> None:
        # Content rules are enforced only when enabled; a disabled
        # section with a nonempty placeholder URL still selects the
        # Qwen flow.
        gams = rp.parse_gams_policy_document(
            self._doc(gams={"enabled": False, "base_url": "not-a-url", "model": "  "})
        )
        rp.validate_gams_selection(gams, rp.DEFAULT_POLICY)
        self.assertFalse(gams.enabled)

    def test_enabled_requires_valid_http_v1_base(self) -> None:
        valid = ("http://127.0.0.1:8642/v1", "https://gams.example.net/v1")
        for base in valid:
            with self.subTest(base=base):
                gams = rp.parse_gams_policy_document(
                    self._doc(gams={"enabled": True, "base_url": base, "model": "gams-12b"})
                )
                rp.validate_gams_selection(gams, rp.DEFAULT_POLICY)
        invalid = {
            "no-scheme": "127.0.0.1:8642/v1",
            "other-scheme": "ftp://host/v1",
            "no-host": "http:///v1",
            "no-v1": "http://host",
            "trailing-slash": "http://host/v1/",
            "prefix-v1": "http://host/v1x",
            "userinfo": "http://user:pass@host/v1",
            "query": "http://host/v1?x=1",
            "fragment": "http://host/v1#f",
            "blank": "   ",
        }
        for name, base in invalid.items():
            with self.subTest(case=name), self.assertRaises(rp.ReviewPolicyError) as ctx:
                gams = rp.parse_gams_policy_document(
                    self._doc(gams={"enabled": True, "base_url": base, "model": "gams-12b"})
                )
                rp.validate_gams_selection(gams, rp.DEFAULT_POLICY)
            self.assertEqual(ctx.exception.label, "invalid base url")
            if base.strip():
                self.assertNotIn(base.strip(), str(ctx.exception))

    def test_enabled_requires_nonblank_model(self) -> None:
        for model in ("", "   "):
            with self.subTest(model=model), self.assertRaises(rp.ReviewPolicyError) as ctx:
                gams = rp.parse_gams_policy_document(
                    self._doc(gams={"enabled": True, "base_url": "http://host/v1", "model": model})
                )
                rp.validate_gams_selection(gams, rp.DEFAULT_POLICY)
            self.assertEqual(ctx.exception.label, "wrong type")
            self.assertIn("[gams]model", str(ctx.exception))

    def test_enabled_requires_single_target_policy(self) -> None:
        policy = replace(rp.DEFAULT_POLICY, targets_per_call=4)
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            gams = rp.parse_gams_policy_document(
                self._doc(
                    review={"targets_per_call": 4},
                    gams={"enabled": True, "base_url": "http://host/v1", "model": "gams-12b"},
                )
            )
            rp.validate_gams_selection(gams, policy)
        self.assertEqual(ctx.exception.label, "invalid bound")
        self.assertIn("targets_per_call = 1", str(ctx.exception))

    def test_load_gams_policy_from_file(self) -> None:
        path = _write(
            self.tmp,
            "gams.toml",
            "[review]\n[gams]\nenabled = true\n"
            "base_url = \"http://127.0.0.1:8642/v1\"\n"
            "model = \"gams-12b\"\n",
        )
        gams = rp.load_gams_policy(path)
        self.assertTrue(gams.enabled)
        self.assertEqual(gams.base_url, "http://127.0.0.1:8642/v1")
        self.assertEqual(gams.model, "gams-12b")
        # SAME decoded snapshot as the review/protection parsers.
        document = rp.load_config_document(path)
        self.assertEqual(
            rp.parse_gams_policy_document(document), gams
        )
        self.assertEqual(
            pp.parse_protection_policy_document(document),
            pp.DEFAULT_PROTECTION_POLICY,
        )


class GamsEntrypointWiringTests(unittest.TestCase):
    """Actual proxy.main() GaMS wiring boundary (order 049-a, R1/R5).

    Enabled [gams] selects the GaMS reviewer with the SAME effective
    policy instance and ONLY the GAMS_API_KEY environment value (absent
    means no Authorization key, never the Qwen/profile/client key);
    invalid enabled selections refuse startup at the named pre-bind
    point with a fixed content-free reason and no listener/model/corpus
    work; disabled keeps the existing Qwen flow.
    """

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.pandoc = configured
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.index = self.tmp / "idx.sqlite"
        connection = sqlite3.connect(self.index)
        connection.executescript(
            """
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
                PRIMARY KEY(left_word,right_word,middle_word));
            """
        )
        connection.commit()
        connection.close()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _env(self, **extra: str) -> dict[str, str]:
        env = {"CONCEPT_INDEX": str(self.index), "CONCEPT_PANDOC": self.pandoc}
        env.update(extra)
        return env

    @staticmethod
    def _construction_guard(records: list[object], name: str) -> Callable[..., object]:
        def guard(*args: object, **kwargs: object) -> None:
            records.append((args, kwargs))
            raise AssertionError(f"{name} constructed under the wiring test")

        return guard

    def _expect_prebind_refusal(
        self, env: dict[str, str], fragment: str, must_not_contain: str
    ) -> None:
        gams_calls: list[object] = []
        reviewer_calls: list[object] = []
        engine_calls: list[object] = []
        server_calls: list[object] = []
        import gams_reviewer

        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(
                gams_reviewer,
                "GamsReviewer",
                self._construction_guard(gams_calls, "GamsReviewer"),
            ),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard(reviewer_calls, "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard(engine_calls, "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard(server_calls, "ConceptProxy"),
            ),
            self.assertRaises(SystemExit) as ctx,
        ):
            proxy.main()
        message = str(ctx.exception)
        self.assertIn(fragment, message)
        self.assertNotIn(must_not_contain, message)
        self.assertEqual(gams_calls, [])
        self.assertEqual(reviewer_calls, [])
        self.assertEqual(engine_calls, [])
        self.assertEqual(server_calls, [])

    def _gams_toml(self, review: str = "") -> Path:
        return _write(
            self.tmp,
            "gams-policy.toml",
            "[review]\n"
            + review
            + "[gams]\nenabled = true\n"
            + "base_url = \"http://127.0.0.1:8642/v1\"\n"
            + "model = \"gams-12b\"\n",
        )

    def test_enabled_gams_selects_gams_reviewer_with_only_gams_key(self) -> None:
        import gams_reviewer

        gams_calls: list[object] = []
        reviewer_calls: list[object] = []
        server_calls: list[object] = []

        class _Recorder:
            def __init__(self, *args: object, **kwargs: object) -> None:
                gams_calls.append((args, kwargs))
                raise AssertionError("GamsReviewer constructed under the wiring test")

        with (
            mock.patch.dict(
                os.environ,
                self._env(
                    **{
                        rp.REVIEW_CONFIG_ENV: str(self._gams_toml()),
                        "GAMS_API_KEY": "fake-gams-key",
                        "QWEN_API_KEY": "fake-qwen-key",
                        "CONCEPT_REVIEWER_PROFILE": "",
                    }
                ),
                clear=True,
            ),
            mock.patch.object(gams_reviewer, "GamsReviewer", _Recorder),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard(reviewer_calls, "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard(reviewer_calls, "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard(server_calls, "ConceptProxy"),
            ),
            self.assertRaises(AssertionError),
        ):
            proxy.main()
        self.assertEqual(len(gams_calls), 1)
        args, kwargs = gams_calls[0]  # type: ignore[misc]
        self.assertEqual(args, ("http://127.0.0.1:8642/v1", "gams-12b"))
        # Isolated credential: ONLY the GAMS_API_KEY value; the Qwen key
        # and profile are never read or forwarded on this route.
        self.assertEqual(kwargs.get("api_key"), "fake-gams-key")
        self.assertNotIn("fake-qwen-key", str(kwargs))
        policy = kwargs.get("policy")
        self.assertIsInstance(policy, rp.ReviewPolicy)
        self.assertEqual(policy.targets_per_call, 1)
        # The Qwen route and the listener were never reached.
        self.assertEqual(reviewer_calls, [])
        self.assertEqual(server_calls, [])

    def test_enabled_gams_missing_prompt_file_does_not_refuse_startup(self) -> None:
        # Order 049-a R1: the GaMS route never sends the reviewer
        # instruction text, so the instruction file must NOT be read
        # for this route - a missing prompt file (and a smaller prompt
        # bound) must not refuse GaMS startup, while the [review]
        # table is still strictly parsed from the same snapshot.
        import gams_reviewer

        gams_calls: list[object] = []
        reviewer_calls: list[object] = []
        server_calls: list[object] = []

        class _Recorder:
            def __init__(self, *args: object, **kwargs: object) -> None:
                gams_calls.append((args, kwargs))
                raise AssertionError("GamsReviewer constructed under the wiring test")

        config = self._gams_toml("max_prompt_codepoints = 16\n")
        absent = self.tmp / "absent-gams-prompt.txt"
        with (
            mock.patch.dict(
                os.environ,
                self._env(**{rp.REVIEW_CONFIG_ENV: str(config)}),
                clear=True,
            ),
            mock.patch.object(rp, "SHIPPED_PROMPT_PATH", absent),
            mock.patch.object(gams_reviewer, "GamsReviewer", _Recorder),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard(reviewer_calls, "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard(reviewer_calls, "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard(server_calls, "ConceptProxy"),
            ),
            self.assertRaises(AssertionError),
        ):
            proxy.main()
        self.assertEqual(len(gams_calls), 1)
        args, kwargs = gams_calls[0]  # type: ignore[misc]
        self.assertEqual(args, ("http://127.0.0.1:8642/v1", "gams-12b"))
        policy = kwargs.get("policy")
        self.assertIsInstance(policy, rp.ReviewPolicy)
        # The [review] table values still flow; the instruction
        # snapshot is empty (never read on this route).
        self.assertEqual(policy.max_prompt_codepoints, 16)
        self.assertEqual(policy.prompt_text, "")
        self.assertEqual(reviewer_calls, [])
        self.assertEqual(server_calls, [])

    def test_enabled_gams_without_key_selects_gams_reviewer_keyless(self) -> None:
        import gams_reviewer

        gams_calls: list[object] = []

        class _Recorder:
            def __init__(self, *args: object, **kwargs: object) -> None:
                gams_calls.append((args, kwargs))
                raise AssertionError("GamsReviewer constructed under the wiring test")

        with (
            mock.patch.dict(
                os.environ,
                self._env(
                    **{
                        rp.REVIEW_CONFIG_ENV: str(self._gams_toml()),
                        "QWEN_API_KEY": "fake-qwen-key",
                    }
                ),
                clear=True,
            ),
            mock.patch.object(gams_reviewer, "GamsReviewer", _Recorder),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard([], "ResponsesReviewer"),
            ),
            mock.patch.object(proxy, "RepairEngine", self._construction_guard([], "RepairEngine")),
            mock.patch.object(proxy, "ConceptProxy", self._construction_guard([], "ConceptProxy")),
            self.assertRaises(AssertionError),
        ):
            proxy.main()
        self.assertEqual(len(gams_calls), 1)
        _args, kwargs = gams_calls[0]  # type: ignore[misc]
        # Absent GAMS_API_KEY means NO Authorization key - never the
        # Qwen key.
        self.assertEqual(kwargs.get("api_key"), None)
        self.assertNotIn("fake-qwen-key", str(kwargs))

    def test_enabled_gams_invalid_base_refuses_before_bind(self) -> None:
        bad = _write(
            self.tmp,
            "bad-gams.toml",
            "[review]\n[gams]\nenabled = true\n"
            "base_url = \"http://127.0.0.1:8642/sentinel\"\n"
            "model = \"gams-12b\"\n",
        )
        self._expect_prebind_refusal(
            self._env(**{rp.REVIEW_CONFIG_ENV: str(bad)}),
            "review config: invalid base url",
            "sentinel",
        )

    def test_enabled_gams_blank_model_refuses_before_bind(self) -> None:
        bad = _write(
            self.tmp,
            "blank-model.toml",
            "[review]\n[gams]\nenabled = true\n"
            "base_url = \"http://127.0.0.1:8642/v1\"\n"
            "model = \"\"\n",
        )
        self._expect_prebind_refusal(
            self._env(**{rp.REVIEW_CONFIG_ENV: str(bad)}),
            "review config: wrong type",
            "gams-12b",
        )

    def test_enabled_gams_multi_target_refuses_before_bind(self) -> None:
        bad = self._gams_toml(review="targets_per_call = 4\n")
        self._expect_prebind_refusal(
            self._env(**{rp.REVIEW_CONFIG_ENV: str(bad)}),
            "review config: invalid bound",
            "gams-12b",
        )

    def test_disabled_gams_keeps_qwen_flow(self) -> None:
        reviewer_calls: list[object] = []
        server_calls: list[object] = []

        class _QwenRecorder:
            def __init__(self, *args: object, **kwargs: object) -> None:
                reviewer_calls.append((args, kwargs))
                raise AssertionError("ResponsesReviewer constructed under the wiring test")

        toml = _write(
            self.tmp,
            "disabled-gams.toml",
            "[review]\n[gams]\nenabled = false\nbase_url = \"\"\nmodel = \"\"\n",
        )
        with (
            mock.patch.dict(
                os.environ,
                self._env(
                    **{
                        rp.REVIEW_CONFIG_ENV: str(toml),
                        "QWEN_API_KEY": "fake-qwen-key",
                        "GAMS_API_KEY": "fake-gams-key",
                    }
                ),
                clear=True,
            ),
            mock.patch.object(proxy, "ResponsesReviewer", _QwenRecorder),
            mock.patch.object(proxy, "RepairEngine", self._construction_guard([], "RepairEngine")),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard(server_calls, "ConceptProxy"),
            ),
            self.assertRaises(AssertionError),
        ):
            proxy.main()
        self.assertEqual(len(reviewer_calls), 1)
        _args, kwargs = reviewer_calls[0]  # type: ignore[misc]
        # The existing Qwen route: no explicit api_key is passed on the
        # Qwen flow (its established environment behavior is unchanged),
        # and no GaMS material leaks into the Qwen construction.
        self.assertNotIn("api_key", kwargs)
        self.assertNotIn("fake-gams-key", str(kwargs))
        self.assertEqual(server_calls, [])

class ColeslawSelectionTests(unittest.TestCase):
    """Strict [coleslaw] selection parsing and enabled validation
    (order 050-a, R3).

    Disabled by default: older files without the section never consult
    an aggregate index.  Enabled requires the GaMS reviewer to be
    enabled and an explicit index file name, all with fixed
    content-free refusals that never echo a value or credential.
    """

    @staticmethod
    def _doc(
        review: dict[str, object] | None = None,
        gams: dict[str, object] | None = None,
        coleslaw: dict[str, object] | None = None,
    ) -> dict[str, object]:
        document: dict[str, object] = {"review": review if review is not None else {}}
        if gams is not None:
            document["gams"] = gams
        if coleslaw is not None:
            document["coleslaw"] = coleslaw
        return document

    def test_absent_section_is_disabled_default(self) -> None:
        self.assertEqual(
            rp.parse_coleslaw_policy_document({"review": {}}),
            rp.ColeslawPolicy(enabled=False, index_path=""),
        )

    def test_explicit_disabled_default_values(self) -> None:
        self.assertEqual(
            rp.parse_coleslaw_policy_document(
                self._doc(coleslaw={"enabled": False, "index_path": ""})
            ),
            rp.ColeslawPolicy(enabled=False, index_path=""),
        )

    def test_valid_enabled_pair_accepts(self) -> None:
        document = self._doc(
            gams={
                "enabled": True,
                "base_url": "http://127.0.0.1:8642/v1",
                "model": "gams-12b",
            },
            coleslaw={"enabled": True, "index_path": "/srv/coleslaw.db"},
        )
        coleslaw = rp.parse_coleslaw_policy_document(document)
        gams = rp.parse_gams_policy_document(document)
        self.assertEqual(
            coleslaw, rp.ColeslawPolicy(enabled=True, index_path="/srv/coleslaw.db")
        )
        rp.validate_coleslaw_selection(coleslaw, gams)  # must not raise

    def test_enabled_without_gams_refused_before_bind(self) -> None:
        coleslaw = rp.parse_coleslaw_policy_document(
            self._doc(coleslaw={"enabled": True, "index_path": "/srv/coleslaw.db"})
        )
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_coleslaw_selection(coleslaw, rp.GamsPolicy())
        self.assertEqual(ctx.exception.label, "missing gams")
        self.assertIn("[gams]enabled = true", str(ctx.exception))
        self.assertNotIn("/srv/coleslaw.db", str(ctx.exception))

    def test_enabled_with_blank_index_path_refused(self) -> None:
        coleslaw = rp.parse_coleslaw_policy_document(
            self._doc(coleslaw={"enabled": True, "index_path": "   "})
        )
        gams = rp.GamsPolicy(
            enabled=True, base_url="http://127.0.0.1:8642/v1", model="gams-12b"
        )
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_coleslaw_selection(coleslaw, gams)
        self.assertEqual(ctx.exception.label, "wrong type")
        self.assertIn("index_path", str(ctx.exception))

    def test_disabled_with_blank_index_path_is_inert(self) -> None:
        coleslaw = rp.parse_coleslaw_policy_document(
            self._doc(coleslaw={"enabled": False, "index_path": ""})
        )
        rp.validate_coleslaw_selection(coleslaw, rp.GamsPolicy())  # inert

    def test_enabled_wrong_type_refused(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_coleslaw_policy_document(
                self._doc(coleslaw={"enabled": 1, "index_path": "/srv/x.db"})
            )
        self.assertEqual(ctx.exception.label, "wrong type")
        self.assertNotIn("1", str(ctx.exception.detail))

    def test_index_path_wrong_type_refused(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_coleslaw_policy_document(
                self._doc(coleslaw={"enabled": True, "index_path": 7})
            )
        self.assertEqual(ctx.exception.label, "wrong type")
        self.assertNotIn("7", str(ctx.exception.detail))

    def test_unknown_key_refused_without_echo(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_coleslaw_policy_document(
                self._doc(coleslaw={"enabled": False, "attacker-key": "x"})
            )
        self.assertEqual(ctx.exception.label, "unknown key")
        self.assertNotIn("attacker-key", str(ctx.exception))

    def test_non_table_section_refused(self) -> None:
        document = self._doc()
        document["coleslaw"] = "enabled"  # type: ignore[assignment]
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_coleslaw_policy_document(document)
        self.assertEqual(ctx.exception.label, "wrong type")

    def test_shipped_file_stays_disabled_and_loads(self) -> None:
        document = rp.load_config_document(rp.SHIPPED_CONFIG_PATH)
        self.assertEqual(
            rp.parse_coleslaw_policy_document(document),
            rp.ColeslawPolicy(enabled=False, index_path=""),
        )
        # The SAME snapshot still feeds the other parsers unchanged.
        rp.parse_gams_policy_document(document)
        rp.parse_review_policy_document(document, include_instruction=False)

    def test_same_snapshot_accepts_all_four_siblings(self) -> None:
        document = self._doc(
            gams={"enabled": False, "base_url": "", "model": ""},
            coleslaw={"enabled": False, "index_path": ""},
        )
        rp.parse_review_policy_document(document, include_instruction=False)
        rp.parse_gams_policy_document(document)
        rp.parse_coleslaw_policy_document(document)
        pp.parse_protection_policy_document(document)

    def test_load_coleslaw_policy_from_file(self) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="coleslaw-policy-"))
        try:
            path = _write(
                tmp,
                "coleslaw.toml",
                "[review]\n"
                "[coleslaw]\n"
                "enabled = true\n"
                'index_path = "/srv/coleslaw.db"\n',
            )
            coleslaw = rp.load_coleslaw_policy(path)
            self.assertEqual(
                coleslaw, rp.ColeslawPolicy(enabled=True, index_path="/srv/coleslaw.db")
            )
        finally:
            shutil.rmtree(tmp)


class ColeslawEntrypointWiringTests(unittest.TestCase):
    """Actual proxy.main() [coleslaw] wiring boundary (order 050-a,
    R3/R5).

    Enabled [coleslaw] opens the index ONCE and schema-validates it
    before any bind (clear startup failure on an incompatible or
    missing index, no fallback), requires the GaMS route, and passes
    the one instance to the RepairEngine; disabled (including the
    shipped file) never constructs an index.
    """

    def setUp(self) -> None:
        configured = os.environ.get("CONCEPT_PANDOC", "").strip()
        if not configured:
            raise unittest.SkipTest("qualified CONCEPT_PANDOC not configured")
        self.pandoc = configured
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.index = self.tmp / "idx.sqlite"
        connection = sqlite3.connect(self.index)
        connection.executescript(
            """
            CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE unigram (word TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE bigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE trigram (phrase TEXT PRIMARY KEY, count INTEGER NOT NULL);
            CREATE TABLE middle (left_word TEXT, right_word TEXT, middle_word TEXT, count INTEGER,
                PRIMARY KEY(left_word,right_word,middle_word));
            """
        )
        connection.commit()
        connection.close()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _env(self, **extra: str) -> dict[str, str]:
        env = {"CONCEPT_INDEX": str(self.index), "CONCEPT_PANDOC": self.pandoc}
        env.update(extra)
        return env

    @staticmethod
    def _construction_guard(records: list[object], name: str) -> Callable[..., object]:
        def guard(*args: object, **kwargs: object) -> None:
            records.append((args, kwargs))
            raise AssertionError(f"{name} constructed under the wiring test")

        return guard

    def _valid_index_file(self) -> Path:
        import coleslaw_index

        path = self.tmp / "coleslaw-ok.db"
        connection = sqlite3.connect(path)
        connection.executescript(
            "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);"
            "CREATE TABLE word_stats (form TEXT PRIMARY KEY, occurrences INTEGER,"
            " documents INTEGER, groups INTEGER, upos TEXT, lemma TEXT, cng TEXT);"
            "CREATE TABLE pair_stats (left_form TEXT, right_form TEXT,"
            " occurrences INTEGER, documents INTEGER, left_lemma TEXT,"
            " right_lemma TEXT, cng TEXT);"
        )
        connection.execute(
            "INSERT INTO meta VALUES ('index_format', ?), ('schema_version', ?)",
            (
                coleslaw_index.COLESLAW_INDEX_FORMAT,
                str(coleslaw_index.COLESLAW_SCHEMA_VERSION),
            ),
        )
        connection.commit()
        connection.close()
        return path

    def _gams_coleslaw_toml(
        self, gams_enabled: bool = True, index_path: str = ""
    ) -> Path:
        return _write(
            self.tmp,
            "gams-coleslaw.toml",
            "[review]\n"
            f"[gams]\nenabled = {str(gams_enabled).lower()}\n"
            'base_url = "http://127.0.0.1:8642/v1"\n'
            'model = "gams-12b"\n'
            f"[coleslaw]\nenabled = true\nindex_path = {index_path!r}\n",
        )

    def test_enabled_coleslaw_opens_index_before_bind_and_wires_engine(
        self,
    ) -> None:
        import coleslaw_index
        import gams_reviewer

        real_index_cls = coleslaw_index.ColeslawIndex
        gams_calls: list[object] = []

        class _Recorder:
            def __init__(self, *args: object, **kwargs: object) -> None:
                gams_calls.append((args, kwargs))

        index_path = self._valid_index_file()
        config = self._gams_coleslaw_toml(index_path=str(index_path))
        events: list[str] = []
        engine_calls: list[object] = []
        constructed: list[object] = []

        def fake_coleslaw_index(path: Path) -> object:
            events.append("index-open")
            instance = object.__new__(real_index_cls)
            constructed.append(instance)
            return instance

        with (
            mock.patch.dict(os.environ, self._env(CONCEPT_CONFIG=str(config)), clear=True),
            mock.patch.object(
                coleslaw_index, "ColeslawIndex", side_effect=fake_coleslaw_index
            ),
            mock.patch.object(
                gams_reviewer, "GamsReviewer", _Recorder
            ),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard([], "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard(engine_calls, "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard([], "ConceptProxy"),
            ),
            self.assertRaises(AssertionError),
        ):
            proxy.main()
        self.assertEqual(events, ["index-open"])
        self.assertEqual(len(gams_calls), 1)
        self.assertEqual(len(engine_calls), 1)
        _args, kwargs = engine_calls[0]  # type: ignore[misc]
        # The one opened instance reaches the engine, on the GaMS
        # route (gams_edge_trim true), before any server bind.
        self.assertIs(kwargs["coleslaw"], constructed[0])
        self.assertIs(kwargs["gams_edge_trim"], True)

    def test_enabled_coleslaw_without_gams_refuses_prebind(self) -> None:
        import gams_reviewer

        index_path = self._valid_index_file()
        config = self._gams_coleslaw_toml(gams_enabled=False, index_path=str(index_path))
        with (
            mock.patch.dict(os.environ, self._env(CONCEPT_CONFIG=str(config)), clear=True),
            mock.patch.object(
                gams_reviewer,
                "GamsReviewer",
                self._construction_guard([], "GamsReviewer"),
            ),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard([], "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard([], "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard([], "ConceptProxy"),
            ),
            self.assertRaises(SystemExit) as ctx,
        ):
            proxy.main()
        message = str(ctx.exception)
        self.assertIn("[gams]enabled = true", message)
        self.assertNotIn(str(index_path), message)

    def test_enabled_coleslaw_missing_index_refuses_prebind(self) -> None:
        config = self._gams_coleslaw_toml(index_path=str(self.tmp / "absent.db"))
        with (
            mock.patch.dict(os.environ, self._env(CONCEPT_CONFIG=str(config)), clear=True),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard([], "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard([], "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard([], "ConceptProxy"),
            ),
            self.assertRaises(SystemExit) as ctx,
        ):
            proxy.main()
        self.assertIn("coleslaw index", str(ctx.exception))

    def test_enabled_coleslaw_invalid_schema_refuses_prebind(self) -> None:
        bad = self.tmp / "coleslaw-bad.db"
        connection = sqlite3.connect(bad)
        connection.execute("CREATE TABLE unrelated (x INTEGER)")
        connection.commit()
        connection.close()
        config = self._gams_coleslaw_toml(index_path=str(bad))
        with (
            mock.patch.dict(os.environ, self._env(CONCEPT_CONFIG=str(config)), clear=True),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard([], "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard([], "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard([], "ConceptProxy"),
            ),
            self.assertRaises(SystemExit) as ctx,
        ):
            proxy.main()
        self.assertIn("coleslaw index", str(ctx.exception))

    def test_disabled_coleslaw_never_constructs_index(self) -> None:
        import coleslaw_index
        import gams_reviewer

        config = _write(
            self.tmp,
            "no-coleslaw.toml",
            "[review]\n"
            '[gams]\nenabled = true\nbase_url = "http://127.0.0.1:8642/v1"\n'
            'model = "gams-12b"\n',
        )
        coleslaw_calls: list[object] = []
        gams_calls: list[object] = []
        with (
            mock.patch.dict(os.environ, self._env(CONCEPT_CONFIG=str(config)), clear=True),
            mock.patch.object(
                coleslaw_index,
                "ColeslawIndex",
                side_effect=lambda path: coleslaw_calls.append(path) or object(),
            ),
            mock.patch.object(
                gams_reviewer,
                "GamsReviewer",
                self._construction_guard(gams_calls, "GamsReviewer"),
            ),
            mock.patch.object(
                proxy,
                "ResponsesReviewer",
                self._construction_guard([], "ResponsesReviewer"),
            ),
            mock.patch.object(
                proxy,
                "RepairEngine",
                self._construction_guard([], "RepairEngine"),
            ),
            mock.patch.object(
                proxy,
                "ConceptProxy",
                self._construction_guard([], "ConceptProxy"),
            ),
            self.assertRaises(AssertionError),
        ):
            proxy.main()
        self.assertEqual(coleslaw_calls, [])
        self.assertEqual(len(gams_calls), 1)


if __name__ == "__main__":
    unittest.main()


class ReviewMaxConcurrencyTests(unittest.TestCase):
    """Strict positive-int [review] review_max_concurrency (order
    051-a, R4): the shipped default 1 keeps the historical
    strictly-sequential behavior; only a positive int (never a bool,
    float, zero, negative or string) is accepted."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _load(self, body: str) -> rp.ReviewPolicy:
        return rp.load_review_policy(_write(self.tmp, "c.toml", body))

    def _expect(self, body: str, label: str) -> None:
        path = _write(self.tmp, "bad.toml", body)
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.load_review_policy(path)
        self.assertEqual(ctx.exception.label, label)

    def test_absent_key_is_shipped_default_one(self) -> None:
        policy = self._load("[review]\n")
        self.assertEqual(policy.review_max_concurrency, 1)
        self.assertEqual(policy.review_max_concurrency, rp.DEFAULT_REVIEW_MAX_CONCURRENCY)

    def test_explicit_positive_int(self) -> None:
        policy = self._load("[review]\nreview_max_concurrency = 2\n")
        self.assertEqual(policy.review_max_concurrency, 2)

    def test_bool_as_int_rejected(self) -> None:
        self._expect("[review]\nreview_max_concurrency = true\n", "wrong type")

    def test_float_as_int_rejected(self) -> None:
        self._expect("[review]\nreview_max_concurrency = 2.0\n", "wrong type")

    def test_zero_rejected(self) -> None:
        self._expect("[review]\nreview_max_concurrency = 0\n", "invalid bound")

    def test_negative_rejected(self) -> None:
        self._expect("[review]\nreview_max_concurrency = -2\n", "invalid bound")

    def test_string_rejected(self) -> None:
        self._expect(
            "[review]\nreview_max_concurrency = \"2\"\n", "wrong type"
        )


class GrammarSelectionTests(unittest.TestCase):
    """Strict [grammar] selection parsing and enabled validation
    (order 051-a, R2)."""

    @staticmethod
    def _doc(
        review: dict[str, object] | None = None,
        gams: dict[str, object] | None = None,
        coleslaw: dict[str, object] | None = None,
        grammar: dict[str, object] | None = None,
    ) -> dict[str, object]:
        document: dict[str, object] = {"review": review if review is not None else {}}
        if gams is not None:
            document["gams"] = gams
        if coleslaw is not None:
            document["coleslaw"] = coleslaw
        if grammar is not None:
            document["grammar"] = grammar
        return document

    def test_absent_section_is_disabled_default(self) -> None:
        self.assertEqual(
            rp.parse_grammar_policy_document({"review": {}}),
            rp.GrammarPolicy(enabled=False),
        )

    def test_unknown_key_refused(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_grammar_policy_document(
                self._doc(grammar={"enabled": True, "model": "x"})
            )
        self.assertEqual(ctx.exception.label, "unknown key")

    def test_enabled_requires_gams_and_coleslaw(self) -> None:
        grammar = rp.parse_grammar_policy_document(
            self._doc(grammar={"enabled": True})
        )
        self.assertEqual(grammar, rp.GrammarPolicy(enabled=True))
        gams_off = rp.GamsPolicy()
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_grammar_selection(grammar, gams_off, rp.ColeslawPolicy())
        self.assertEqual(ctx.exception.label, "missing gams")
        gams = rp.GamsPolicy(
            enabled=True, base_url="http://127.0.0.1:8642/v1", model="gams-12b"
        )
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_grammar_selection(
                grammar, gams, rp.ColeslawPolicy(enabled=False)
            )
        self.assertEqual(ctx.exception.label, "missing coleslaw")
        coleslaw = rp.ColeslawPolicy(enabled=True, index_path="/srv/coleslaw.db")
        rp.validate_grammar_selection(grammar, gams, coleslaw)  # must not raise

    def test_disabled_is_inert(self) -> None:
        rp.validate_grammar_selection(
            rp.GrammarPolicy(),
            rp.GamsPolicy(),
            rp.ColeslawPolicy(),
        )


class ForeignSelectionParseTests(unittest.TestCase):
    """Strict [foreign] selection parsing and the enabled dependency
    validation (order 051-a, R2); the existing-resource validation is
    covered by test_foreign_detection with real temporary files."""

    @staticmethod
    def _doc(
        gams: dict[str, object] | None = None,
        coleslaw: dict[str, object] | None = None,
        foreign: dict[str, object] | None = None,
    ) -> dict[str, object]:
        document: dict[str, object] = {"review": {}}
        if gams is not None:
            document["gams"] = gams
        if coleslaw is not None:
            document["coleslaw"] = coleslaw
        if foreign is not None:
            document["foreign"] = foreign
        return document

    def test_absent_section_is_disabled_default(self) -> None:
        self.assertEqual(
            rp.parse_foreign_policy_document({"review": {}}),
            rp.ForeignPolicy(),
        )

    def test_unknown_key_refused(self) -> None:
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.parse_foreign_policy_document(
                self._doc(foreign={"enabled": True, "model": "x"})
            )
        self.assertEqual(ctx.exception.label, "unknown key")

    def test_enabled_requires_gams_and_coleslaw(self) -> None:
        foreign = rp.parse_foreign_policy_document(
            self._doc(foreign={"enabled": True})
        )
        self.assertEqual(foreign, rp.ForeignPolicy(enabled=True))
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_foreign_selection(
                foreign, rp.GamsPolicy(), rp.ColeslawPolicy()
            )
        self.assertEqual(ctx.exception.label, "missing gams")
        gams = rp.GamsPolicy(
            enabled=True, base_url="http://127.0.0.1:8642/v1", model="gams-12b"
        )
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_foreign_selection(
                foreign, gams, rp.ColeslawPolicy(enabled=False)
            )
        self.assertEqual(ctx.exception.label, "missing coleslaw")

    def test_enabled_blank_resource_refused(self) -> None:
        gams = rp.GamsPolicy(
            enabled=True, base_url="http://127.0.0.1:8642/v1", model="gams-12b"
        )
        coleslaw = rp.ColeslawPolicy(enabled=True, index_path="/srv/coleslaw.db")
        with self.assertRaises(rp.ReviewPolicyError) as ctx:
            rp.validate_foreign_selection(
                rp.ForeignPolicy(enabled=True), gams, coleslaw
            )
        self.assertEqual(ctx.exception.label, "wrong type")
        self.assertIn("hunspell_path", str(ctx.exception))

    def test_disabled_is_inert(self) -> None:
        rp.validate_foreign_selection(
            rp.ForeignPolicy(), rp.GamsPolicy(), rp.ColeslawPolicy()
        )
