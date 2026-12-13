# COLESLAW aggregate index — operator build guide

EXPERIMENTAL / CONCEPT VERIFICATION / NOT PRODUCTION CODE. Order 050-a.

One offline build produces the versioned, read-only SQLite aggregate
(`coleslaw-index`, schema v1) consumed by the optional `[coleslaw]`
route: attested lowercase forms with document/occurrence support,
material lemma/POS groups and supported Case/Gender/Number sets, plus
repeatedly-attested adjacent ADJ-NOUN pairs that count only AGREEING
occurrences. The output carries NO raw document text and NO local
paths.

All commands run from the repository CHECKOUT ROOT. Set the operator
locations first (venv and output OUTSIDE the checkout), then run the
recipe top to bottom. pyarrow 26.0.1 is the pinned build-time
dependency (never a proxy or runtime dependency: the runtime index
module imports only the standard library).

```bash
set -euo pipefail
# Scratch build venv, OUTSIDE the checkout (any owned location).
VENV_DIR="$HOME/.cache/llm-slovenian-repair/coleslaw-build"
# The COLESLAW CLASSLA 1.0 output root (the directory that contains
# output/shards/<member>/<shard>/ with documents.parquet,
# sentences.parquet and the complete.json receipt).
DATASET_ROOT="/absolute/path/to/coleslaw-classla-1.0"
# Owned output directory for the index file(s).
OUT_DIR="$HOME/.cache/llm-slovenian-repair/coleslaw-index"

mkdir -p "$VENV_DIR/.." "$OUT_DIR"
uv venv "$VENV_DIR"
uv pip install --python "$VENV_DIR/bin/python" "pyarrow==26.0.1"
PY="$VENV_DIR/bin/python"
```

## Build

Full build (explicit corpus root, atomic output):

```bash
"$PY" concept-verification/build_coleslaw.py \
  --root "$DATASET_ROOT" \
  --out "$OUT_DIR/coleslaw-index.sqlite"
```

Bounded qualification sample (first N finally-admitted documents,
deterministic order; the sentence tables of every shard without a
finally-admitted document are skipped BEFORE any sentence I/O):

```bash
"$PY" concept-verification/build_coleslaw.py \
  --root "$DATASET_ROOT" \
  --out "$OUT_DIR/coleslaw-index-sample100.sqlite" \
  --sample 100
```

Builder contract: only committed shards are read; members are a
POSITIVE allowlist (`sp_courts`, `usrs`); each document is validated
against the shard receipt (member, category, one-based line range, doc
key); draft/invalid/obsolete validity OR category, unknown members,
null body hashes and duplicate body hashes (first occurrence wins in
sorted shard order) are excluded and counted. The output is written
atomically (`coleslaw-index.sqlite.tmp` + rename); the `meta` table
records format, version, scope and all counts; a failed build leaves
no partial tmp file and never clobbers a symlink target. Exit 0 on
success; a fixed content-free message and a non-zero status on any
setup or I/O failure (including an empty result).

## Use

1. Point the selected TOML file at the built index (see INSTALL.md,
   "Optional COLESLAW aggregate index"; the `[gams]` route must be
   enabled as well):

   ```toml
   [coleslaw]
   enabled = true
   index_path = "/absolute/path/to/coleslaw-index.sqlite"
   ```

   (the value of `"$OUT_DIR/coleslaw-index.sqlite"` from the recipe
   above)

2. Stop and restart the proxy (no hot reload). Startup opens the index
   read-only and validates its versioned schema before any bind.

## Verify

```bash
COLESLAW_INDEX_FILE="$OUT_DIR/coleslaw-index.sqlite" python3.12 -B -c 'import os, sys; sys.path.insert(0, "concept-verification"); from pathlib import Path; from coleslaw_index import ColeslawIndex; i = ColeslawIndex(Path(os.environ["COLESLAW_INDEX_FILE"])); print(i.word("pritožbbo")); print(i.phrase("spornega", "odločbe"))'
```

A `ColeslawIndexError` means the file is not the versioned index (a
fixed, content-free refusal). `sqlite3` may also inspect the `meta`
scope and the `word_stats` / `pair_stats` tables read-only.

## Rollback

Remove the `[coleslaw]` table (or set `enabled = false`) in the
selected TOML file and restart; the index is never consulted again and
the route behaves exactly as before.
