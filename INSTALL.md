# Installation

This prepares a **foreground** instance of the runnable proxy, listening on loopback
by default, in `concept-verification/`. It does not install a public service or
change the model server, GPU, firewall or gateway. For the shortest path to a first
request once this is set up, see **[QUICKSTART.md](QUICKSTART.md)**.

On this page: [Prerequisites](#prerequisites-and-locations) · [Statistics
and downloads](#statistics-licence-and-exact-downloads) · [Runtime
index](#build-and-verify-the-runtime-index) · [Pandoc](#install-mandatory-pandoc)
· [Configure and run](#configure-and-run-in-the-foreground) ·
[Review policy](#review-policy-configuration) ·
[SSH tunnel](#remote-client-ssh-tunnel) · [Stopping](#stopping-the-instance) ·
[Upgrading](#upgrading) · [Recovery](#recovery) ·
[Troubleshooting](#troubleshooting)

## Prerequisites and locations

Use Linux x86-64, Bash, Python **3.12** with its standard-library SQLite module,
`curl`, `tar`, `sha256sum`, and an existing Responses-compatible Qwen endpoint.
The pinned Pandoc installer targets Linux amd64. The proxy itself needs no
third-party Python packages and no `pip install` of this repository.

For a new checkout:

```bash
git clone https://github.com/ulfe-lmi/slaif-llm-response-language-repair.git
cd slaif-llm-response-language-repair
```

Otherwise enter the existing repository root. Use a dedicated Bash terminal; all
shell blocks below run from that root in the same shell unless stated otherwise.
Do not enable shell tracing (`set -x`) when loading credentials.

```bash
set -euo pipefail
umask 077
export REPO_ROOT="$(pwd -P)"
export DATA_HOME="$HOME/.local/share/llm-slovenian-repair/data"
export PANDOC_HOME="$HOME/.local/share/llm-slovenian-repair/pandoc-3.7.0.2"
mkdir -p "$DATA_HOME"
python3.12 -B -c 'import sys, sqlite3; assert sys.version_info[:2] == (3, 12); print("Python", sys.version.split()[0], "SQLite", sqlite3.sqlite_version)'
```

Keep data, credentials and response captures outside the checkout, in an owned
private directory (not a shared or symlinked destination). Record the deployed
revision with `git rev-parse HEAD`.

## Statistics: licence and exact downloads

**The real unigram, bigram and trigram statistics and the runtime SQLite index are
not bundled in Git.** The checked-in synthetic fixtures are not substitutes. Both
publisher records were checked on 2026-11-12 and identify **CC BY-SA 4.0**:

| Dataset | Authors | Publisher record |
| --- | --- | --- |
| Frequency lists of words from the Gigafida 2.0 corpus | Jaka Čibej, Špela Arhar Holdt, Kaja Dobrovoljc, Simon Krek | [CLARIN.SI 11356/1273](https://www.clarin.si/repository/xmlui/handle/11356/1273?show=full) |
| Frequency lists of word-level n-grams from the Gigafida 2.0 corpus | Jaka Čibej, Špela Arhar Holdt, Kaja Dobrovoljc, Simon Krek | [CLARIN.SI 11356/1274](https://www.clarin.si/repository/xmlui/handle/11356/1274?show=full) |

[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) permits reuse,
including commercial reuse and redistribution, subject to attribution and its other
terms; adaptations distributed to others carry ShareAlike obligations. It is not an
Apache-style permissive licence, so the project keeps these data **external**
instead of bundling them under the code's Apache-2.0 licence. Retain the dataset
titles, authors, source links and licence with any transferred data. The SQLite
import selects the lowercase word-form and 2/3-gram tables and builds a middle-word
lookup; describe those transformations if you share the index. The code licence
does not relicense the data. No Gigafida 2.2 query account or Sloleks download is
needed for this proxy.

The following are the exact archives accepted by
[`config.py`](concept-verification/config.py) and the importer. A changed publisher
artifact must be investigated, not accepted by changing a hash.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| `GF2.0-words-all.zip` | 115865656 | `77ac4aa2e77016470a26ebf5b1bd265b9de240e8254d3511d51cb0fcb68a767a` |
| `GF2.0-word_sets.zip` | 22327366 | `782da9dd7909bfeefde5e7ee973b6031128167eec05868147d9dbfd22dc8cf40` |

Download once into the external directory. This refuses an existing archive or
partial-file destination, checks exact size and SHA-256 before renaming, and does
not extract the ZIPs. A failed download leaves only its named `.part` file; inspect
and remove that partial file before retrying.

```bash
fetch_statistics() {
    local name="$1" size="$2" digest="$3" url="$4"
    local part="$DATA_HOME/$name.part" final="$DATA_HOME/$name"
    if [ -e "$part" ] || [ -L "$part" ] || [ -e "$final" ] || [ -L "$final" ]; then
        printf 'Refusing existing destination: %s\n' "$name" >&2
        return 1
    fi
    curl --fail --silent --show-error --location \
      --proto '=https' --proto-redir '=https' \
      --connect-timeout 10 --max-time 600 --max-filesize "$size" \
      --output "$part" "$url"
    test "$(wc -c < "$part")" -eq "$size"
    printf '%s  %s\n' "$digest" "$part" | sha256sum --check --strict
    mv -- "$part" "$final"
}
fetch_statistics GF2.0-words-all.zip 115865656 \
  77ac4aa2e77016470a26ebf5b1bd265b9de240e8254d3511d51cb0fcb68a767a \
  'https://www.clarin.si/repository/xmlui/bitstream/handle/11356/1273/GF2.0-words-all.zip?sequence=4&isAllowed=y'
fetch_statistics GF2.0-word_sets.zip 22327366 \
  782da9dd7909bfeefde5e7ee973b6031128167eec05868147d9dbfd22dc8cf40 \
  'https://www.clarin.si/repository/xmlui/bitstream/handle/11356/1274/GF2.0-word_sets.zip?sequence=1&isAllowed=y'
cp -- INSTALL.md "$DATA_HOME/SOURCES-AND-INSTALLATION.md"
```

## Build and verify the runtime index

Build into a **new** output path. The importer clears tables in an existing
database, so the guard below deliberately refuses an existing output. It also
checks archive ownership, file type, link count, MD5/SHA-256, member identities and
source format. Do not unpack or edit the TSVs first.

```bash
export CONCEPT_INDEX="$DATA_HOME/index.sqlite"
if [ -e "$CONCEPT_INDEX" ] || [ -L "$CONCEPT_INDEX" ]; then
    printf 'Choose a new index path; the importer clears existing tables.\n' >&2
    exit 1
fi
python3.12 -B concept-verification/corpus.py prepare \
  --words-archive "$DATA_HOME/GF2.0-words-all.zip" \
  --ngrams-archive "$DATA_HOME/GF2.0-word_sets.zip" \
  --output "$CONCEPT_INDEX"
```

If an import fails, do not use its partial output. Inspect and remove only that new
output before retrying, or choose another new path; retain any previous working
index. `SOURCES-AND-INSTALLATION.md` alongside the data preserves this guide's
attribution and licence links.

Verify the prepared database without printing corpus rows:

```bash
python3.12 -B - <<'PY'
import os, sqlite3, sys
from pathlib import Path
sys.path.insert(0, "concept-verification")
from config import WORDS, NGRAMS, WORDS_MEMBER, BIGRAM_MEMBER, TRIGRAM_MEMBER

path = Path(os.environ["CONCEPT_INDEX"]).resolve(strict=True)
expected_counts = {"unigram": 141162, "bigram": 37720,
                   "trigram": 10930, "middle": 10930}
with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
    assert db.execute("PRAGMA quick_check").fetchone() == ("ok",)
    assert db.execute("PRAGMA journal_mode").fetchone() == ("delete",)
    counts = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
              for table in expected_counts}
    assert counts == expected_counts, counts
    meta = dict(db.execute("SELECT key, value FROM meta"))
    expected_meta = {
        "words_archive_sha256": WORDS.sha256,
        "ngrams_archive_sha256": NGRAMS.sha256,
        "words_member": WORDS_MEMBER, "bigram_member": BIGRAM_MEMBER,
        "trigram_member": TRIGRAM_MEMBER,
        "unigram_absence": "UNAVAILABLE", "ngram_absence": "CENSORED",
        "ngram_cutoff": "2 per million; denominator unknown",
    }
    assert all(meta.get(k) == v for k, v in expected_meta.items())
print("Verified runtime index:", counts)
PY
```

At runtime **only this SQLite file** is needed: `CONCEPT_INDEX` is its absolute
path, opened read-only for evidence lookup. The raw ZIPs may remain as installation
inputs outside Git. Alternatively, securely copy an already prepared index and its
source/licence notice from a trusted installation, then run the same checks. Do not
copy an active database or convert it to WAL mode; the runtime rejects WAL and does
not create journal sidecars. Preserve a previous working index when rebuilding, and
stop the proxy before replacing the selected database.

The selected word list is the publisher's `taxonomy-short` table. N-grams have a
2-per-million publication cutoff with an unknown denominator. Missing words are
`UNAVAILABLE`; missing n-grams are `CENSORED`, **never exact zero**. These are
release-specific evidence tables, not an uncensored full-corpus denominator.

### Optional full-vocabulary unigram profile

The same prepare command accepts an explicit `--unigram-profile`
selection. The default `legacy` is the historical behavior above (the
`taxonomy-short` member, 141,162 unigrams, unchanged output and
metadata). `--unigram-profile full` ingests the COMPLETE
lowercase-forms member of the SAME pinned `GF2.0-words-all.zip` (no
additional source): every Gigafida 2.0 full-vocabulary unigram with
Unicode casefolded lookup keys, the exact space the runtime already
queries. The full profile carries its own finite bounds (its member
row limit and a finite member size bound) instead of the legacy
two-million-row limit, records its provenance in `meta`
(`unigram_profile`, `unigram_normalization`, `unigram_rows`,
`unigram_distinct`), and publishes the artifact atomically: it builds
at a unique temporary path beside the output, proves its finite
counts and SQLite integrity, then renames onto the output — a failed
full build removes its temporary file and never touches a
pre-existing output or an input archive (a symlink output is
refused, never followed). N-gram members, the 2-per-million
censoring and the missing-data semantics are identical in both
profiles: missing words are `UNAVAILABLE`, missing n-grams are
`CENSORED`, never exact zero. The runtime opens either index
read-only, and legacy indexes remain readable unchanged. Choose
`full` deliberately: the complete vocabulary changes detection
behavior (a smaller suspicion pool) and is an operator-selected
index, not a new default.

## Install mandatory Pandoc

```bash
bash concept-verification/install_pandoc.sh "$PANDOC_HOME"
export CONCEPT_PANDOC="$PANDOC_HOME/bin/pandoc"
"$CONCEPT_PANDOC" --version
```

The installer pins Pandoc **3.7.0.2**, archive size and SHA-256 in
[`pandoc-dependency.json`](concept-verification/pandoc-dependency.json). Startup
checks the version and positioned-JSON capability **before binding**. There is no
runtime download, historical-directory search, or weaker parser fallback.
Corrections patch exact original spans; Pandoc never renders the answer.

## Configure and run in the foreground

Set both endpoint bases explicitly, including `/v1` once. Use your authorized
endpoint in place of the placeholder. The example below uses the RTX 3090 model
from the project's test environment; replace its model ID with the exact ID
provided by your server.

```bash
export CONCEPT_UPSTREAM_URL='https://YOUR-QWEN-HOST:PORT/v1'
export CONCEPT_REVIEWER_URL="$CONCEPT_UPSTREAM_URL"
export CONCEPT_REVIEWER_MODEL='qwen3.8-27b-rtx3090'
unset CONCEPT_REVIEWER_PROFILE CONCEPT_TRACE_DIR
export CONCEPT_USAGE_OBSERVER=stderr
read -r -s -p 'Reviewer API key: ' QWEN_API_KEY; printf '\n'
export QWEN_API_KEY
python3.12 -B concept-verification/proxy.py
```

The process remains in the foreground and listens at **`127.0.0.1:18024`**.
Set `CONCEPT_PORT` before launch to choose another port. The normal launcher
accepts `CONCEPT_HOST=0.0.0.0` to listen on all IPv4 interfaces, matching an
existing network-accessible upstream stack. The default bind address remains
`127.0.0.1`. Network clients provide their own upstream API key.
The normal launcher forwards other API traffic transparently and repairs only
eligible completed Responses text and eligible single-choice Chat Completions
answers. See [proxy chaining](docs/PROXY-CHAINING.md) for a complete
`18023 → 18021` example, passthrough behavior and timeout settings.

There are **two authentication hops**. The incoming client `Authorization` is
forwarded to the main upstream. `QWEN_API_KEY` authenticates the isolated reviewer
call and does not supply the main request's credentials. Use the same authorized
key for both only when the provider permits it. Keep keys out of Git, command
arguments, logs and committed environment files.

Tracing is disabled by leaving `CONCEPT_TRACE_DIR` unset; setting it writes full
text and review material and is not part of this setup procedure.
`CONCEPT_USAGE_OBSERVER=stderr` emits bounded content-free usage records. The
six independent phase budgets below never extend one another, and none of them
enables retries. Set `CONCEPT_REVIEWER_TIMEOUT` to a finite positive number of
seconds before startup if needed for a busy endpoint.

| Phase | Variable | Default |
| --- | --- | ---: |
| Upstream socket/body capture | `CONCEPT_TIMEOUT` | 30 s |
| Response headers | `CONCEPT_HEADER_TIMEOUT` | 30 s |
| Upstream setup | `CONCEPT_SETUP_TIMEOUT` | 30 s |
| Incoming request intake | `CONCEPT_REQUEST_TIMEOUT` | 30 s |
| Final delivery | `CONCEPT_DELIVERY_TIMEOUT` | 30 s |
| Reviewer whole exchange | `CONCEPT_REVIEWER_TIMEOUT` | 15 s |

Send the first request from a second terminal, as in
**[QUICKSTART.md](QUICKSTART.md#2-send-one-synthetic-request)**.

## Review policy configuration

The optional review phase reads one TOML policy file at startup, before any
listener, model or corpus work. There are exactly two normal startup
choices, in this order:

1. the `CONCEPT_CONFIG` environment variable, when set;
2. otherwise the shipped `concept-verification/repair-proxy.toml`.

No other historical or directory search happens, and there is no hot reload:
after editing, stop and restart the proxy. The selected file is loaded once,
and the same immutable policy is applied to the reviewer and the repair
engine.

To tune the defaults without changing the tracked file, copy it to an owned
location outside the checkout, edit the copy, and select it:

```bash
set -euo pipefail
umask 077
CONFIG_DIR="$HOME/.local/share/llm-slovenian-repair/config"
mkdir -p "$CONFIG_DIR"
if [ -e "$CONFIG_DIR/repair-proxy.toml" ] || [ -L "$CONFIG_DIR/repair-proxy.toml" ]; then
  echo "keeping existing $CONFIG_DIR/repair-proxy.toml"
else
  cp concept-verification/repair-proxy.toml "$CONFIG_DIR/repair-proxy.toml"
fi
# edit $CONFIG_DIR/repair-proxy.toml
export CONCEPT_CONFIG="$CONFIG_DIR/repair-proxy.toml"
python3.12 -B concept-verification/proxy.py
```

The guard copies only when the destination does not exist, so an existing
configured copy (or symlink) is preserved rather than silently overwritten.
The
[repair-proxy.toml](concept-verification/repair-proxy.toml) in the
repository is the complete reference for every field, unit and default.

Every `[review]` field affects reviewer requests only. Main-request
reasoning settings, the main capture/intake/admission/delivery budgets and
the fixed safety constraints are never changed. The selected file must
contain the `[review]` table; omitted known fields take the documented
defaults:

Existing configured files that pinned an older value keep it for the
running instance and for every later startup of the same file (only
omitted fields inherit the documented defaults, and there is no hot
reload). To move an older explicit configuration to the current
defaults, edit both `targets_per_call = 4` (or `20`) to
`targets_per_call = 1`
and `max_prompt_codepoints = 8192` to
`max_prompt_codepoints = 16384` in the selected `[review]` table,
preserve every other custom setting, and restart the repair proxy: a
full copied config pins both values, so changing only the target
limit may leave larger batches blocked by the older prompt cap. An
explicit smaller configured limit (for example the old 8,192 prompt
cap) remains honored and fails closed: an oversized prompt is not
sent, later review stops, and the completed original is returned,
with any earlier actual calls retained in the request-local ledger.
The shipped default is one target per call (owner instruction
2026-11-30, so the model is not overloaded); the field remains
operator-configurable, and a larger configured value is a maximum,
not a guarantee of corrections or that every payload fits all
configured bounds.

| Field | Unit | Default | Meaning |
| --- | --- | ---: | --- |
| `characters_per_call` | code points | 1024 | One reviewer call is permitted per this many code points of the ORIGINAL completed answer: `B = ceil(N / characters_per_call)`. |
| `targets_per_call` | count | 1 | Targets per batch; selection is capped at `B × targets_per_call`. Shipped default 1 since owner instruction 2026-11-30 (was 20, originally 4). |
| `review_max_concurrency` | count | 1 | Process-wide external reviewer concurrency: the maximum number of SIMULTANEOUS external reviewer requests across ALL client requests and BOTH review routes (built-in Qwen and opt-in GaMS) in this proxy process. Shipped default `1` keeps the historical strictly-sequential behavior. With a value greater than `1`, independent review batches — across ALL client requests and BOTH review routes, including the independent batches of ONE completed answer — share the process-wide slots and run CONCURRENTLY, bounded by the configured count: a further batch never starts while the configured number of slots is held, and slots are released on error and cancellation. Records of one answer are reassembled in original submission order; every dispatched batch (including those after the first failure) completes and is accounted at its real cost; a cancelled request starts no new dispatch and pending work is dropped; the review budgets are unchanged. Zero, negative, boolean or non-integer values refuse startup. |
| `context_codepoints` | code points | 240 | Bounded original context serialized on each side of a target. |
| `max_prompt_codepoints` | code points | 16384 | Maximum prompt of one batch request. |
| `max_output_tokens` | tokens | 1536 | Bounded output of one batch request. |
| `max_request_bytes` | bytes | 32768 | One batch request body; also bounds the owned transport framing. |
| `max_response_bytes` | bytes | 32768 | One batch response payload; also bounds the owned transport read limit. |
| `timeout_seconds` | seconds | 15.0 | Absolute whole-exchange deadline for ONE batch; re-anchored per batch. |
| `reasoning_effort` | name | `"low"` | Reviewer-only wire field, sent as `reasoning = { "effort": … }`. |
| `post_llm_verification` | boolean | `false` | Post-LLM corpus linguistic approval switch (default `false` since the binding owner direction under order 050-a); an explicit `true` runs the strict corpus approval at both acceptance stages. Every structural guard stays mandatory in both modes. |
| `prompt_file` | path | *(shipped file)* | Active reviewer instruction file: absolute, or relative to the selected TOML file's directory. Omitted key uses the shipped `reviewer-prompt.txt`; no fallback. |

**Titan pool operator setting.** The shipped default `review_max_concurrency = 1` is
strictly sequential. An operator on the Titan pool sets
`review_max_concurrency = 2` in the selected `[review]` table to permit at most two
simultaneous external reviewer requests (process-wide, over both review routes);
with this setting, independent batches — including the independent batches of one
completed answer — may run concurrently, subject to the shared slots and the review
budgets, and a third request never starts while two are held. Restart the proxy
after editing (no hot reload).

Standard effort names: `none`, `minimal`, `low`, `medium`, `high`, `xhigh`,
`max`. The value is sent exactly as configured; whether the backend
accepts it, and how it interprets it, depends on the selected model. A
rejected effort is never silently downgraded or omitted — that batch fails
and the completed original is delivered.

**Reviewer instruction file.** The active reviewer instruction is loaded
once at startup from a file, never from baked-in code: by default the
shipped `concept-verification/reviewer-prompt.txt`, or an operator
file selected with `prompt_file`. `prompt_file` accepts an absolute
path, or a path relative to the selected TOML file's directory (never
the process working directory). Omit the key to keep the shipped
prompt; older external TOMLs that omit it work unchanged. The file is
UTF-8 text; at most one terminal newline is file format, not
instruction. A missing, unreadable or non-regular file, invalid UTF-8,
blank content, or content over the configured `max_prompt_codepoints`
refuses startup with a fixed content-free reason — there is no
baked-in instruction and no fallback, and an invalid explicit selection
never substitutes the default. Whatever the wording says, the machine
framing stays mandatory: the batch-v1 target framing, the raw-JSON
only reply contract, the strict response schema and every configured
bound still apply, and the reviewer prompt itself cannot override
configured protection: the exact original spans/protection guards are
the all-true `[protection]` defaults described below. To use your
own instruction, set the key in the selected `[review]` table and
restart the proxy (no hot reload):

```toml
[review]
prompt_file = "/absolute/path/to/my-reviewer-prompt.txt"
# or, relative to the selected TOML file's directory:
# prompt_file = "my-reviewer-prompt.txt"
```

**Post-LLM linguistic verification.** `post_llm_verification` is an exact
boolean, and the default is now `false` (binding owner direction under
order 050-a): the post-review corpus linguistic approval is OFF by
default, so a structurally safe local proposal is accepted even without
corpus support, under the fixed `accepted-llm-proposal` detail label
(never an independent-evidence claim). Migration note: an older
configured file that omitted `post_llm_verification` previously ran
with the strict approval ON (the old default was `true`); from this
version that same file inherits the new default and runs with the
approval OFF. To keep the previous strict behavior, set
`post_llm_verification = true` explicitly in that file and restart. An
explicit `true` opts into the strict behavior at both the individual
and the composed stage: after the
reviewer proposes local edits, every accepted proposal must also pass the
corpus-based linguistic approval (positive replacement counts and
supported local evidence), or it is rejected and the completed original is
kept. That tradeoff may lower linguistic
reliability: the proxy no longer vetoes phrases the corpus does not
support. Every structural guard in the `[protection]` table below
(all `true` by default) stays in force in both modes — exact original
spans, whole-token mapping, stale neighbors, protected
code/math/HTML/links/URLs/config, barriers, keep/wider/identity,
control/newline/grapheme/markup, lexical-unit shape and the fixed size
bounds — and the switch is not a whole-answer grammar checker: the
selective detector still runs unchanged and still requires the corpus to
find any suspicion at all. The value must be an exact boolean (integers
`0`/`1`, strings and null are refused at startup with the fixed
content-free reason), is never sent to the reviewer, and applies only
after a restart (no hot reload). To opt back into the strict corpus
approval, set `post_llm_verification = true` in the selected `[review]`
table and restart the proxy:

```toml
[review]
post_llm_verification = true
```

- **The allowance is not the call count.** `B` is a maximum: no eligible
  suspicion means zero calls, and empty batches are never sent. The
  existing analysis gate (32,768 code points / 131,072 UTF-8 bytes) still
  bypasses over-limit answers entirely, so at the defaults `B` is at most
  32 (at most 32 targets, and at most 480 s of summed per-call review
  waiting budget). That sum is a per-call waiting budget, not total observed
  latency and not a guaranteed number of corrections: main generation, CPU
  work, delivery and governed cleanup have their own separate budgets, and
  no overall request deadline is implied.
- **Short answer.** 2,000 code points, defaults: `B = ceil(2000/1024) = 2`
  calls are permitted, up to 2 targets.
- **Long answer.** 30,000 code points, defaults: `B = 30`, up to 30
  targets in 30 sequential isolated batches.
- **Fixed structural limits.** The proposal JSON bound (8,192 code points),
  the 128 code-point target/replacement bound, the 8 replacement-word bound
  and the independent CPU acceptance are safety constraints: they stay
  unchanged even when the transport byte limits above are raised.
- **Byte caps are framing-bounded.** `max_request_bytes` and
  `max_response_bytes` are positive integers from 1 to 4,294,967,295 (the
  transport framing limit); a larger positive value is refused at startup
  with the fixed reason.
- **Timeout override.** `CONCEPT_REVIEWER_TIMEOUT`, when set, overrides
  `timeout_seconds` only (environment > file) and is validated with the
  same rules before bind.
- **Credentials stay outside the policy.** The file carries no keys,
  endpoints or profiles; the existing endpoint/model/auth environment
  behavior, including the optional external reviewer profile, is unchanged.
- **Startup failure.** A missing, unreadable or malformed file, an unknown
  section or key, a wrong type (including a boolean where an integer is
  required), a nonpositive or nonfinite bound, or an unknown effort name
  refuses startup with a fixed content-free reason before any listener,
  model or corpus work. The reason names the field, never its value. Fix
  the file (or unset `CONCEPT_CONFIG`) and restart.

A batch failure (preparation, transport, structural or incomplete
response) stops later batches and returns the completed original answer
text; the unconditional defined-location logprobs removal still applies, and
individually rejected but structurally valid proposals keep the existing
independent behavior.

### Repair and protection switches

The same selected TOML file also carries `[repair]` with one key,
`enabled`, and `[protection]` with 24 keys. All 25 keys are exact
booleans and all ship and default `true`: an older external file without
these tables keeps the accepted all-guarantees behavior. Unknown tables
or keys, and every non-boolean value, refuse startup with a fixed
content-free reason exactly like the `[review]` fields. There is no hot
reload: stop and restart the proxy after editing; the file is loaded
once and the same immutable policy governs parsing, mapping, grants,
detection, batch preparation, individual and composed acceptance and
final application.

`[repair] enabled = false` is the global optional-repair bypass: the
answer is delivered unchanged with zero analysis, Pandoc, corpus,
detection or reviewer work, and startup skips the Pandoc qualification.
Main generation, transport, failure and cancellation, the mandatory
logprobs removal and the automatic honest `llm_language_repair` details
are unaffected.

Each `[protection]` key gates ONLY its own rule: turning one off never
removes a span another enabled rule still protects, and no key changes
main-request settings, the analysis gate, transport or failure
behavior. With all keys `true` the behavior is the accepted
all-guarantees behavior; `false` deliberately reduces the stated
guarantees exactly as follows (independent of the `[review]`
`post_llm_verification` switch):

| Key(s) | Default | Effect when false |
| --- | --- | --- |
| `urls`, `paths`, `relative_paths` | `true` | No URL, absolute-path or relative-path residual spans. |
| `shell_commands` | `true` | No whole shell command-line spans (standalone flag spans keep their own key; the legacy shared `shell` reason label remains). |
| `shell_flags` | `true` | No standalone option-token spans (command lines keep their own key). |
| `environment_variables` | `true` | No environment-variable spans. |
| `identifiers`, `uppercase_identifiers` | `true` | No machine identifier spans. |
| `numbers_and_units` | `true` | No number/unit spans. |
| `tex_parentheses`, `tex_brackets`, `tex_environments` | `true` | No closed TeX delimiter/environment spans. |
| `unterminated_tex_parentheses`, `unterminated_tex_brackets` | `true` | No conservative malformed-opener protection (an unterminated `\( \[` no longer protects to the end of its line). |
| `json_fragments`, `config_fragments`, `xml_fragments` | `true` | No JSON/config/XML machine-fragment spans. |
| `quoted_text`, `html_element_contents`, `blockquotes` | `true` | Ordinary contents of quoted text, HTML elements and blockquotes are treated as granted prose; nested enabled protection still applies. AST grants - see `pandoc_parsing`. |
| `pandoc_parsing` | `true` | Pandoc resolution, the startup capability check, the subprocess and ALL AST-derived protection are skipped (no weaker-parser fallback): the WHOLE original answer is the candidate text and only the still-enabled residual recognizers are subtracted from it; the AST-only keys `quoted_text`, `html_element_contents`, `blockquotes` and `exact_source_mapping` are INERT while Pandoc is off (no Pandoc, no AST, no effect); the residual recognizers and the downstream `unicode_grapheme_safety` / `exact_span_patch_integrity` flags still apply. |
| `exact_source_mapping` | `true` | Syntactically usable numeric Pandoc positions are trusted without the exact original-text / NFC provenance vetoes (coordinates must still lie within the original geometry; unusable positions still address nothing and are never invented). |
| `unicode_grapheme_safety` | `true` | Grapheme-safety guards skipped consistently through Pandoc grants, detector target gates, batch preparation, individual and composed acceptance and final patch application; independent lexical/UTF-8/encoding checks remain. |
| `exact_span_patch_integrity` | `true` | Stale-target/exact-slice/whole-token/neighbor proofs, cross-batch identity/overlap checks, composed rebasing/mapping proof and final protected-slice verification skipped at their real phases; basic in-range geometry, batch-v1 schema, word/phrase/size limits, enabled protected barriers, corpus approval via `post_llm_verification` and truthful metadata remain. |

The shipped `repair-proxy.toml` comments stay the complete reference for
each key.

### Optional GaMS reviewer

The same selected TOML file may also carry an optional `[gams]` table
(shipped default: disabled) that selects the isolated single-target GaMS
Chat Completions reviewer INSTEAD of the built-in Qwen Responses
reviewer. It is a complete route replacement: when `enabled = true`
every review batch goes to the GaMS endpoint and no fallback, redirect
or retry to the Qwen reviewer exists. The shipped file keeps the Qwen
flow, and an older external file without the table behaves exactly as
before (disabled).

| Key | Type | Meaning |
| --- | --- | --- |
| `enabled` | exact boolean, default `false` | Selects the GaMS route for every review batch. |
| `base_url` | string, default empty | When enabled: explicit HTTP(S) URL ending in `/v1`, with no userinfo, query or fragment (for example `https://gams.example/v1`). |
| `model` | string, default empty | When enabled: the operator-chosen nonblank model alias sent in the request body. |

When enabled, `[review] targets_per_call` must be exactly `1` (the
shipped default): the GaMS route is one target per call and never
widens the batch. Startup refuses an enabled selection with an invalid
or blank base, a blank model or a non-single-target review policy with a
fixed content-free reason before any listener, model or corpus work.

The credential for this route is the optional `GAMS_API_KEY`
environment value ONLY: set it to send `Authorization: Bearer <key>`,
or leave it absent to send no Authorization header. The Qwen, profile
and client keys are never read, inherited or forwarded on this route.

What the route sends and accepts: the compact JSON framing of exactly
one target (no reviewer instruction text), bounded by the configured
`[review]` limits (per-side context window, `max_prompt_codepoints`,
`max_output_tokens`, request/response byte caps); the endpoint is
`POST <base_url>/chat/completions` with `temperature 0`,
`stream false` and `max_tokens min(128, max_output_tokens)`. A valid,
distinct, bounded replacement string is the only accepted outcome;
`null`, an identity string and every protocol or content failure keep
the original sentence (the fail-safe is always "no edit"), later batches
stop after a non-completed exchange, and usage is reported from the
response's token fields when present.

Each target is framed as one compact JSON object with the keys `pred`
(the sentence fragment before the target), `izraz` (the target
itself), `za` (the fragment after it) and `moznosti` (alternative
spelling candidates, default empty list). Each context side is bounded
by the configured per-side window, capped at 240 code points, cut on a
sentence boundary where possible (terminal punctuation followed by a
capitalized or quoted next word; abbreviation and decimal runs are
never split) and, on this route only, trimmed so the exact cut never
splits a grapheme-joining sequence. The only accepted response content
is exactly one JSON object `{"replacement": null|str}`: `null` or an
identity string keeps the original, a distinct valid string is the
proposal.

This selection is not validated against a live GaMS model: the behavior
above is established with local loopback fakes and unit/integration
tests only, and no live quality claim is made.

Operator rollback: set `enabled = false` (or remove the whole `[gams]`
table) and stop and restart the proxy (no hot reload); the Qwen flow
returns exactly as it was.

### Optional COLESLAW aggregate index

The same selected TOML file may also carry an optional `[coleslaw]`
table (shipped default: disabled) that supplies the opt-in GaMS
route with attested evidence from a local offline aggregate. It
affects two things only: the attested ADJ-NOUN **agreement alarm** is
prioritized over rare-single-word suspicions when both fire, and the
attested close-spelling forms fill the `moznosti` spelling-suggestion
array. It never enables a route, never weakens an acceptance or
protection gate, and no raw document text is stored or sent. The
builder guide below produces schema **v2** (v1 aggregate plus the
lemma/POS/form/feature distributions and adjacent pattern
frequencies); a schema-v1 file is still accepted for this legacy
word/phrase behavior, but the `[grammar]` and `[foreign]` routes
below refuse startup over a v1 index.

| Key | Type | Meaning |
| --- | --- | --- |
| `enabled` | exact boolean, default `false` | Opens and schema-validates the index at startup. |
| `index_path` | string, default empty | When enabled: explicit nonblank index file path, used exactly as written (absolute, or relative to the proxy working directory). |

Step by step:

1. Build the index offline from the COLESLAW CLASSLA output with the
   pinned operator guide:
   [`concept-verification/COLESLAW.md`](concept-verification/COLESLAW.md)
   (pyarrow build-time only, no proxy dependency, no raw text in the
   output, atomic write).
2. Add the table to the selected TOML file. Enabling it requires the
   GaMS route to be enabled as well (`[review] targets_per_call = 1`):

   ```toml
   [gams]
   enabled = true
   base_url = "https://gams.example/v1"
   model = "<operator model alias>"

   [coleslaw]
   enabled = true
   index_path = "/absolute/path/to/coleslaw-index.sqlite"
   ```

3. Stop and restart the proxy (no hot reload). Startup enforces the
   enabled rules (GaMS enabled, nonblank `index_path`) and opens the
   index read-only, validating its versioned schema before any bind; a
   missing, non-regular, symlinked or incompatible file, a non-boolean
   `enabled`, or an enabled index without the GaMS route refuses
   startup with a fixed content-free reason. There is no fallback,
   search or empty index.

Risk: a suggested correction can make CORRECT text worse. The
alternatives are attested aggregate forms, not context-checked
grammar: for rare terms and for dual or ambiguous forms (several
supported Case/Gender/Number values, or two material lemma/POS groups)
the attested neighbor may be the wrong word for the sentence, and
applying the suggestion degrades an already-correct answer. The
reviewer may still decline (a `null` reply keeps the original) and
every detection, acceptance and protection gate stays in force, but
the suggestion channel is a precision tradeoff, not a correctness
guarantee.

Older external files without the table behave exactly as before
(disabled; no aggregate index is ever consulted). Operator rollback:
set `enabled = false` (or remove the whole `[coleslaw]` table) and
restart; the route behaves exactly as it did.

### Optional COLESLAW grammar route

The same selected TOML file may also carry an optional `[grammar]`
table (shipped default: disabled) that selects the demonstrated
six-construction grammar route over the index v2 distributions:
numeral, adjective and determiner disagreement at a directly adjacent
modifier-noun pair, prepositional case binding, participle agreement
with the auxiliary and the nearest possible subject, and the
coordinated participle. It is GaMS/opt-in only: the route reads ONLY
the offline index (lemma/POS/form/feature distributions and adjacent
pattern frequencies; no CLASSLA at runtime) and adds bounded
same-lemma ranked options (at most four per target) to the `moznosti`
array — the whole new phrase never needs attestation. Every offered
form is an attested form of the SAME lemma in the index, ranked by
local agreement, index support and edit distance; the demonstrated
comma-ambiguity veto applies, and after interacting edits a grammar
edit survives composed validation only if the route still re-derives
the replacement for the exact rebased slice. Every detection,
acceptance, protection and exact-span gate stays in force; no raw
document text is stored or sent; an operational lookup failure
preserves the completed original (fail-closed).

Linked modifiers (order 056-a). When two proven contiguous modifiers
share one fixed noun — the index phrase evidence positively supports
both modifiers for the SAME anchored noun and the contiguity,
protection and eligibility proofs all hold — they are reviewed as ONE
group instead of independent targets: one exact original member at a
time in source order over the same single-target wire, and the second
call sees the approved first edit in its updated context. The group
reserves BOTH of its existing review slots against the normal
length-scaled allowance — if the group does not fit the remaining
allowance it is skipped as a unit (its members are not reviewed
individually, and its alarm is not reviewed through the ordinary
route) — and unrelated work can still run within the allowance and
the configured concurrency. The
shared noun is never edited and the metadata keeps the exact original
ranges. This adds no new option or default: it rides the existing
`[grammar]` selection, the existing options and the existing budgets.
With the explicit strict corpus check (`post_llm_verification =
true`) and a linked group present, that answer's group reviews stay
on the request-owning thread and share the existing request-local
corpus connection and query budget; the process-wide reviewer
concurrency across requests stays configured, and at the shipped
default (corpus check off) independent groups of one answer can run
concurrently.

| Key | Type | Meaning |
| --- | --- | --- |
| `enabled` | exact boolean, default `false` | Selects the grammar route for the opt-in GaMS flow. |

When enabled, startup requires `[gams]` enabled, `[coleslaw]` enabled
with a valid `index_path`, and the index to be schema version 2; a
missing dependency or a v1 index refuses startup with a fixed
content-free reason (no fallback, no silent degradation).

```toml
[grammar]
enabled = true
```

(the `[gams]` and `[coleslaw]` tables from above must also be enabled,
and the index must be the schema-v2 build from
[`concept-verification/COLESLAW.md`](concept-verification/COLESLAW.md))

Risk: the same precision tradeoff as the aggregate index — the
options are attested forms ranked by local agreement and index
support, not context-checked grammar; for rare terms and for dual or
ambiguous forms a suggested form may be wrong for the sentence. The
reviewer may still decline (`null` keeps the original) and every gate
stays in force. Older external files without the table behave exactly
as before (disabled). Operator rollback: set `enabled = false` (or
remove the whole `[grammar]` table) and restart.

### Optional foreign-word route

The same selected TOML file may also carry an optional `[foreign]`
table (shipped default: disabled) that selects the demonstrated
spelling gate plus Hunspell/Apertium foreign-word route. It is
GaMS/opt-in only: it adds bounded single-word options to the
`moznosti` array — the Apertium `hbs-slv` translation when the
Croatian dictionary knows the word, the Slovenian dictionary does not
and the translation differs from the word, plus the attested close
spellings for a word unknown in the court index. At runtime the tools
are invoked ONLY through bounded local subprocesses (argv array,
never a shell, bounded stdout, hard timeout): the Hunspell
dictionary verdicts run in finite source-ordered chunks under ONE
shared scan deadline; a token unsafe for that line-based bulk
protocol and the composed-view one-word recheck keep the isolated
single-word analyze call under the same shared deadline, and the
Apertium `hbs-slv` translation remains one word at a time; an
operational tool failure preserves the completed original. Every
acceptance, protection and exact-span gate stays in force.

| Key | Type | Meaning |
| --- | --- | --- |
| `enabled` | exact boolean, default `false` | Selects the foreign route for the opt-in GaMS flow. |
| `hunspell_path` | string, default empty | When enabled: existing regular file — the `hunspell` binary. |
| `hr_aff_path` | string, default empty | When enabled: existing regular file — the Croatian `.aff` file (colocated common-stem pair, below). |
| `hr_dic_path` | string, default empty | When enabled: existing regular file — the Croatian `.dic` file (paired with `hr_aff_path`). |
| `sl_aff_path` | string, default empty | When enabled: existing regular file — the Slovenian `.aff` file (colocated common-stem pair, below). |
| `sl_dic_path` | string, default empty | When enabled: existing regular file — the Slovenian `.dic` file (paired with `sl_aff_path`). |
| `apertium_bin_dir` | string, default empty | When enabled: existing directory containing the Apertium tools. |
| `apertium_data_dir` | string, default empty | When enabled: existing directory with the `hbs-slv` Apertium data. |

The resources are operator-provided (for example a system `hunspell`
plus `hr_HR`/`sl_SI` dictionaries and the Apertium `hbs-slv` data);
the repository ships none of them. When enabled, startup requires
`[gams]` enabled, `[coleslaw]` enabled with a schema-v2 index, and
EVERY path above to name an existing resource (regular files for the
five file keys, existing directories for the two `*_dir` keys) — a
missing resource fails startup clearly (no fallback, search or empty
route).

Each language pair must be COLOCATED under ONE common stem:
`<stem>.aff` next to `<stem>.dic` in the same directory (for example
`sl_SI.aff` / `sl_SI.dic`).  This is a hard startup requirement —
the real Hunspell dictionary selector is exactly that bare stem, and
Hunspell 1.7.x rejects a selector carrying the `.dic` extension.
An incompatible pair (different stem, different directory or a
missing extension) fails startup clearly, like a missing resource.

```toml
[foreign]
enabled = true
hunspell_path = "/usr/bin/hunspell"
hr_aff_path = "/usr/share/hunspell/hr_HR.aff"
hr_dic_path = "/usr/share/hunspell/hr_HR.dic"
sl_aff_path = "/usr/share/hunspell/sl_SI.aff"
sl_dic_path = "/usr/share/hunspell/sl_SI.dic"
apertium_bin_dir = "/usr/bin"
apertium_data_dir = "/usr/share/apertium"
```

(adjust every value to the operator-installed resources) Older
external files without the table behave exactly as before (disabled).
Operator rollback: set `enabled = false` (or remove the whole
`[foreign]` table) and restart; no external tool is ever invoked
again.

## Original answer and applied-edit details

Every supported completed plain-text answer automatically carries one root
`llm_language_repair` field with the **original final answer text** and the
exact **begin/end markers of the corrections that were actually applied**
(with no correction, the exact original and an empty edit list). There is no
request header, startup setting or opt-in to enable it.

The retired `X-LLM-Language-Repair-Details` header is matched
case-insensitively and stripped from **all** upstream forwarding on **every**
route; it no longer enables, disables or rejects anything, and on
`POST /v1/responses` every legacy value (absent, `0`, `1`, `2`, empty,
duplicate, case variants) has the same automatic behavior.

A runnable plain-terminal client that displays the delivered answer, the
original answer when returned, and the fixed missing-original message is
documented in [examples/README.md](examples/README.md).

### Example request

An ordinary completed request receives the extension automatically:

```bash
curl -sS http://127.0.0.1:18024/v1/responses \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR-UPSTREAM-KEY' \
  -d '{
    "model": "qwen3.8-27b-rtx3090", "store": false, "stream": false,
    "input": [{"role": "user", "content": [
        {"type": "input_text", "text": "Napiši en kratek stavek o sončnem dnevu."}
    ]}]
  }'
```

### What comes back

For a supported completed `200` plain-text answer (the JSON response root, or
the `response` object of the terminal `response.completed` event in a
completed SSE stream) the proxy returns exactly one root field:

```json
{
  "llm_language_repair": {
    "version": 1,
    "status": "complete",
    "offset_unit": "unicode_codepoints",
    "output_index": 1,
    "content_index": 0,
    "original_text": "abc def",
    "edits": [
      {
        "original_start": 4,
        "original_end": 7,
        "repaired_start": 4,
        "repaired_end": 7,
        "replacement": "xyz"
      }
    ]
  }
}
```

In this example the original answer part was `abc def` (the answer message
is the second output item, hence `output_index: 1`); the applied edit
replaced code points 4..7 (`def`) with `xyz`, so the delivered answer is
`abc xyz` — a same-length replacement, so the repaired offsets equal the
original ones. A length-changing replacement shifts the following
`repaired_*` offsets by the exact code-point difference.

- `output_index` / `content_index` locate the actual answer part inside the
  completed `output` list (a reasoning item before the answer is counted).
- Offsets are **zero-based, inclusive start, exclusive end, Unicode
  code points** — original coordinates for `original_*` and delivered
  coordinates for `repaired_*`. They are **not** bytes, **not** model tokens,
  and **not** JavaScript/browser `string[i]` indices: browsers index strings
  in UTF-16 code units, so a surrogate-pair character (for example many
  emoji) occupies two browser indices but one code point here. Convert with
  `Array.from(text)` (code points), not with byte or UTF-16 lengths.
- `edits` lists only the **final applied corrections** — the edits that
  survived independent acceptance, conflict rollback and final patch
  validation. Candidate, rejected, rolled-back or aborted proposals never
  appear. When nothing was corrected, `original_text` is the exact original
  and `edits` is `[]` (no extra call is made for that).
- The object never contains reasoning, prompts, corpus evidence or rejected
  text. It is presentation metadata: the normal answer stays the repaired
  text, review behavior, cost and usage accounting are unchanged, and no
  extra model calls are made.

### Boundaries and honest failures

The extension is optional presentation and never changes the repair decision
or the delivered answer. When the complete mapping cannot be delivered, the
field is the small fixed object below, with exactly one content-free reason:

```json
{
  "llm_language_repair": {
    "version": 1,
    "status": "unavailable",
    "reason": "DETAILS_TOO_LARGE"
  }
}
```

| Reason | Condition |
| --- | --- |
| `EDIT_MAPPING_UNAVAILABLE` | the exact applied-edit proof is unavailable |
| `DETAILS_TOO_LARGE` | the serialized extension exceeds 1,048,576 UTF-8 bytes |
| `UPSTREAM_FIELD_COLLISION` | the upstream response already carries a root `llm_language_repair` field; the reserved root field is replaced and the answer and other metadata are unchanged |

Unsupported, non-completed, non-200, malformed, structured, stored or
over-capture-fallback responses receive **no proxy-authored**
`llm_language_repair` at all; the existing response semantics are retained.
On any of these paths the answer, status, IDs, usage, citations and logprobs
policy are exactly as for a response without the extension; there is no
partial or truncated original or edit list.

### Payload and compatibility notes

- **Payload duplication.** The automatic extension duplicates the original
  answer text inside the response, so a supported completed payload can be
  close to double the answer size (the extension itself is capped at
  1,048,576 **serialized** bytes — the JSON bytes including escaping and the
  fixed field records, checked in the worst ASCII-escaped serialization
  mode, not a 1 MiB raw-text allowance: a long original with many non-ASCII
  code points serializes larger than its raw length).
- **Clients and gateways may ignore or drop the field.** It is an additive
  namespaced property; strict consumers of the Responses schema should skip
  unknown keys. Source-backed compatibility expectation only: the pinned
  [Codex 0.172.0 parser](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/codex-api/src/sse/responses.rs)
  selects only the known completed-response fields without
  `deny_unknown_fields`, so unknown keys are ignored and the repaired answer
  stays visible. Installed-binary (Codex `0.172.0`) and gateway E2E:
  **NOT RUN**.
- **No new logging.** The extension content is never logged;
  `CONCEPT_TRACE_DIR` tracing behavior is unchanged.
- **Streaming.** In a completed SSE stream the prefix frames (including
  early reasoning) are unchanged and arrive first; the extension appears
  once, in the terminal `response.completed` event only.

## Optional display marking of repaired spans

The same selected TOML file may carry an optional `[display]` table with
up to three keys:

```toml
[display]
mark_spans = false
allow_markdown_runtime = false
# markdown_runtime_token = "MA77RK66DO55WN"
```

| Key | Type, default | Meaning |
| --- | --- | --- |
| `mark_spans` | exact boolean, shipped `false` | When `true`, the delivered assistant answer carries standard Markdown emphasis around the exact repair spans, so a stock Markdown renderer (for example the stock Codex client) shows the repair activity without any special terminal client. |
| `allow_markdown_runtime` | exact boolean, default `false` (omitted = `false`) | Enables the request-scoped runtime trigger described below. |
| `markdown_runtime_token` | exact string, omitted by default | The exact single-line directive token. It must be a nonempty single line without surrounding whitespace whenever it is present, and `allow_markdown_runtime = true` refuses startup without it. `MA77RK66DO55WN` is the documented example token for local trials; choose your own for real use. |

An older file without the `[display]` table keeps the identical disabled
behavior, and an older file with only `mark_spans` stays byte-compatible.
Validation is strict like the other tables: only the documented keys are
accepted, the two boolean keys must be exact booleans and the token key an
exact string; an unknown key, a non-table section, a wrong type, a
malformed token or an enabled trigger without a token refuses startup with
a fixed content-free reason (no value is echoed).

**What is marked, and how.** When enabled, after the answer eligibility
and the repair have concluded, the delivered answer may carry:

- *italic* (`*`) around an actual detected span that was **not** an
  accepted correction (the reviewer kept it, or selection never reviewed
  it);
- **bold** (`**`) around an accepted correction span;
- ***bold italic*** (`***`) where a detection and an accepted correction
  overlap the same interval.

The spans are the detector's own observation from the normal detection
pass plus the accepted edit records: no extra detector or reviewer call is
made, and the unformatted repaired answer with its original-offset proof
stays distinct from this display. Plain text, protected structures,
existing Markdown meaning, graphemes and whitespace are preserved; the
source Markdown is never re-rendered.

**Conservative skips.** A span is left unmarked (skipped) - never a
whole-answer failure - when inserting delimiters would be ambiguous: an
immediately adjacent existing `*`, `_` or backtick delimiter, a
delimiter/link/escape marker inside the span, whitespace at a span edge, a
line break inside the span, or a span whose delivered position cannot be
proved against an accepted edit. Two adjacent spans with different styles
are both skipped, because their delimiter runs would concatenate into an
unproved 4-5 delimiter run at the shared boundary. When nothing
qualifies, the answer is delivered exactly unmarked.

**Metadata.** The automatic `llm_language_repair` object is always the
pre-format proof: `original_text` is the exact original, the `edits` are
the accepted corrections, and the `repaired_*` coordinates refer to the
exact pre-format delivered text (the unformatted repaired answer,
reconstructable as `original_text` plus the `edits`) - not to the marked
wire bytes. Marked responses add exactly one explicit field to that
object, `coordinate_basis: "pre_format_delivered"`; unmarked responses
keep the object byte-identical. If the extended object would exceed the
same 1,048,576-byte serialized cap, the response fails closed to the
exact unmarked answer with the unmodified object.

**Not a linguistic edit.** Marking is style only: it never counts as an
answer-text change for the proxy's own flags or accounting, and a
marked-without-correction response reports no edit.

**Request-scoped runtime trigger.** With
`allow_markdown_runtime = true`, a single request can turn the display on
without the permanent switch. The trigger looks at the **latest user text
message** of one eligible plain-text request only (the string `input` of a
Responses request, or the content of the last user message of a Responses
message list / a Chat Completions `messages` list, including its text
parts) and fires only when one line of that message **equals the exact
token**: no surrounding whitespace, no quoted (blockquote) lines, no fenced
code block content (a fence closes only on a matching-or-longer run of the
same fence character), and no substring matches. `CRLF` counts as a real
line terminator. When it fires, the proxy removes exactly those directive
lines (line plus one adjacent line terminator) before forwarding upstream
— the rest of the prompt, every message field and the message order are
preserved — and applies the display to that one request's answer even when
`mark_spans = false`. Older messages, developer/system/assistant/tool
content and every other field are never scanned. The decision is
request-local: it cannot persist across requests, concurrency, retries or
cancellation, and the next request without the directive is forwarded
byte-identical and delivered unmarked. When the feature is disabled (the
shipped default) or the token does not match, the request bytes and their
framing reach upstream unchanged.

Precedence: the effective display switch for a request is the permanent
`mark_spans` **or** the runtime trigger. When the trigger matches, the
directive line is removed even if `mark_spans = true`.

Stock Codex trial prompt (copy into a Codex chat; the directive line must
stand alone, on its own line, exactly as configured; the blank line makes
the directive unambiguous):

```text
Dobesedno ponovi samo ta stavek: To je presenetliv zapisano, to je presenetliv zapisano.

MA77RK66DO55WN
```

The proxy strips the directive line before upstream forwarding, and the
model's verbatim repeat of the fixture sentence gives the detector its two
known occurrences, so the marked delivery is repeatable without a hosted
LLM-dependent phrasing.

Only supported inbound shapes are eligible (the existing Responses and
Chat Completions candidate gates); anything else is forwarded unchanged.

**Conversation history.** The marked Markdown is part of the delivered
assistant text: it accumulates in the conversation history your
application renders, and later model turns that receive that history see
the delimiters. The `coordinate_basis` field documents that the proof
coordinates are pre-format.

Operator rollback: set `mark_spans = false` (or remove the whole
`[display]` table) and restart the proxy. There is no hot reload: the
switch applies only after restart.

## Remote client (SSH tunnel)

For a client on another host, use an authenticated SSH tunnel to this loopback
listener under your normal access policy; do not change the proxy to a public
bind address. On the client host:

```bash
ssh -N -L 18024:127.0.0.1:18024 YOUR-PROXY-HOST
```

Then use the same local client URL, with an unused local port if necessary.

## Stopping the instance

Use **Ctrl-C** in the proxy's own terminal and wait for the owned workers to finish
cleaning up before restarting. The proxy closes its listener, cancels and closes any
waiting accepted connections, and joins its owned workers on every exit path. No
extra model process is launched, so there is nothing else to stop. If the
`127.0.0.1:18024` port is already occupied, identify the service that owns it
(for example `ss -ltnp` on Linux); do not stop a service you do not own.

## Upgrading

1. Stop the proxy (Ctrl-C) and confirm the port is free.
2. Record the current revision with `git rev-parse HEAD`.
3. Update the checkout to the target revision.
4. Re-run the statistics and index steps **only if the data or importer changed**;
   otherwise keep the existing index. Rebuild into a new path and verify before
   switching `CONCEPT_INDEX`.
5. Re-run the Pandoc step only if the pinned version changed.
6. Restart the proxy and run the [quickstart](QUICKSTART.md) round trip.

## Recovery

- **Failed download** — a refused or failed fetch leaves only its `.part` file.
  Inspect and remove that partial file, then retry; do not delete a completed
  archive.
- **Failed index import** — do not use a partial database. Inspect and remove only
  that new output (or choose a new path) and retry; retain the previous working
  index.
- **Missing index at runtime** — a missing or incompatible index makes repair
  bypass rather than fail startup, so the instance can run with reduced capability.
  The index checks above are essential before calling an instance ready.
- **Wrong or absent Pandoc** — startup rejects the proxy before any traffic is
  accepted. Re-run the Pandoc step and confirm `$CONCEPT_PANDOC --version` prints
  `pandoc 3.7.0.2`.

## Troubleshooting

- **Port already in use** — first stop your own stale proxy if you have one
  (Ctrl-C in its terminal). If another service owns `127.0.0.1:18024`, identify
  and contact its owner; do not stop a service you do not own. The proxy
  defaults to loopback; use `CONCEPT_HOST` for an explicit IPv4 bind address.
- **Startup rejected** — the proxy checks Pandoc presence, exact version and
  positioned-JSON capability, and validates the selected review policy file
  and the legacy `CONCEPT_REVIEWER_TIMEOUT` override before any listener is
  created. A failure message names the finite reason without echoing values;
  fix that specific cause and restart.
- **A request returns `400`** — the request contract rejects unsupported
  capabilities (for example a request `logprobs` or `include` key) before any
  forward. Adjust the request to the supported text profile.
- **Answer unchanged** — expected when there is no eligible suspicion: zero
  reviewer calls. The returned answer text is identical to the completed
  original, while JSON/SSE metadata may still be normalized (for example
  defined `logprobs` removal).
- **A correction is not applied** — the review may decline a span, or the CPU
  evidence may be insufficient for it: that span is simply left unchanged while
  other independently accepted spans in the same answer are still applied. Only a
  technical failure or an unprovable composed validation mapping makes the
  whole optional pass fall back to the completed original; a rejected
  interacting conflict group reverts only its own spans while independently
  supported edits elsewhere are still applied. The proxy never masks a
  failure as a success.
- **Busy endpoint timeouts** — raise the specific `CONCEPT_*` budget for the phase
  that is timing out; the budgets are independent and none of them enables retries.

The proxy **does not provide token probabilities**: defined API `logprobs` metadata
is always removed, so even an unchanged answer may change through metadata removal
while the answer text stays identical. With a repair, only approved exact original
spans change. Citations, annotations, usage, IDs and completion status retain their
defined handling.
