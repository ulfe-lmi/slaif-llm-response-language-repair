# GaMS dataset collection (order 057-a)

Offline, production-shaped GaMS dataset collection and trainer-ready
export.  Stdlib only; every durable path is operator-supplied private
storage (0700 dirs, 0600 files); nothing here touches the runtime
proxy, and no prompt, credential or raw exchange byte ever reaches
operational logs.  Every CLI entry point (``gams_dataset``, teacher,
export) enforces an owner-only umask (077) at startup, regardless of
the umask it inherits; programmatic (library) operation must likewise
set ``os.umask(0o077)`` before creating any durable state.

## Modules

| Module | Owner | Role |
|---|---|---|
| `__init__.py` | shared | Canonical JSON / stable IDs, deterministic group split |
| `store.py` | primary | Private JSONL ledgers and resumable job state |
| `intake.py` | primary | Authorized task intake (parent task ledger) |
| `runner.py` | primary | Opt-in live Qwen answer generation (one outstanding per backend) |
| `capture.py` | primary | Pinned-engine detector capture (actual selected targets) |
| `teacher.py` | secondary | Mistral teacher queue: labeling, blind verification, adjudication, recheck |
| `export.py` | secondary | Trainer-ready first-release export |
| `test_teacher_export.py` | secondary | Focused hermetic integration checks |
| `tests/test_gams_dataset.py` | primary | Focused collector/capture checks |

Stable identities: SHA-256 hex of the canonical UTF-8 JSON array of
the exact ID parts (compact separators, sorted keys, unicode
preserved).  Rows join by IDs only, never by substring.

## Group split

`group_split(group_id)`: integer SHA-256 of `[120037, group_id]`
modulo 100.  Train 0-79, validation 80-89, sealed 90-99.  Assigned
deterministically and recorded once at intake; an existing excluded
group is never reassigned.  The deterministic split is the ONLY
routing truth at export time.

## Teacher queue (Mistral 5 Nano, max reasoning)

```
python -m gams_dataset.teacher \
    --targets <state>/ledgers/targets.jsonl \
    --answers <state>/ledgers/answers.jsonl \
    --archive <state>/exchanges/mistral/exchanges.jsonl \
    --state <state>/state/teacher-state.jsonl \
    [--max-items N]
```

* Labels only ACTUALLY selected targets (`selection_reason: selected`
  with a payload); supplemental rows are never sent to the teacher.
* The task/group/split context is joined by `answer_id` against the
  answer ledger when the target row does not carry it.
* One user message per request: the same visible context GaMS sees
  (`pred`/`izraz`/`za`), candidate suggestions hidden.  Strict JSON
  parse: one object, closed decision vocabulary.
* A proposed REPLACE is blind-verified in a FRESH request: both local
  versions rendered in hash-randomized order, corrected version at
  exactly `_corrected_position(stage, item_id)`; a conflicting first
  verdict goes to a fresh adjudication; teacher-labeled KEEP gets a
  deterministic 10% recheck sample.
* Retry policy: malformed JSON retried once in a fresh request, then
  quarantined; non-completed outcomes use bounded backoff
  (1s, 4s; 3 attempts max).  Failures never become KEEP.
* Two GLOBAL teacher slots, held for the whole owned exchange
  (including retries): the shared `SlotPool` in `teacher.py`.

### Capture seam

```
request_capture(messages, model, effort, attempt_metadata)
    -> CapturedExchange(request_body, http_status, response_status,
                        reasoning, usage, extracted, error,
                        raw_sha256, raw_length)
```

`attempt_metadata` carries `exchange_id`, `job_id`, `stage`, `split`,
`item_id`, `attempt_number`, `stream`, `request_path`, `raw_path`.
The default `gateway_request_capture` is the shared local-gateway
Responses capture (also used by the primary runner): live traffic
requires `GAMS_DATASET_LIVE=1` in the environment; the provider
configuration (base URL, token) is read from the local profile and
never persisted or printed.  The exact request bytes are persisted
EXCLUSIVELY at `request_path` before dispatch, and the raw response
bytes (streamed, as received - including malformed UTF-8 and partial
streams) are appended to `response.raw` as they arrive.  A storage
failure aborts before dispatch.  Tests inject a fake capture with the
same persistence contract.

### Exchange archive (full-exchange contract)

Append-only JSONL (0600): one `dispatched` record before the owned
dispatch (exact messages, stable IDs, split linkage) and one
completion record afterwards (request body, raw file name, raw
SHA-256 and length, response status, API-returned reasoning and
usage, extracted text, content-free error class, outcome, elapsed).
Per-attempt byte files live under
`<archive parent>/attempts/<split>/<exchange_id>/`.  Attempts are
durably numbered per `(split, job, stage)` counting both archive
records and on-disk attempt dirs, so a resume always allocates a NEW
attempt dir and links `retry_of` to the last durable exchange;
interrupted partial bytes are never rewritten.

### Decisions

`teacher-state` rows (last per item wins): `item_id`, `verdict`
(KEEP/REPLACE/WIDER/UNCERTAIN/QUARANTINED), `replacement`,
`verifier_verdict` (`verified`, `verified-adjudicated`,
`identical-as-keep`, `both-acceptable`, `adjudicated-both-acceptable`,
`rechecked`, ...), `instruction_revision`, `attempt_count`,
`exclusion_reason`, `label_exchange_id`, `verify_exchange_id`.
Each pointer names the attempt whose parsed response determined that
stage's result - the successful retry when one succeeded, otherwise
the final attempt that established the failure; null only when the
stage dispatched no exchange.  The archive retains EVERY attempt,
linked by `retry_of`.
Resume: final decisions are no-ops; transient owned-exchange
failures (`transport-failure`, `verify-failed`) re-drive with fresh
attempts.

## Trainer export

```
python -m gams_dataset.export \
    --tasks <state>/ledgers/tasks.jsonl \
    --answers <state>/ledgers/answers.jsonl \
    --targets <state>/ledgers/targets.jsonl \
    --decisions <state>/ledgers/decisions.jsonl \
    --excluded-groups <state>/ledgers/exclusions.jsonl \
    --output <private>/release-XXXX
```

The decisions ledger accepts plain decision rows or teacher-state
rows (last per item wins).  `--decisions` rows are joined to
targets/answers/tasks by IDs only.

Release layout (trainer-visible `<output>`, 0700):

* `train.jsonl`, `validation.jsonl` - one `messages` array per line;
  user content is the EXACT production serializer payload string,
  assistant content the serialized `{"replacement": ...}` object
  (`null` for KEEP).  No chat template - the loader applies it.
* `metadata/train.jsonl`, `metadata/validation.jsonl` - row-aligned
  sidecars (operator-fixed field order: row_id, source_group_id,
  canonical_document_id, response_id, parent_row_id,
  generator_model, generator_quantization, generator_settings,
  target_start, target_end, target_type, error_category, decision,
  candidate_stratum, candidate_origin, acceptable_replacements,
  label_model, verification_model, verification_status,
  augmentation_type, split, group_step, local_view).  Document-origin
  fields are null for fully original tasks.
* `manifest.json` - `splits[split].sha256` for train and validation
  (the loader verifies the file by this digest) plus the row-aligned
  sidecar hashes (`metadata_sha256`) and row counts.
* `manifests/split-groups.jsonl` (deterministic group assignment;
  train/validation groups only), `manifests/exclusions.jsonl`
  (group/item/sample refusals), `manifests/checksums.sha256`
  (sha256sum format, relative paths).
* `statistics.json` (train/validation detail; sealed only as a
  content-free row-count commitment), `DATASET_CARD.md`.
* `private/lineage.jsonl` - row_id to item/answer/task/group/exchange
  IDs (no content).

Sealed release: a SEPARATE restricted sibling directory
`<output name>-sealed` (0700) with `sealed.jsonl`,
`metadata/sealed.jsonl`, its own `manifest.json`,
`manifests/split-groups.jsonl`, `manifests/exclusions.jsonl`,
`manifests/checksums.sha256`, `statistics.json` (full sealed detail)
and `private/lineage.jsonl`.  Sealed group identities, exclusions and
detailed stats never appear in the trainer release.

Fail-closed gates (refusal => recorded exclusion, abort => no
output): task/answer identity agreement (group_id, split),
authoritative deterministic split, target span/payload equality
against the exact original answer text (`0 <= start < end`), exact
payload shape, positivity (KEEP without exclusion, null replacement
and no unresolved recheck; REPLACE only with `verified` /
`verified-adjudicated`), intake `blocked_splits` honored per split,
duplicate identity rows, unsafe output paths (symlink, overlap with
inputs, non-empty dir).  After every write the release is re-read and
every checksum verified; a failure removes the partial output.

Training balance: plan target KEEP/REPLACE approximately 1:1 in
TRAINING ONLY - all positive REPLACE rows are kept, positive KEEP
rows are subsampled deterministically (stable hash ranking) to match;
validation keeps the natural mix.  `generator_quantization` uses the
operator-confirmed alias mapping `qwen3.8-27b` -> fp8,
`qwen3.8-27b-rtx3090` -> q4, `unreported` for anything else.

Deterministic: a re-run over the same ledgers is byte-identical
(no timestamps in content).

## Focused checks

```
OAP_ROLE=coding python -B -m pytest scripts/gams_dataset -q
```

Hermetic: synthetic ledgers, injected capture, no network, no
private paths.
