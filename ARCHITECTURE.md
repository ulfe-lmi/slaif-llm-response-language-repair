# SLAIF LLM Response Language Repair — Architecture

| | |
| --- | --- |
| Revision | 2.12, 2026-12-14 — current runnable architecture |
| Prior revision | 2.11, SHA-256 `9dc12a97a6ea30b976f7400c8fba0f99eeb98b8a5324fd1533a6a82d5fc0a31b` |
| Authorized base | `6cc90d5fcc3c6ce986c50cd210e42c5624015408` |
| Product agreement | [PLAN.md](PLAN.md) — protected, unchanged by this revision |
| Compact projection | [ARCHITECTURE-for-agents.md](ARCHITECTURE-for-agents.md) |
| DHA register | [CRITICAL.md](CRITICAL.md) |

Revision 2.12 adds the opt-in COLESLAW domain repair routes and a configurable process-wide external-reviewer concurrency bound, over the schema-v2 COLESLAW index of the same order. The same immutable startup TOML snapshot may carry an optional `[grammar]` table (exact boolean, shipped `false`; enabling it requires the enabled `[gams]` + `[coleslaw]` routes and a schema-v2 index, all validated before any bind with the fixed content-free refusals, no fallback): the validated read-only index is opened ONCE before bind and the bounded demonstrated grammar route runs over the SAME immutable original and protection proof — the six demonstrated constructions (numeral, adjective, determiner, preposition, participle, coordinated participle), each with a bounded same-lemma ranked option set (0–4, structurally re-bounded, never the original; no attestation of the whole new phrase required), the demonstrated compatibility vetoes (agreement, dominant verb reading, dual reading), the comma-ambiguity veto and the protected-gap/protected-unit abstentions — and a demonstrated disagreement becomes ONE exact original-slice candidate at the fixed score 1.1 (above every legacy score) whose options ride ONLY in the GaMS `moznosti` array. Separately, an optional `[foreign]` table (exact boolean, shipped `false`; requires the enabled `[gams]` + `[coleslaw]` routes, a schema-v2 index and the eight operator resource paths — five regular files (Hunspell binary, Croatian and Slovenian aff/dic pairs) and two directories (Apertium) — all naming existing resources, validated before bind) adds the demonstrated Hunspell + Apertium foreign-word route: bounded local subprocesses only (argv arrays, never a shell, one isolated word per call, bounded stdout, hard timeout), with `hbs-slv` translation options (Croatian-dictionary-known, Slovenian-dictionary-unknown, differing from the original) plus attested close spellings for court-index-unknown words. Both domain routes merge into the unchanged deterministic selection (score sort, strict non-overlap, length-scaled maximum) AFTER the COLESLAW pass; a surviving grammar-route edit additionally survives composed validation only if the route re-derives its replacement for the exact rebased slice in the composed view (the view excludes the record's own edit, so a standalone fix is never self-defeating); an operational lookup/tool failure fails closed with a fixed content-free label and the exact completed original, and every non-domain construction keeps the pre-051-a detector call byte-identical. Finally, the `[review]` policy gains the twelfth exact positive-integer key `review_max_concurrency` (shipped default 1): the process-wide bound on SIMULTANEOUS external reviewer requests across ALL client requests and BOTH review routes. At the shipped default 1 the historical strictly-sequential behavior is preserved byte-for-byte (at most one batch in flight); at a value above 1 the independent batches — all client requests, both routes and the independent batches of ONE completed answer — share the process-wide slots: a slot is acquired for the WHOLE owned exchange (including its bounded transport timeout) and released in a `finally` on success, error and cancellation, so a failed or cancelled exchange never leaks a slot; the response dispatches its batches concurrently via a response-local bounded executor (a further batch never starts while all configured slots are held; a post-slot pre-dispatch cancellation check starts no new owned exchange) while the records are reassembled in ORIGINAL submission order (the deterministic application order is a property of the engine, never of the slot holder); the review budgets, per-exchange deadlines, streaming semantics and the request-local attempt ledger (now per-exchange attribution) are unchanged, and zero, negative, boolean or non-integer values refuse startup with a fixed content-free reason. The contracts are in §9, §10, §12 and §14; the revision record is §18.14.

The 2.3 length-scaled review — frozen-original CPU pass, allowance B = ceil(N / characters_per_call) (characters_per_call default 1,024: 0 for empty, B ≤ 32 at the default analysis gate), up to B fresh isolated same-model batch-v1 requests (sequential at the shipped concurrency default), one immutable per-instance `[review]` policy loaded once at startup, reviewer-only wire effort `reasoning = { "effort": … }` defaulting to `low` — is retained, as are exact original spans, mandatory pinned Pandoc, strict independent acceptance, one composed validation, admission, evidence quotas, envelopes and failure semantics; any batch preparation/transport/structural/incomplete failure still stops later batches and returns the completed original answer text (defined-location logprobs removal still applies), and the request-local ledger still counts actual owned dispatch attempts 0..B with known-or-unknown aggregate usage. This is a D0 owner-directed default-enabled linguistic-verification option under the pinned order; the change-control law is in [§18](#18-change-control-and-revision-record).

On this page: [Purpose](#1-purpose-and-scope) · [Boundary](#2-system-boundary) ·
[Invariants](#3-fixed-product-invariants) · [Components](#4-components-and-module-ownership)
· [Lifecycle](#5-request-and-repair-lifecycle) · [Spans and
Pandoc](#6-text-spans-and-the-pandoc-original-mapping) · [Protection](#7-protected-material)
· [Evidence](#8-corpus-evidence-and-read-only-index) · [Detection](#9-cpu-detection-and-target-selection)
· [Review](#10-isolated-qwen-review) · [Acceptance](#11-strict-acceptance) ·
[Patching](#12-exact-patching-and-composed-validation) ·
[Metadata](#13-response-metadata-and-the-no-probability-policy) ·
[Resources](#14-bounded-resources-cancellation-and-failure) · [Security](#15-security-privacy-and-protected-environment)
· [Evidence limits](#16-evidence-boundaries) · [Document roles](#17-document-roles-and-authority)
· [Change control](#18-change-control-and-revision-record)

## 1. Purpose and scope

SLAIF LLM Response Language Repair is a local proxy: an operator installs it
from this repository and runs it in the foreground, bound to loopback by
default. It is not a
hosted service, and deployment/release authority is distinct from software
correctness (LR-014) — nothing in this document claims a release.

The product completes Slovenian natural-language responses with conservative
malformed-form, morphology and contextual word/short-phrase repair:

1. It waits for a **complete** answer from an existing Responses API model.
2. It selects a few suspicious words or short phrases at exact original
   coordinates, bounded by CPU evidence from a read-only statistics index.
3. It optionally asks the same model, in a fresh isolated request, whether each
   target is natural and appropriate in context.
4. It applies a replacement only when independent CPU evidence supports it, and
   it preserves every code point outside the approved spans.

### 1.1 What is real, and what is a proposal

Three layers must not be conflated:

- **Runnable proxy (implemented):** the loopback proxy in `concept-verification/`.
  Sections 2–16 describe this.
- **Library scaffold (historical, not the entry point):** the separate `src/`
  package and the module boundaries in old §4.1 are historical engineering
  boundaries — not the runnable proxy and not a claim that a packaged library is
  implemented.
- **Engineering proposals (PLAN):** numeric module/contract choices, the
  eight-target default, and the `detect_only`/`shadow`/`strict`/`experimental`
  acceptance ladder were proposals. The runnable proxy implements a subset with
  its own verified limits; this document reports the actual values and does not
  present proposals as implemented.

## 2. System boundary

The product is a single **parent Python 3.12 process** bound by default to
`127.0.0.1:18024`; `CONCEPT_HOST` (any IPv4 address) and `CONCEPT_PORT`
(1–65535) are operator-configurable, and an invalid default fails startup
before any bind. Its accepting loop hands each admitted connection to the one
fixed owned handler worker; bounded owned child processes are the only other
processes it starts: the one-shot DNS resolver for a **named** main-upstream
host (`upstream_setup.py`; an IP-literal host needs no resolver child), the
reviewer transport, and Pandoc. It sits between a local client and an existing,
operator-controlled Responses API model (Qwen), owns no conversation store, and
makes no public-network claim.

Two handler modes share the listener. The default **transparent** mode
(`CONCEPT_PASSTHROUGH=1`) relays every route and protocol and applies this
document's repair contract only to eligible Responses traffic; the legacy
**strict** mode (`CONCEPT_PASSTHROUGH=0`) serves `POST /v1/responses` only
(other paths `404`), is pinned to loopback, and keeps `stream: true` fully
buffered and delayed.

The proxy talks to the model through **two** routes:

- **Main hop** — the client's validated request is forwarded to the main
  upstream using the **client's** forwarded `Authorization`. The complete answer
  is captured and bounded before any repair work.
- **Isolated review hop** — a fresh, non-streaming reviewer request is sent to a
  private reviewer route using a **separate** reviewer key (`QWEN_API_KEY`). It
  never borrows the main conversation, never recurses through the public repair
  endpoint, and accepts no caller-supplied destination.

The CPU side also reads a **read-only SQLite evidence index** and invokes the
**mandatory pinned Pandoc 3.7.0.2** for structural protection. Neither is a
network resource; the index is opened read-only and never created or written.

```mermaid
flowchart TD
    c["Local client<br/>(loopback by default)"]
    p["SLAIF proxy<br/>one parent process"]
    m["Main upstream Qwen<br/>client key forwarded"]
    r["Reviewer Qwen<br/>separate key, fresh request"]

    c <--> p
    p <-->|main hop, complete answer| m
    p <-->|review hop, strict JSON proposal| r
```

Local CPU resources (no network): the **read-only SQLite evidence index**
(opened read-only, never created or written) and the **mandatory pinned Pandoc
3.7.0.2** (owned child, structural protection only).

The main hop and the review hop for one answer are **sequential**. Other users
may generate concurrently on the shared model, but this design makes no claim
that one proxy process adds GPU capacity.

## 3. Fixed product invariants

The protection, source-proof, Unicode and patch-integrity invariants in
this architecture describe the all-enabled default. The explicit operator
opt-outs in §7.1 qualify those named checks only. Fundamental typed
in-range code-point geometry, response/schema validity, finite resource
limits, transport/completion/cancellation semantics and truthful metadata
remain applicable in every configuration.

The identifiers LR-001…LR-014 are stable references for work orders, compact
views and tests. They express the agreed design and its safety boundaries; each
is implemented by the runnable proxy as described in the following sections. The
PLAN basis column is retained from revision 1.1 for traceability.

| ID | Mandatory invariant | PLAN basis |
| --- | --- | --- |
| LR-001 | Complete main generation and capture before CPU review, repair inference and delivery of answer text; verify supported upstream completion, not socket closure alone. No provisional answer original to the user; initial exposed reasoning (never an answer, never repaired) may be forwarded early per §5.3. | §§1, 3, 11.3 |
| LR-002 | CPU evidence chooses whether review is warranted; no eligible suspicion means zero review calls and unchanged text. Missing evidence does not prove error. | §§1, 7 |
| LR-003 | Review targets are preassigned words or short phrases at original coordinates, not model tokens or unrestricted sentences. | §§1, 7.2, 8 |
| LR-004 | Ask about the suitability of the specific expression; permit `keep` and `needs_wider_edit`; do not demand a change. | §8 |
| LR-005 | Construct a new isolated review request; never contaminate the main conversation, inherit its linkage, or recurse through repair. | §§4, 11.2 |
| LR-006 | Reviewer output is an untrusted local proposal; code validates and inserts replacements. The model never regenerates the answer. | §§8–10 |
| LR-007 | Preserve every original substring outside accepted spans, including protected material and original formatting. | §§5, 10 |
| LR-008 | Preserve `EXACT`, `CENSORED` and `UNAVAILABLE` evidence semantics; missing truncated data is not zero. | §6 |
| LR-009 | Strict acceptance needs appropriate independent evidence; frequency or self-reported model confidence alone is insufficient. | §9 |
| LR-010 | Use bounded, one-pass review; no automatic generative correction/retry loop. | §§3, 13 |
| LR-011 | Optional repair failure preserves an already safely captured original; never mask main errors, incomplete output or hard capture limits. | §13.3 |
| LR-012 | Reuse the existing Qwen; CPU-side repair infrastructure must not load another large GPU model or mutate the protected deployment. | §§1, 11–13 |
| LR-013 | Production logs contain no user text, target/replacement strings, prompts or secrets; evaluation is separately authorized. | §13.4 |
| LR-014 | Code correctness, model compatibility, linguistic benefit and deployment/release authority require separate evidence. | §§14–16 |

## 4. Components and module ownership

The proxy is one Python 3.12 parent process. The accepting loop never runs a
request itself: admission decides first, then the single fixed owned handler
worker handles each admitted connection end to end. Every request therefore runs
under one **per-request cancellation scope** over the exact accepted socket, and
no owned non-daemon worker or bound listener outlives the real entry point. The
modules below are the current runtime boundaries in `concept-verification/`:

| Stage | Module | Owns |
| --- | --- | --- |
| Admission | `request_admission.py` | Queue/socket handling **before** any handler work: 1 active + 16 waiting under one absolute monotonic queue deadline; one fixed content-free `503` before intake, forward, engine or review work |
| Intake | `client_transport.py` (strict) and `passthrough.py` (transparent) | Mode-specific framing and size checks (§5.2): strict rejects any `Transfer-Encoding` and `Content-Length` over 2,000,000 bytes (`400`/`413`); transparent accepts `chunked` within 256 MiB, an absent `Content-Length` is an empty body (`400` `REQUEST_FRAMING_INVALID` / `413` `REQUEST_TOO_LARGE`); body-completeness (`400`) and intake-timeout (`408`) rejections — zero main work |
| Request contract | `responses_contract.py` | The supported request profile (§5.1); `400` rejections never reach main generation. Contract validation is **not** in `request_admission.py` |
| Cancellation | `request_lifecycle.py` | The one per-request scope over the exact accepted socket and its owned watcher |
| Main hop | `upstream_setup.py`, `header_transport.py`, `capture_transport.py` | Upstream connection (owned resolver child for named hosts) and bounded complete capture before any repair |
| Protection | `pandoc_protection.py` | The owned Pandoc child (pre-allocated `Popen`) and the granted/denied intervals; never renders the answer |
| Detection | `runtime_detection.py` | Bounded original-coordinate targets; the selection maximum is the length-scaled B × targets_per_call (no hidden fixed cap) |
| Corpus | `runtime_corpus.py` | A strictly read-only index handle, opened only after the completed answer is admitted to analysis and closed on every path |
| Review | `review_policy.py`, `batch_review.py`, `qwen_client.py`, `review_transport.py` | The immutable per-instance review policy (loaded once before listener/model/corpus work), the batch-v1 body and the fresh batch requests (sequential at the shipped concurrency default; owned child/IPC transport carrying the configured caps); never writes files or mutates conversation state |
| Acceptance and patch | `runtime_acceptance.py`, `composed_validation.py`, `repair.py` | Strict lexical acceptance, composed group recheck, exact patch |
| Details | `repair_details.py` | The §13.1 automatic contract: the exact final-edit ledger proof (composition, arithmetic offsets, delivered-slice recheck), bounded size construction, the fixed unavailable objects and the single root field; pure module, no I/O or state |
| Delivery | handler worker in `proxy.py` | The final response under the delivery budget; the only place that turns a cancellation into the quiet abort |

Each phase owns its own bounded resources (owned child processes, sockets,
corpus handles, cursors, guard timers) and releases them on every path. The
processing order of the owned stages is:

```mermaid
flowchart TD
    a["1 Admission<br/>queue, 503 bound"]
    b["2 Intake and contract<br/>framing, body, profile"]
    c["3 Cancellation scope<br/>over exact socket"]
    d["4 Main hop<br/>forward, bounded capture<br/>(stream: §5.3 early prefix)"]
    e["5 CPU analysis<br/>Pandoc spans, detection"]
    f["6 Review hop<br/>fresh batches, slot-bounded<br/>(sequential default), optional"]
    g["7 Acceptance and patch<br/>strict, exact spans"]
    h["8 Delivery<br/>bounded emission"]
    i["Read-only index"]

    a --> b --> c --> d --> e
    e -->|targets| f --> g --> h
    e -->|no targets| h
    e -.-> i
```

The historical `src/` library and the module table in the old §4.1 are **not**
this entry point and are retained as historical boundaries, not a claim that a
packaged library exists.

## 5. Request and repair lifecycle

A request either fails **before** the main call (admission and intake in both
modes; request-contract rejection in strict mode — zero main work; in
transparent mode non-eligible traffic is simply relayed) or, once the main
answer is fully and validly captured, enters the **optional** repair path.
Optional repair failure is a **fail-closed original**, not an error, and it
can neither recover a
main failure nor change the original completion status.

Admission, intake and contract rejections happen first, with zero main work
(§5.2). From the validated request, one path is:

Completed 200 path:

```mermaid
flowchart TD
    v["Validated request<br/>cancel scope started"]
    f["Main hop<br/>complete bounded capture<br/>(stream: proven reasoning prefix<br/>forwarded early, §5.3)"]
    c["Completed well-formed 200?"]
    p["Eligibility, Pandoc spans,<br/>bounded detection"]
    r["Sequential isolated review batches<br/>fresh strict-JSON, ≤B calls"]
    a["Strict acceptance<br/>and composed validation"]
    d["Exact patch, logprobs removed,<br/>automatic details once at delivery (§13.1),<br/>bounded delivery<br/>(stream: tail after sent prefix, details terminal-only)"]

    v --> f --> c
    c -->|yes| p
    p -->|targets| r --> a --> d
    p -->|no targets| d
```

Non-completed outcomes (same capture point):

```mermaid
flowchart TD
    c2["Upstream result<br/>not repair-eligible"]
    n["Recognized non-200 JSON/SSE:<br/>status preserved, logprobs removed,<br/>malformed body unchanged"]
    w["Well-formed 200, unsupported or<br/>explicitly incomplete/error envelope:<br/>no repair, status/error preserved,<br/>logprobs removed"]
    e1["Malformed main: strict 502,<br/>transparent raw byte-identical;<br/>pre-emission truncation: 502;<br/>never repaired"]
    e2["After emission starts: unprovable tail<br/>or transport failure:<br/>quiet close, no fabricated completion"]

    c2 --> n
    c2 --> w
    c2 --> e1
    c2 --> e2
    n ~~~ w
    w ~~~ e1
    e1 ~~~ e2
```

### 5.1 Supported request profile

In the default **transparent** mode the proxy relays every route and protocol,
modifying only recognized Responses and Chat Completions traffic: eligible
requests enter the repair path, and recognized Responses and chat bodies have
defined `logprobs` removed (§13). The repair-eligible subset of
`POST /v1/responses` traffic is the narrow actual predicate: identity encoding; `store` exactly `false`;
`background` absent or `false`; `previous_response_id` and `conversation`
absent or null; `stream` a boolean; and plain-text output (`response_format`
and `text.format` type `text`). Tools, function calls, images and
multimodal/history input are **forwarded as delivered and are not
eligibility blockers**: the *answer* must independently satisfy the completed
output profile below, and a plain final answer is repaired even when the
request carries tools. Structured output and stored requests are non-eligible
and bypass repair (still receiving the §13 normalization).

The legacy **strict** mode (`CONCEPT_PASSTHROUGH=0`) serves
`POST /v1/responses` only (other paths `404`) and enforces the narrow request
contract before any forward: stateless input is either one nonempty text
string or a **client-managed text-only message sequence** — a bounded number
of messages, each exactly `role` + `content`, with `role` one of `user`,
`assistant`, `system` or `developer`, and `content` a nonempty bounded string
or a nonempty list of `input_text` parts. `store: false` is required;
`previous_response_id`, `conversation` and `incomplete_details` are rejected
(stored chaining is unsupported); no tools, function calls, images or
structured output; no request `logprobs` or `include`. `stream: false` returns
JSON;
`stream: true` returns the documented delayed-SSE profile, except that in the
transparent mode initial exposed reasoning is forwarded early per §5.3 (the
legacy strict mode keeps SSE fully buffered and delayed). In strict mode Chat
Completions, health and models-list endpoints do not exist (`404`); in
transparent mode the health and models-list endpoints are ordinary relayed
routes, while the Chat Completions endpoint is the second inbound repair
route below (its non-eligible traffic is relayed with the §13
normalization).

The transparent mode supports that second route, `POST /v1/chat/completions`
(JSON and SSE), classified before the generic passthrough. The request-side
predicate is narrow: identity encoding and a strict JSON object whose
`stream` flag (absent = `false`) is a real boolean; an explicitly present
`response_format` must be the plain-text marker, so structured output
(`json_object` / `json_schema` or any other shape, including JSON strings in
`message.content`) is excluded. No other request-side rejection: `tools`,
`n`, `stream_options` and every other field are the upstream's concern and
are decided on the response. The repair-eligible chat response is exactly ONE
completed assistant string choice: `object: chat.completion`, a single
choice (index absent or 0) whose message carries role `assistant` and a
nonempty string content, `finish_reason` exactly `stop`, and no
`tool_calls` or legacy `function_call` anywhere on the choice or message;
nonempty offset-based `annotations` are unprovable beside an edited answer
and decline repair (an empty list or absence is supported). Multiple
choices, tool calls, legacy function calls, non-stop finish, non-string or
empty content, non-chat objects and malformed envelopes are non-eligible:
they receive the §13 chat normalization with zero review and are
otherwise unchanged (malformed bodies byte-identical). The JSON and SSE
paths share the unchanged repair engine, reviewer slots, pinned Pandoc
protection and exact original-span patch integrity; the legacy strict mode
stays Responses-only.

Client-managed history means the next turn's input is the client's own message
sequence carrying the **delivered final answer** from the previous turn: the
proxy never injects the original draft or reviewer messages and never rewrites
client input history. Main usage is preserved as reported; review usage is
separate, request-local and reset per request (unknown when absent or invalid —
never zero, never carried over); the edited answer length is not an inference
bill.

The repairable **completed output profile** is narrow and exactly typed.
`object: response`, exactly `status: completed`, and `error` absent or null.
Declarations: `store` and `background` absent, null or exactly boolean
`false` (nothing is coerced); `previous_response_id`, `conversation` and
`incomplete_details` absent or null. `output` is a list holding at most one
recognized noneditable reasoning item (completed or unmarked) preceding
exactly one assistant message: `role: assistant`, `status: completed`, `id` a
nonempty string, with exactly one `output_text` part holding a nonempty string
and `annotations` absent or `[]`. This response profile is a separate
contract from the §5.1 request profile. Conflicting statuses, extra answer
parts, tools/refusals, unknown output variants, nonempty aligned
`annotations` (metadata abstention) and malformed ids all decline repair: the
well-formed 200 passes through unchanged with zero calls and is **not** a main
failure (§5.2). Defined `logprobs` removal runs before and independently of
this eligibility check — it never gates, enables or changes repair (§13).

### 5.2 Failure and error contract

| Stage | Failure | Response | Main work |
| --- | --- | --- | --- |
| Admission | Queue full or 2 s wait deadline missed | fixed content-free `503` | none (before intake) |
| Intake framing (strict) | Repeated `Content-Length` (even equal), comma lists, any `Transfer-Encoding`, any `Expect` | content-free `400` `REQUEST_FRAMING` + close | none |
| Intake length (strict) | Missing, nondecimal (including signed) or over-2,000,000-byte `Content-Length` | content-free `413` + close (internal rejection reason `REQUEST_LENGTH`; no wire JSON code) | none |
| Intake body (strict) | Fewer bytes delivered than advertised | `400` `REQUEST_BODY_INCOMPLETE` + close | none |
| Intake framing (transparent) | Repeated `Content-Length` or `Transfer-Encoding`, combined `Content-Length` + `Transfer-Encoding`, comma, nondecimal or overlong `Content-Length`, non-`chunked` encoding, invalid chunk framing or trailers, fewer bytes delivered than advertised | content-free `400` `REQUEST_FRAMING_INVALID` | none |
| Intake size (transparent) | Declared or chunk-decoded body over 256 MiB | content-free `413` `REQUEST_TOO_LARGE` | none |
| Intake (transparent) | Absent `Content-Length` without `Transfer-Encoding` | accepted as an empty body | none |
| Intake | Intake deadline expired mid-read | bounded best-effort `408` `REQUEST_INTAKE_TIMEOUT` | none |
| Request contract (strict mode) | Unsupported capability or invalid request | `400` `invalid_request` + bounded reason | none; transparent mode relays non-eligible traffic |
| Details header (both modes) | none — `X-LLM-Language-Repair-Details` is never parsed or validated; it is stripped case-insensitively from all upstream forwarding regardless of presence or value (absent, one or many, `0`/`1`/empty/invalid/duplicate, case variants all identical; no `400` on any value) | — (no wire effect; the §13.1 details are automatic on supported completed `200` answers with or without the header) | — (no main-work gate) |
| Main hop (both modes) | Upstream/setup/header/capture failure; a body that ends short of its declared length, detected inside the bounded capture before emission | `502` upstream protocol error before the response is emitted; for `stream: true` after emission starts, the §5.3 quiet-close contract | main attempted, no repair |
| Main hop (strict mode) | 200 mode mismatch (declared `stream` versus observed content type); incomplete SSE without terminal; malformed main JSON (invalid UTF-8, duplicate keys, nonfinite numbers, non-object); over-limit body | `502` (`RESPONSE_MODE_MISMATCH` on mode mismatch) | main attempted or complete, no repair; transparent instead uses the actual content type, delivers the §5.3 tail, passes a malformed envelope through byte-identical and falls back to bounded raw passthrough |
| Repair | Technical optional-stage failure (Pandoc, evidence, batch, transport); one rejected proposal is simply not applied | completed original for whole-pass failures; surviving edits delivered otherwise | main complete |
| Stream (§5.3, transparent) | Client stall or disconnect beyond the delivery budget, write failure, declared-length truncation, or no usable tail after emission has started | quiet close; partial bytes are never labelled completed; no terminal event or `[DONE]` is invented | main complete or partial; no review after cancellation |


Completion is checked against the supported upstream protocol, not socket
closure (LR-001). A well-formed upstream envelope that is unsupported, or that
explicitly carries an incomplete or error status, is **not** a main failure:
its status, finish and error semantics are preserved through delivery while
defined `logprobs` are still removed (§13).

### 5.3 Streaming early-reasoning profile (transparent SSE)

For `stream: true` on a repair-eligible 200 `text/event-stream` (identity
encoding), the proxy forwards the **initial exposed reasoning prefix** as
frames complete while the body is still captured; from the first unproven
frame on, the ordinary whole-body path decides the tail. No answer text is
ever forwarded early. A complete frame is forwarded only when its structure
is explicitly proven reasoning: a proven reasoning item (a `reasoning` output
item whose carried parts are all proven), a proven reasoning or summary part
(part types `reasoning_text` and `summary_text`), a reasoning or summary text
delta (the `reasoning_text` and `reasoning_summary_text` families), a
`content_part` frame only when its part is a proven reasoning part, or a
response-start lifecycle snapshot whose `output` list is proven reasoning-only
(a missing snapshot or list is unproven and buffers), or — for a top-level
`response.created` or `response.in_progress` event only — the proven minimal
start snapshot: event keys exactly `type`/`response`/`sequence_number` with a
real nonnegative integer sequence number (a JSON boolean is not an integer),
response keys exactly
`id`/`object`/`status` with a nonempty string `id`, `object` exactly
`response`, `status` exactly `in_progress`, and `output` ABSENT (not null), so
the complete allowed structure carries no answer payload; the proof is
structural, never inferred from a provider or model name, `response.queued` is
not covered, and every deviation falls back to the general snapshot rule,
where an absent `output` remains unproven. Embedded
`response`/`item`/`part`/`output` carriers must themselves be proven
reasoning-only. Terminal events and the `[DONE]` marker, malformed frames,
unknown field lines, duplicate labels, a missing JSON `type`, and a label that
mismatches the JSON `type` all buffer instead of guessing; `event`/`id`/`retry`
labels honor the SSE spec's single optional space after the colon, `data`
keeps its post-colon bytes, and framing-only empty frames pass through.

Forwarding is **one-way**: the first unproven frame is the buffer boundary,
irrevocably buffering that frame and every later one; frames are never
reordered, reclassified or replayed. Each forwarded frame uses the strict
parser's own object with defined `logprobs` removed at the same locations and
re-rendered by the shared renderer, so the sent prefix is frame-identical to
the whole-body transform's output for the same ordinals; after a valid
completed envelope, the tail is the transform's remaining blocks and a
per-ordinal comparison against the sent prefix must match exactly; an ordinal
mismatch degrades to the normalized tail, and a non-recoverable validation
failure yields no tail at all. An envelope that is not a valid completed one
passes the tail from the boundary with the owner's unconditional defined-
logprobs removal (zero review); a malformed tail stays byte-identical, as
does the over-limit raw fallback.

After the status and headers are sent, every tail that is produced is
delivered, and the connection then ends honestly with no fabricated terminal:
a framing-complete tail that is incomplete, failed, unsupported or otherwise
not a valid completed envelope passes from the boundary with the §13
normalization, a malformed tail stays byte-identical, and the over-limit
fallback continues raw. The connection is closed **quietly** — no second
response, no terminal event or `[DONE]` is invented, and partial bytes are
never labelled completed — when no usable tail exists or the transport itself
fails: a stream with proven reasoning frames but no boundary (no answer, no
terminal), an unprovable result after the prefix, a client that stalls or
disconnects beyond the delivery budget, a write failure, or a body that ends
short of its declared length. The delivery budget
(`CONCEPT_DELIVERY_TIMEOUT`) bounds prefix
emission by **cumulative active client-write time** — only real write/flush
time of the status/headers and each prefix frame counts; upstream capture and
optional review waits are excluded and never arm or extend the clock. The
buffered tail then goes out under one fresh delivery deadline anchored at its
emission, and client cancellation aborts request-owned work without starting
a new review.

The §13.1 details are automatic and are never part of the forwarded prefix
and never forwarded early: they appear exactly once, in the terminal
`response.completed` event only, as part of the tail transform, and every
prefix frame stays frame-identical to the extension-free output.

### 5.4 Chat streaming profile (transparent SSE)

For `stream: true` on a 200 `text/event-stream` Chat route (identity
encoding), the proxy streams the **initial reasoning prefix** as frames
complete while the body is still captured, and holds every answer field
until completion. The chat wire is strict: each frame is exactly one
`data:` line (no `event`/`id`/`retry`/comment fields), the terminal frame
is exactly `data: [DONE]`, and every JSON frame is a strict object with
`object: chat.completion.chunk` and a consistent, non-conflicting chunk
`id`. A frame is forwarded early only when it carries no choice-0 content,
no `finish_reason` and no usage and is not `[DONE]`: a MIXED
reasoning/content frame emits a **reasoning-only projection** (envelope
plus the nonempty string `reasoning` / `reasoning_content` fields)
immediately, and the matching residual, which omits the projected
reasoning, is held, so no field is replayed and answer text never leaves
early. Content frames, usage-only (`choices: []`) frames, the finish frame
and `[DONE]` are deferred, preserving the wire order content → stop
→ usage → `[DONE]` on the tail. Repair runs exactly once, and only
after a valid one-choice `stop` finish + `[DONE]` with nonempty assembled
content: the shared engine start is the lazy repair callback, so
zero-review and ineligible streams never touch the engine. An accepted
edit places the full repaired text in the first nonempty content frame
(later content frames drop `content`, keeping `delta`); reasoning fields
stream at their original positions; the §13.1 details ride the finish
frame's chunk object exactly once, with or without an accepted edit.
Ineligible or malformed streams flush the held original answer fields
without review and switch to the §13-aware one-way raw passthrough
(unchanged frames keep their bytes, including CRLF); an unterminated raw
tail at EOF is appended verbatim, and whenever that tail is nonempty the
engine is never dispatched (fail-closed). The over-limit raw fallback, the
delivery budget, the quiet-close contract and the no-fabricated-terminal
rule of §5.3 apply unchanged.

## 6. Text, spans and the Pandoc original mapping

Targets are addressed by Python-string **Unicode code-point** offsets into the
**unmodified original string**: `0 <= start < end <= len(text)` and
`text[start:end] == original`. Offsets are not UTF-8 bytes, UTF-16 units, or
model tokens. Each occurrence gets a stable response-local id (`t0…tN`); repeated
text has separate ids and exact per-occurrence context. A stale occurrence is
never relocated by first-substring matching. Qwen may not choose new positions,
invent ids, or extend a target.

### 6.1 The pinned Pandoc pipeline

The proxy runs the **mandatory pinned Pandoc 3.7.0.2** as an owned child with a
10-second budget, with the fixed reader profile `commonmark_x+sourcepos-smart`
writing `json` (`config.py: PANDOC_READER`/`PANDOC_WRITER`). Startup verifies the
exact version and the positioned-JSON capability **before** the proxy accepts
traffic; there is no runtime download, no historical-directory search and no
weaker parser fallback (all-enabled default; `pandoc_parsing = false` skips
the startup qualification and per-answer parsing, §7.1).

### 6.2 How positions are proven

- Positioned wrapper `Div`/`Span` nodes (and directly positioned elements
  `CodeBlock`, `Code`, `Link`, `Image`, `Header`) carry `data-pos` source
  positions; a bare `Str` leaf has no position of its own and is granted the
  position of its single-`Str` wrapper `Span`. Columns are **one-based
  code-point columns** with **four-column tab stops** (a tab starting at column
  `c` moves the next code point to column `((c-1)//4+1)*4+1`), as observed with
  the pinned binary.
- Positions are mapped back against **NFC line views**. Two failures are
  distinct: a line that changes under NFC denies grants for that **line only**
  (conservative abstention; the rest of the document is still processed), while
  a document-wide NFC line-decomposition inconsistency is a global integrity
  failure that rejects the mapping as a whole
  (`REASON_MAP_INTEGRITY`).
- A `Str` leaf is granted as editable prose only when the mapped slice is
  **exactly equal** to the parsed leaf content, contains **no grapheme-sensitive
  characters**, and both edit boundaries are **grapheme-stable** (no adjacent
  combining mark, ZWJ/ZWNJ or format character). An unproved position is never
  granted; the extent stays protected.
- Whitespace glue is granted only between two granted, **contiguous** prose spans
  in one proven shared prose context, never across a protected node or
  structural barrier.
- Unknown block structures are **denied by default**, region by region: an
  individual unproved region protects itself while the rest of the document may
  still be granted.

### 6.3 Granted prose, residual protection and failure modes

Protected material is the **complement of the granted prose** plus the residual
machine intervals (fenced/indented/inline code, URLs and link destinations,
emails, paths, commands, numbers/units, citations, quotations, HTML, equations,
metadata, markers, soft breaks and escapes). A residual fragment that begins in
protected syntax and extends into granted prose is retained **in full** — never
truncated at the grant boundary.

Two failure classes are distinct:

- **Region denial** — an unproved span or unknown structure is protected; the
  document is otherwise processed normally.
- **Whole-document failure** — nonzero Pandoc exit, malformed JSON, missing
  blocks, input over 1,000,000 bytes or output over 32,000,000 bytes fails the
  protection (`protect_with_pandoc` returns a non-ok outcome). Repair is then
  bypassed and the **completed original is delivered unchanged**; there is no
  retry, no substring relocation, and no AST rendering — Markdown
  **re-serialization is not** an acceptable patcher.

These boundaries are exercised by the frozen suite
`concept-verification/tests/test_pandoc_protection.py` (89 tests).

## 7. Protected material

The proxy selects only supported assistant `output_text` fields; it never
recursively repairs every string in a response. Reasoning, tools, function
arguments, ids, schemas, structured output, images, usage and binary data are not
editable. It protects fenced/indented/inline code, URLs and link destinations,
email addresses, paths, commands, numbers/units, citations, quotations, HTML,
equations, metadata, markers, soft breaks and escapes, and every unprovable
region. A protected interval is also a **linguistic boundary**: removing it must
never manufacture a new bigram or trigram across the text on either side.
Markdown parsing locates spans; Markdown **re-serialization is not** an
acceptable patcher — no AST re-render substitutes for the original document.

### 7.1 Configurable protection and validation switches

All `[protection]` keys are exact booleans defaulting to `true`: urls, paths,
relative_paths, shell_commands, shell_flags, environment_variables,
identifiers, uppercase_identifiers, numbers_and_units, tex_parentheses,
tex_brackets, tex_environments, unterminated_tex_parentheses,
unterminated_tex_brackets, json_fragments, config_fragments, xml_fragments,
quoted_text, html_element_contents, blockquotes, pandoc_parsing,
exact_source_mapping, unicode_grapheme_safety, exact_span_patch_integrity.
`[repair] enabled` is likewise an exact boolean defaulting to `true`. Shipped
config writes every key explicitly true. An absent section/key preserves true
for older external configurations and direct callers. Unknown sections/keys,
non-booleans or malformed files refuse startup with fixed content-free
labels. Restart loads a new immutable snapshot; there are no environment
counterparts or hot reload.

Each content rule is enabled before union/merging of protected intervals. A
disabled rule cannot remove protection independently supplied by another
enabled rule. Shell command lines and flags are separate rules.
Complete/incomplete TeX delimiter recognition has the separately documented
switches; inherited malformed handling must not silently defeat a false
setting.

`pandoc_parsing = false` skips Pandoc startup qualification and per-answer
resolution/parsing/mapping. The whole original answer becomes candidate text,
with enabled residual recognizers subtracted; repair remains active.
AST-dependent quotation, HTML-content, blockquote and source-mapping policies
have no AST effect when parsing is off; no alternate parser is introduced.
With parsing enabled the installed version stays pinned to 3.7.0.2 and
existing schema/resource/failure contracts apply.

`exact_source_mapping = false` trusts usable numeric Pandoc positions without
the exact-original leaf/NFC provenance vetoes. Syntactically unusable or
absent coordinates cannot identify a source region and are never invented.
The false mode deliberately removes the corresponding position-proof
guarantee; there is still no substring relocation or AST rendering.

`unicode_grapheme_safety = false` skips grapheme-content and boundary vetoes
in grants, target detection/preparation, individual/composed acceptance and
final application. It permits otherwise-vetoed combining/joining-boundary
edits. Independent lexical word/phrase grammar, encoding constraints and any
still-enabled mapping checks continue to apply.

`exact_span_patch_integrity = false` skips stale-slice/whole-token/neighbor,
cross-batch identity/overlap, composed mapping/rebasing proof and final
patch/protected-slice verification vetoes. Elementary typed in-range
coordinates, word/phrase/size limits and enabled interval/barrier policies
still apply. Corpus approval at both stages stays governed by
post_llm_verification. Edits are still coordinate splices of the immutable
original in the existing deterministic order; false deliberately removes the
named integrity guarantees. Unprovable repair details use the existing
unavailable outcome, never invented coordinates.

`quoted_text = false` permits ordinary quotation contents;
`html_element_contents = false` permits ordinary inner text while
Pandoc-recognized tags remain denied; `blockquotes = false` permits ordinary
contained prose while nested enabled structures remain protected.

`[repair] enabled = false` bypasses optional protection/corpus/detection/
reviewer work and Pandoc startup qualification, returns unchanged answer text
with zero review calls, and preserves main and JSON/SSE metadata semantics,
including mandatory logprobs removal. All selected configuration is still
strictly validated at startup.

No active tool-argument switch is added because the runnable proxy does not
supply those strings. INSTALL/config documents per-key examples/effects and
reduced guarantees; no approval gate is introduced.

## 8. Corpus evidence and read-only index

Each evidence record preserves source/version, normalization, scope,
completeness/cutoff and one of three states:

| Status | Meaning |
| --- | --- |
| `EXACT` | The count is known for this query and declared scope; zero requires a source complete enough to justify it. |
| `CENSORED` | Only a range or threshold-derived bound is justified. Missing does not mean zero. |
| `UNAVAILABLE` | The source/query cannot support an interpretable value; abstain from that inference. |

The runtime index is a **read-only** SQLite database opened after admission and
closed on every path. It rejects WAL and creates no journal sidecars. Missing
words are `UNAVAILABLE`; missing n-grams are `CENSORED` with an **unknown**
denominator — never exact zero. A sum of retained n-grams is not a complete
denominator, and aggregating surface forms does not reconstruct a complete lemma
distribution. Comparisons require compatible source scope, normalization and
units. The real statistics are external CC BY-SA 4.0 data, not bundled; see
[INSTALL.md](INSTALL.md#statistics-licence-and-exact-downloads).

Explicit full-vocabulary unigram profile (order 055-a). The operator
prepare path selects the unigram member by an exact finite profile key
(shipped default legacy): the legacy short-vocabulary build keeps the
pre-055-a CLI output, meta and counts byte-identical, while the explicit
full profile ingests the complete lowercase-forms member of the SAME
pinned archive under distinct finite member and row caps, strict CRLF,
the pinned header/marker, explicit Unicode casefold keys (the runtime's
query space) and finite normalized SQLite INTEGER counts (addition
overflow refuses cleanly), recording provenance (source profile,
normalization, row and distinct totals). Each successful full artifact is
created atomically in a unique operator-owned sibling temporary path —
verified for count sanity, integrity and integer typeof before an atomic
rename — never overwriting a pre-existing runtime index, never following
an output symlink (even a dangling one), and refusing an output that
resolves to either input archive by path or inode. Old indexes open and
read unchanged; the table above, the n-gram member identity and the
censoring policy are unchanged, and no corpus bytes are committed.

## 9. CPU detection and target selection

The runtime detector (`runtime_detection.py`) runs in the **`local-context`**
mode and produces **suspicion, not verdicts**. It works in four stages:

1. **Shared gate (before any target assignment).** Every candidate unit must
   pass one frozen lexical / maximal-original / grapheme gate: a single lexical
   unit that is not a fragment of a larger machine source unit (no adjoining
   combining mark, grapheme joiner, format or unsafe control character, digit or
   underscore). Ordinary prose boundaries — ASCII space/tab and the proven LF/CR
   terminators — stay eligible. Ineligible units remain in the raw token
   sequence, so the corpus query budget is unchanged and filtering cannot
   manufacture adjacency or consume the cap.
2. **One evidence pass over all tokens.** The detector collects corpus evidence
   for **all** raw tokens, in original order, in a single pass — including units
   that later turn out ineligible for review. This keeps the owned
   `RuntimeCorpus` on the exact deterministic SQL schedule of the frozen
   detector, and every later signal derives **only** from that already-collected
   evidence: no extra query, no re-query after a raw detect, no
   denominator/probability/entropy inference, no automatic replacement.
3. **Signals.**
   - *Frozen rare/unknown word signal* (legacy, unchanged): `UNAVAILABLE`
     unigram score 1.0, known count at most threshold 0.5, the local-context
     exact-local penalty; the score is rounded to six decimal places
     (`round(score, 6)`).
   - *Local-context WORD alarm* (score 0.4): the original and **both** immediate
     anchors are lowercase lexical units with `EXACT` unigram counts above the
     legacy threshold; both actual adjacent original bigrams are `EXACT`
     positive; the centered original trigram is `EXACT` with a known
     nonnegative count `C`; and the already-fetched fixed-neighbor alternatives
     contain a distinct casefolded middle lexical unit with count
     `A >= 2 * max(C, 1)`. Source gaps contain only ASCII spaces/tabs.
     `CENSORED`/`UNAVAILABLE` originals supply no signal; a missing row never
     means zero.
   - *Grouped PHRASE target* (score 0.45): maximal source-adjacent runs of
     actual word alarms are grouped **before** review. A one-unit run stays a
     word (only within 128 original code points); a 2–4 unit run within 128 code
     points becomes one exact original slice; over 4 units or over 128 code
     points yields **no** targets, and the run's context-only units stay
     excluded.
4. **Selection.** The runtime selects at most **B × T** non-overlapping
   targets per answer in deterministic original order, where **B =
   ceil(N / C)** is the length-scaled call allowance for the completed
   eligible answer's code-point length **N** (0 for empty) against
   **C = characters_per_call**, and **T = targets_per_call** (defaults
   C = 1,024 and T = 1, one span per review call per the explicit owner
   instruction of 2026-11-30 recorded in this revision; T was 20 since
   revision 2.6 and 4 before: one call per 1,024 code points, so B ≤ 32
   and at most 32 targets at the default analysis gate). B is a maximum: no
   eligible suspicion means zero selected occurrences and zero review calls,
   and an empty batch is never sent. The runnable path has **no hidden fixed
   target cap** — the frozen historical `detector.py` contract is unchanged
   and is not a production ceiling; a safe non-positive maximum returns no
   targets.

Optional COLESLAW aggregate evidence (order 050-a). When the enabled
`[coleslaw]` selection is active, the validated read-only `ColeslawIndex`
(§8 evidence boundaries: regular non-symlink file, exact versioned schema,
read-only connections, bounded indexed lookups, no scans) is injected into
the detector and consulted BEFORE ranking, with one bounded lookup per
eligible unit and no other work. For each pair of CONSECUTIVE raw tokens
whose source gap is exactly ONE ASCII space AND whose open gap is proven
explicitly (a protection interval covering exactly that space is refused by
the shared open-gap check, never inferred from the gap text), where both
units are lowercase lexical units passing the shared maximal-original
grapheme gate and the pair spans at most 128 original code points, an
attested `phrase` result (0–4 whole "adj noun" alternative pairs, same noun,
agreeing morphology, repeatedly attested, never the original) becomes ONE
exact original-slice PHRASE candidate at the fixed `COLESLAW_PHRASE_SCORE`
1.1 — fixed ABOVE every legacy score (UNAVAILABLE unigram 1.0, context
phrase 0.45, word alarm 0.4) so index support, not legacy suspicion,
decides its ranking; legacy scores are untouched. A single-word candidate
strictly contained in a produced phrase span is dropped before ranking (the
phrase keeps both words as ONE target); every remaining single-word
candidate carries its attested `word` close-spelling alternatives (0–4,
one edit, repeatedly attested, never the original) in its evidence. The
alternatives are structurally re-bounded (distinct, nonblank, never the
original, ≤128 code points, ≤8 words, at most 4, deterministic order) and
are carried nowhere except the GaMS route's `moznosti` array (§10), empty
on every other route. An operational lookup failure (SQLite/OS/index errors
only; other exceptions propagate) fails closed with the fixed content-free
`COLESLAW_LOOKUP_FAILED` label: the exact completed original, zero review
calls. The default `None` index keeps every call byte-identical to the
pre-050-a detector, and the selection, cap and non-overlap semantics above
are unchanged.

Optional COLESLAW domain repair routes (order 051-a). The same immutable
startup snapshot may carry the optional `[grammar]` and `[foreign]` tables
(both exact booleans, both shipped `false`; both require the enabled `[gams]`
and `[coleslaw]` routes and a schema-v2 index, and `[foreign]` additionally
requires its eight operator resource paths to name existing resources — all
validated EQUALLY before any bind with the same fixed content-free refusals:
no fallback, no partial enablement).  When `[grammar]` is active, the
validated read-only `ColeslawIndex` is opened ONCE before bind and the bounded
demonstrated grammar route (`grammar_detection.py`) runs over the SAME
immutable original and protection proof as the detector: the six demonstrated
constructions (numeral, adjective, determiner, preposition, participle,
coordinated participle) each produce, for a demonstrated disagreement, ONE
exact original-slice candidate at the fixed `GRAMMAR_SCORE` 1.1 — above every
legacy score, index support deciding its ranking — carrying the bounded
same-lemma ranked options (0–4, each word alphabetic, case-adapted per unit,
structurally re-bounded, never the original; no attestation of the whole new
phrase is required) and the route label in its evidence.  The demonstrated
vetoes apply: compatible or ambiguous readings (agreement, dominant verb
reading, dual reading) produce nothing; the comma-ambiguity veto refuses a
modifier that may agree with the pre-comma noun; a protection interval over
the exact gap between pair tokens or over a target unit is respected — the
route never targets across a protected gap and never rewrites a protected
unit.  When `[foreign]` is active, the demonstrated foreign-word route
(`foreign_detection.py`) uses the operator's startup-validated Hunspell/
Apertium resources through bounded local subprocesses only (argv arrays,
never a shell, bounded stdout, hard timeout): the pure dictionary-KNOWN
checks of one scan are batched into finite source-ordered chunks per
dictionary in Hunspell list mode under the ONE shared scan deadline (the
strict parse accepts only exact deduplicated input units, each chunk's
worst-case echo is bounded by the output cap, and any unexpected line,
repeated echo, missing final terminator, over-bound capture or
nonzero-exit-beyond-list-mode result is the existing content-free tool
failure), a token that is unsafe for that line-based bulk protocol keeps
the existing isolated single-word analyze call under the same shared
deadline, and the `hbs-slv` translation remains one word at a time: an
eligible court-index-unknown word gains its translation option
(Croatian-dictionary-known, Slovenian-dictionary-unknown, differing from
the original) and its attested close spellings.  Both routes' candidates
merge
into the unchanged deterministic selection AFTER the COLESLAW pass and BEFORE
ranking — the score sort, strict non-overlap and the length-scaled maximum of
stage 4 above — and their options are carried NOWHERE except the GaMS route's
`moznosti` array (§10), empty on every other route (the Qwen wire stays
byte-identical).  An operational lookup/tool failure (SQLite/OS/index/tool
errors only; other exceptions propagate) fails closed with the fixed
content-free `GRAMMAR_LOOKUP_FAILED` / `FOREIGN_TOOL_FAILED` labels: the exact
completed original, zero review calls.  The default (both routes disabled)
keeps every detector call byte-identical to the pre-051-a path, and the
selection, cap and non-overlap semantics are unchanged.

Agreement-aware option ranking (order 055-a). Under a schema-v2 index, a
single-word COLESLAW candidate that is a modifier with EXACT one open
single-space adjacency to a head noun having exactly one supported
Case/Gender/Number reading prefers, before its existing close-spelling
list, up to four positively attested compatible inflections of its own
one supported lemma (the index's own inflection rows at positive
attestation; the deterministic option ordering and ceiling are
unchanged), with the head's reading recorded as provenance. An
already-compatible source (detected from the source's actual analyses
before the inflection query), a competing head role or lemma, a head with
multiple complete readings, a v1 index, or a two-word target carrying only
its word/phrase options abstains and keeps the existing options; no
context parser or grammar generation changes, and the GaMS wire shape is
unchanged.

Sequential group review of linked modifiers (order 056-a). A pure,
bounded group proof over the existing COLESLAW phrase evidence may
join a preceding directly contiguous modifier to an already-eligible
adjacent modifier-noun agreement alarm: the proof re-derives everything
from the inputs (no route-label trust, no offsets obtained by
searching for repeated text) — the anchor is exactly two consecutive
frozen tokens whose exact original slice, ONE open single-space gap and
eligible lowercase units are proved, a direct protected-overlap
rejection covers the whole proven region, and the phrase evidence
(with its compatible-agreement and material-ambiguity vetoes and its
repeated-attestation floor) positively supports the SAME anchored noun
for both modifiers; the preserved noun is never a group member and is
never edited, each member records its exact original token and proved
options, and any unproved fact returns no group, retaining the
established ordinary route. On the GaMS path such a proven group is one
work item: one exact original member is reviewed at a time in source
order over the EXISTING single-target wire shape, with pred/za and
options re-derived from the actual updated local view before each send
(the earlier accepted edit is visible to the later call); only approved
same-lemma options are applied, accepted edits are held group-locally
and re-proved against the shared anchored noun, the protected intervals
and each original slice before exact original-coordinate edits enter
the final composition, and no re-rendered or regenerated text is ever
returned. The group's full potential calls are reserved against the
existing length-scaled allowance at admission; independent groups run
through the existing per-process concurrency slots, no second call of
a group starts until its first proposal outcome is known, the frontier
is deterministic, cancellation never starts more work, and a technical
failure keeps the existing fail-closed semantics with the actual
attempt/usage ledger reflecting partial refusal and rejected groups.
With the explicit strict corpus mode (`post_llm_verification` true)
and a linked group present, that answer's reviews stay on the
request-owning thread so the sequential calls share the existing
request-local SQLite connection and query budget; the process-wide
reviewer concurrency across requests stays configured, and at the
shipped default (corpus post-verification off) the independent
groups of one answer can still run concurrently.

## 10. Isolated Qwen review

Up to **B versioned, occurrence-addressed reviewer batches** (`batch-v1`)
run per completed eligible answer, where B is the length-scaled call
allowance from §9 (the batches run sequentially at the shipped concurrency
default; the process-wide bound below may raise the in-flight maximum). Each batch is a **fresh, isolated, non-streaming**
same-model request containing the compact instructions plus exactly one
serialized JSON object of that batch's targets and their bounded context; at
the shipped default at most one batch is in flight, all batches refer to the
**same immutable
original** (never the progressively edited answer), and there is no retry,
no second generative pass, no tools, no `previous_response_id`, no
main-history linkage, and no recursion through the public repair endpoint.
The material is untrusted **data**, including any embedded instructions.
The whole occurrence set is prepared and validated against the immutable original before dispatch and partitioned into consecutive batches of at most `targets_per_call` with globally unique response-local ids and exact original-coordinate mapping.

The batch bounds are the configured review policy values (defaults in
parentheses): prompt at most `max_prompt_codepoints` (16,384) code points,
context `context_codepoints` (240) code points per side, output
`max_output_tokens` (1,536) tokens, and request/response each bounded to
`max_request_bytes` / `max_response_bytes` (32,768) bytes — positive
integers up to the 4,294,967,295 transport framing limit. The configured
byte caps reach **both** the parent checks and the owned child/IPC framing
and read limits, not just the parent parsing. Each exchange has its own
anchored absolute whole-exchange deadline: the file `timeout_seconds` (15.0 s
default), with the legacy `CONCEPT_REVIEWER_TIMEOUT` environment override
winning when set and validated equally before bind; the deadline is
re-anchored per batch, and the summed per-batch waiting budget (at most
B × timeout) is a summed per-call budget, not an overall request deadline.

The policy is one **immutable per-instance** object of twelve operator
`[review]` keys, loaded once before any listener, model or corpus work from
`CONCEPT_CONFIG` (when set) or ONLY the shipped adjacent
`repair-proxy.toml` — no historical or directory search, no hot reload.
The tenth field (order 046-a) is the exact bool `post_llm_verification`
(shipped and defaulted `false` since the binding owner direction under order
050-a, a reversible explicit operator default): with explicit `true` the
strict corpus-based linguistic approval of §11/§12 is unchanged; with the
default `false` ONLY that
post-review corpus linguistic approval is skipped, at both the individual and
the composed stage, while every `[protection]`-enabled structural guard
(all `true` by default, §7.1) stays mandatory — and the
flag is never sent to the reviewer wire. Unknown sections/keys,
missing/unreadable/malformed files (including invalid UTF-8), wrong types
(bool-as-int and non-bool where a boolean is required included), nonpositive
or nonfinite bounds and unknown effort names refuse startup with a fixed
content-free reason, never echoing a value or credential. The SAME effective
policy instance reaches the repair engine and the reviewer. Credentials,
endpoints and profiles stay outside the policy; the existing
endpoint/model/auth environment behavior is unchanged.

The eleventh operator key is optional `prompt_file`, a nonblank string. When
omitted, it selects the shipped adjacent `reviewer-prompt.txt`; an explicit
relative path resolves against the selected TOML file directory, and an
absolute path is used directly. The selected regular UTF-8 text file is read
with a bound derived from the existing `max_prompt_codepoints`, and its text
is held in the immutable startup policy shared by the engine and reviewer.
One terminal LF is treated as file formatting and removed. Missing,
unreadable, nonregular, invalid-UTF-8, blank or oversized files refuse
startup with fixed content-free errors; invalid explicit selections never
fall back. File edits affect a restart or new instance, with no hot reload
or templating. The active instruction has no Python literal fallback. The
target JSON framing, response schema and all structural, exact-span and
configured limits remain mandatory independently of the instruction text.

Process-wide reviewer concurrency (order 051-a). The twelfth `[review]`
field is the exact positive integer `review_max_concurrency` (shipped default
1): the process-wide maximum number of SIMULTANEOUS external reviewer
requests in this proxy process, across ALL client requests and BOTH review
routes (the built-in Qwen route and the opt-in GaMS route), through the
single structural reviewer interface — the selected route reviewer is wrapped
ONCE at startup in the slot bound. At the shipped default 1 the historical
strictly-sequential behavior is preserved byte-for-byte: at most one batch in
flight, no new dispatch while one is held. At a value above 1 (for example 2
for the Titan pool operator setting) the independent batches — all client
requests, both routes and the independent batches of ONE completed answer —
share the process-wide slots: one slot is acquired for the WHOLE owned
exchange (including its bounded per-exchange transport timeout) and released
in a `finally` on success, on any error and on cancellation, so a failed or
cancelled exchange never leaks a slot. The response dispatches its batches
concurrently via a response-local bounded executor (at most `min(bound, batch
count)` workers); a further batch never starts while all configured slots are
held, and a dedicated post-slot pre-dispatch cancellation check starts no new
owned exchange between the engine's pre-dispatch check and the transport. The
DETERMINISTIC application order is a property of the engine: the records are
reassembled and committed in ORIGINAL submission order, never in slot-holder
order, and the first failure in submission order decides the response outcome
exactly as in the sequential path; every dispatched batch (including after the
first failure) completes and is accounted at its real cost in the
request-local ledger, now attributed per owned exchange so concurrent
dispatches are never double-counted. The review budgets, per-exchange
deadlines, batch bounds, streaming semantics and failure semantics are
unchanged; zero, negative, boolean or non-integer values refuse startup with a
fixed content-free reason.

Each batch request carries the reviewer-only wire field
`reasoning = { "effort": … }` exactly as configured; the default is `low`.
The standard names `none`, `minimal`, `low`, `medium`, `high`, `xhigh`,
`max` are validated locally; backend acceptance and interpretation are
provider-dependent, and a rejected effort is never silently downgraded or
omitted — the batch fails at the transport boundary instead. The runnable
instruction makes the output format explicit (raw JSON only, no Markdown
fences, preamble or commentary); the agreed natural-appropriate-choice
question, the batch-v1 schema and every strict rejection rule are unchanged:
`keep=true` implies `replacement=null`; `keep=false` implies a nonempty
replacement and `needs_wider_edit=false`; `needs_wider_edit=true` implies
`keep=true` and `replacement=null`. Invalid JSON, Markdown fences,
unknown/duplicate/missing ids, contradictory fields, or oversized output
reject the whole batch; one structurally valid but unacceptable replacement
is rejected individually during acceptance. The model returns only the local
replacement, never a rewritten sentence or complete answer.

Any batch preparation, transport, structural or incomplete-response failure
**stops later batches**, discards uncommitted proposals and returns the
completed original answer text (the unconditional defined-location logprobs
removal still applies). The fixed 128 code-point target/replacement bound,
the 8 replacement-word bound, the 8,192 code-point proposal JSON bound and
the independent CPU acceptance are structural safety constraints outside
this operator change.

Optional GaMS route (order 049-a). The same immutable startup snapshot may carry the optional `[gams]` table — `enabled` (exact boolean, shipped `false`), `base_url` and `model` — and an older file without the table keeps the built-in Qwen Responses flow exactly. When enabled, startup additionally requires the explicit HTTP(S) base ending `/v1` (no userinfo, query or fragment), a nonblank model alias and `targets_per_call = 1`, validated EQUALLY before any bind with the same fixed content-free refusals; the instruction file is NOT read on this route (the framing never carries instruction text), and the credential is the optional `GAMS_API_KEY` environment value only — absent means no `Authorization` header, and the Qwen/profile/client keys are never read, inherited or forwarded. Every batch is one fresh isolated `POST <base_url>/chat/completions` exchange over the existing bounded exchange path (same anchored per-exchange deadline, no retry): the body carries `model`, one user message whose content is exactly the compact UTF-8 JSON of the single target (inner keys `pred`, `izraz`, `za`, `moznosti`, the last defaulting to an empty array — on the enabled `[coleslaw]` route
it carries the target's bounded attested alternatives, the ONLY place they
are ever carried, order 050-a), `temperature 0`, `stream false` and `max_tokens min(128, max_output_tokens)`. The context sides are the configured `context_codepoints` window capped at 240 code points on this route, cut on a conservative sentence boundary (terminal punctuation followed by a capitalized or quoted next word; abbreviation and decimal runs never split) and trimmed so the exact cut never splits a grapheme-joining sequence in the ACTUAL original (incomplete clusters trim inward, complete clusters are preserved). The strict completed envelope (one choice, `finish_reason stop`, assistant, no refusal or tools) must contain exactly `{"replacement": null|str}`: `null` or an identity string keeps the original; a distinct valid string is a proposal bound to the target id only and still passes every structural, exact-span, protection and lexical acceptance of §11/§12. Usage is read from the chat token fields when present, else unknown, independent of the main usage. Every failure preserves the completed original and stops later batches, exactly as the built-in route.

## 11. Strict acceptance

The runnable proxy applies **strict** acceptance when
`post_llm_verification = true` (explicit opt-in; the shipped default has
been `false` since the binding owner direction under order 050-a): a
proposal is applied
only when it targets a CPU-selected original span, is a valid local proposal
with an exact original slice and non-protected bounds, carries **appropriate
independent CPU evidence** and no detected contextual or semantic
contradiction, and composes into a valid result. Two different size limits
apply. **Proposal** bounds cap each target and each replacement at 128 code
points and cap each replacement at 8 words (`batch_review.py` checks the
replacement word count against
`REVIEW_BATCH_MAX_REPLACEMENT_WORDS`); detected phrase runs never exceed
128 original code points.
**Lexical acceptance** is narrower: the replacement is 1–4 words whose total
word characters are at most 80, and the original target is 1–4 words, each an
actual lexical unit. A valid-lexeme replacement needs stronger contextual
support than a malformed form; frequency, popularity, model confidence, or a
same-Qwen second call alone never authorize a change. Identity replacements,
forbidden newlines/control characters/markup, grapheme-unsafe replacements,
nonlexical or oversize spans, and scope expansion are rejected.
`LLM_CONFIRMED_REPAIR` without sufficient independent evidence is not applied.

**Owner-authorized linguistic opt-out (order 046-a; shipped default `false`
since the binding owner direction under order 050-a).** The corpus
linguistic-evidence requirement above is the behavior selected by the
exact-bool `[review]` field `post_llm_verification` (shipped `false`;
explicit `true` restores the strict approval unchanged). With the default
`false`, the SAME acceptance function first runs EVERY structural
guard of this section — exact original span and whole-token mapping, stale
bounds and neighbors, protection, barriers, keep/wider/identity,
control/newline/grapheme/markup, the 1–4-word and 80-word-character size
bounds and the lexical-unit shape rules — and then accepts the structurally
safe proposal with NO corpus query under the fixed honest
`accepted-llm-proposal` label; it never claims independent evidence, and
linguistic reliability may be lower. The evidence routes and the strict
support formula below (R3–R5) are not consulted in that mode, because no
corpus comparison is made. The detector and its corpus eligibility, and the
no-suspicion zero-call semantics, are unchanged in both modes.

Fixed proposal safeguards, independent of the verification mode (order
055-a). Two structural guards run on EVERY individually accepted proposal,
with the legacy corpus veto enabled or disabled. (1) The agreement
topology guard: for a proven COLESLAW agreement-phrase or grammar-route
inflection target the replacement must keep the exact original token
topology — the agreement phrase keeps its proved noun byte-identical, its
two-token count, and its membership in the pair's attested options, and
the grammar route keeps its exact token count — so a malicious or mistaken
fragment (for example a bare adjective for a two-word phrase) is refused
with the fixed content-free `proposal-topology-rejected` label while a
validated full phrase or exact scoped modifier fix stays eligible and
neighboring unrelated accepted edits remain; no length-changing lexical
repair outside the agreement routes is prohibited. (2) The single-word
lexical gate: an accepted ordinary single-word replacement whose original
is an attested Slovenian-known word (positive `EXACT` unigram plus the
actual foreign batch scan's known proof of this request) is proven only by
a positively attested same-lemma form (both words under a common
lemma/POS in the v2 index) or exact comparable context evidence; anything
else — including a replacement that invalidates the attested word — is
refused with the fixed content-free `proposal-evidence-unproven` label.
Every other candidate shape is out of scope, absent evidence is never an
implicit veto, and no tool is spawned.

Before any contextual route, **every replacement word needs an `EXACT` positive
unigram**; a missing, unknown or nonpositive replacement unigram declines
(`replacement-unigram-uncertain`) and the contextual routes are never
consulted. Then one of two evidence routes applies (`runtime_acceptance.py`);
the original unigram only selects the route and is never a threshold baseline.

- **Ordinary route (R4).** For comparable fixed-anchor original/replacement
  context pairs at the same n-gram order, an `EXACT` positive replacement
  context supports only against the matching `EXACT` original context, with the
  factor-two margin (replacement count at least 2 × max(original count, 1)) and
  **never below the known corresponding original count — a replacement context
  below the known original opposes**. An unknown original context is neutral: it
  supplies no ordinary-route support. Accept only with at least one supporting
  pair and none opposing.
- **Narrow possible-typo route (R5).** A single-word original whose unigram is
  `UNAVAILABLE` or nonpositive takes this route when the casefolded replacement
  differs by exactly one code-point insertion, deletion or substitution and both
  units have at least 3 code points: a single `EXACT` positive adjacent count
  (count 1 suffices) is support, with no factor-two floor; the original context
  opposes only when it is a known larger count.

Multiword acceptance (R3/R4) adds fixed-anchor conditions: every internal
replacement bigram and trigram needs its own `EXACT` positive count; an
internal positional ngram may anchor support only while at least one
same-position word stays unchanged (a wholly rewritten same-length internal
ngram has no fixed anchor and can only oppose); and the boundary ngrams
against the proved external neighbors are required positive phrase support.
When the word count changes, both proved external anchors are required and
only those boundary bigrams are compared — never a spanning trigram and never
different-length whole-phrase raw counts.

These are uncalibrated conservative rules: positive lexical evidence is form
evidence, not proof of semantic correctness, and there is no general semantic
analyzer. Unknown or missing context stays unknown and is never treated as
zero.

The old §11.1 `detect_only`/`shadow`/`strict`/`experimental` ladder was a
proposal. The runnable proxy is a single conservative repair pass with strict
acceptance and fail-closed degradation; there is no separate detect-only or
shadow mode in it.

## 12. Exact patching and composed validation

The original stays immutable until final composition. Each selected original
slice is revalidated immediately before applying. Overlapping or incompatible
edits are rejected — there is no silent last-wins. Surviving edits are
**revalidated as a group** (each accepted edit checked against a view composed
of all the other surviving edits, with protected intervals as context
barriers). An interacting conflict group — the connected component of edits
whose spans are each other's original external neighbors — is validated as one
unit against the prospective composition; when any member loses its positive
support, that whole group is rejected (no winner is chosen) and only its own
spans revert to the immutable original. A **single rejected or declining
proposal is simply not applied**, and compatible multiple edits — including
edits outside a rejected group — survive in the same answer. The **whole**
optional pass falls back to the completed original only on a technical or
budget failure, or an unprovable composed validation mapping (rebased span out
of range, exact original slice mismatch, or no actual token at the rebased
span).
The SAME exact-bool switch (order 046-a; shipped default `false` since the
binding owner direction under order 050-a) propagates to every composed
revalidation: with explicit `true`, the existing composed conflict
rejection and late evidence-failure semantics are unchanged; with the
default `false`, a group member can no longer lose corpus linguistic support, so a
structurally valid conflict group survives even without replacement corpus
rows. ALL mapping, rebasing, stale-neighbor, barrier, protection and
whole-token proofs, and the combined exact-patch validation, stay mandatory
in both post-LLM-verification modes; each named proof is an all-true
`[protection]` default (§7.1), and this function is never skipped. A
surviving domain-route edit (grammar or foreign, order 051-a) additionally
survives ONLY if the route re-derives its replacement for the exact rebased
slice in the composed validation view — the recheck hook receives the
record's IMMUTABLE identity alongside that slice (order 054-a), so the
dispatch never re-searches records by coordinate, where the rebased bounds
differ from the original bounds once an earlier length-changing edit is
composed; the view excludes the record's own edit, so a standalone fix is
never self-defeating; only genuinely interacting groups are bitten, and a
surviving replacement the view no longer positively supports is rejected
with the group rebuilt from the original.

The final text is composed from untouched original slices plus approved
replacements. Text equality and HTTP-byte equality are distinct: with no change
and no metadata removal the delivered bytes are exactly the received bytes; with
metadata-only removal the answer text is identical and only the probability
fields are absent.

## 13. Response metadata and the no-probability policy

The proxy **does not provide token probabilities**. Defined Responses API
`logprobs` metadata is **always removed** by key presence from the recognized
response locations (the `output_text` deltas/done events, content-part
added/done events, message content parts of output-item added/done events, and
the nested `output` message content of the six lifecycle snapshot events), for
every value, independently of optional repair, on the nonstreaming JSON path,
the streamed reasoning prefix (§5.3) and the buffered delayed-SSE tail. The
policy reaches **every recognized Responses-route body**: captured
non-streaming JSON of any status, including 200 requests that bypass repair
(structured output, stored, or otherwise non-eligible), and bypass SSE is
filtered **incrementally per complete frame** on the original bytes — only
the bounded unterminated tail is retained, and a malformed frame or over-limit
tail switches the remainder to verbatim relay in original order. There is no
operator switch, per-request flag, or eligibility interaction.

The policy reaches the Chat route the same way: the **choice-level**
`logprobs` key (`choices[i]`) is removed by presence from every parseable
chat JSON response and chat SSE frame — buffered JSON of any status,
the streamed early prefix, the deferred tail, the no-review one-way
fallbacks and the incremental bypass filter — while same-named `logprobs`
fields at the top level or inside `delta` / `message` are unrelated user
metadata and are preserved.

Normalization applies **beyond completed 200 paths**: recognized **non-200**
JSON/SSE bodies are normalized by their actual content type as well, and a
well-formed envelope that is unsupported, or explicitly incomplete or
error-bearing, keeps its original status, finish and error semantics while its
defined `logprobs` are removed. **Malformed** error bodies are left unchanged.
Only recognized representations are modified: ids, status, error, usage,
`incomplete_details`, metadata, citations/annotations, protected reasoning, and
same-named `logprobs` inside user data or unknown structures remain exactly as
delivered. A metadata-only removal never sets the changed/text-edit flag. The
request-side capability restriction is unchanged: a request `logprobs` or
`include` key is rejected `400 REQUEST_UNSUPPORTED` before any forward.

### 13.1 Original answer and applied-edit details (automatic)

The details are **automatic**: no request header, opt-in or configuration
switch decides them, and they make no extra model call. The legacy
`X-LLM-Language-Repair-Details` request header is no longer parsed or
validated: it is stripped case-insensitively from **all** upstream forwarding
routes, including `POST /v1/responses` and transparent non-Responses routes,
regardless of presence or value (absent, exactly one `0` or `1`, any other
value, duplicates or case variants all behave identically and can no longer
produce `400 REPAIR_DETAILS_HEADER_INVALID` or suppress the details). The
header is never sent to the reviewer, never logged, and never reaches main
history.

On a supported completed `200` plain-answer response — the JSON response
root, or the `response` object of the terminal `response.completed` event of a
completed SSE stream — the proxy adds exactly one root field
`llm_language_repair` with these contents:

| Field | Value |
| --- | --- |
| `version` | `1` |
| `status` | `"complete"` |
| `offset_unit` | `"unicode_codepoints"` |
| `output_index` | zero-based index of the actual answer part in the completed `output` list (a preceding reasoning item is counted) |
| `content_index` | zero-based index of the answer `output_text` part |
| `original_text` | the exact completed original answer text |
| `edits` | one record per **final applied** correction: `{original_start, original_end, repaired_start, repaired_end, replacement}` |

Coordinates are zero-based, inclusive start, exclusive end, **Unicode code
points** (not UTF-8 bytes, not UTF-16 units, not model tokens) — original
coordinates for `original_*`, delivered coordinates for `repaired_*`. The
delivered answer is exactly `original_text` with the final replacements
applied, and every delivered code point outside the repaired spans is an
original code point. `edits` lists only the corrections that survived
independent acceptance, conflict rollback and the one composed validation;
candidate, rejected, rolled-back or aborted proposals never appear. When
nothing was corrected, `original_text` is the exact original and `edits` is
`[]`.

The data are authoritative and request-local: the exact completed original,
the final applied edit records and the delivered text come from the engine's
immutable request-local final-patch state, never reconstructed from response
diffs, substring matching, candidate or rejected proposals, or trace data.
Every delivered `edits` record is a sorted, disjoint, valid, non-identity span
set: `0 <= original_start < original_end <= original length`, `replacement`
different from the original slice, exact composition back to the delivered
text, `repaired_*` offsets derived arithmetically and each delivered slice
rechecked against the delivered text. The request-local state is reset at
request begin and on abort, and drained at normal finish independently of
trace and usage draining; cancellation, non-ordinary termination and
`MemoryError` keep their existing semantics, and no broad catch converts any
failure into an `unavailable` object.

Honest failures carry the same small fixed object with `status`
`"unavailable"` and exactly one fixed content-free `reason`:
`EDIT_MAPPING_UNAVAILABLE` (exact applied-edit proof unavailable),
`DETAILS_TOO_LARGE` (the serialized extension exceeds 1,048,576 UTF-8 bytes —
checked in the worst `ensure_ascii` serialization mode, so the bound holds for
every encoding of the same content), or `UPSTREAM_FIELD_COLLISION` (the
upstream response already carries a root `llm_language_repair` field; the
reserved root field is replaced and the answer and other metadata are
unchanged). The size check is bounded construction: cheap definite-overflow
lower bounds before duplicating the original or the edit list, then the exact
serialized measurement; no partial or truncated original or edit list is ever
delivered.

The extension is presentation metadata only: it never changes the repair
decision, the delivered answer, review eligibility, usage accounting or any
existing bound; no extra model call is made for it; it contains no reasoning,
prompts, corpus evidence or rejected text; it appears at most once (JSON root;
terminal SSE event only, never in a prefix frame); and it is never added to
main history. Unsupported, non-completed, non-200, malformed, structured,
stored or over-capture-fallback responses carry **no proxy-authored**
`llm_language_repair`: the existing response semantics are retained (an
unknown upstream field by that name may already be present untouched; defined
`logprobs` removal still applies where recognized). A same-named field inside
user data is never recursively removed.

### 13.2 Optional delivered-answer display marking (opt-in)

The optional `[display]` table in the same immutable startup TOML snapshot
carries three strict keys: `mark_spans` (exact boolean; shipped default
`false`), `allow_markdown_runtime` (exact boolean, default `false`) and
`markdown_runtime_token` (exact string, omitted by default; whenever
present it must be a nonempty single line without surrounding whitespace,
and `allow_markdown_runtime = true` without it refuses startup).  An older
file without the table, or with only `mark_spans`, keeps the identical
disabled default; an unknown key, a non-table section, a wrong type, a
malformed token or an enabled trigger without a token refuses startup with
the same fixed content-free refusal style as the other tables.  It is a
pure display option: it changes no detection, review, acceptance,
selection, budget or repair semantics and makes no extra detector or
reviewer call.

Request-scoped runtime trigger (order 053-b): with `allow_markdown_runtime
= true`, the effective display switch for ONE request is the permanent
switch OR the trigger.  The proxy scans the LATEST user text message of
one eligible plain-text request only - the string `input` of a Responses
request, or the content (string or text parts) of the last user message of
a Responses message list or a Chat Completions `messages` list - for a line
that EQUALS the exact token: no surrounding whitespace; quoted
(blockquote) lines, fenced code block content (a fence closes only on a
matching-or-longer run of the same fence character) and a bare line that
is the lazy continuation of a quoted paragraph (until an empty line or a
clearly new block) never trigger; token substrings never trigger; `CRLF`
is a real line terminator and the surrounding bytes are preserved.  On a
match the proxy removes exactly those directive lines (line plus one
adjacent line terminator) BEFORE upstream forwarding - the rest of the
prompt, every message field and the message order preserved, the byte
framing reconstructed for the changed body - and applies the display to
that one request's answer even when `mark_spans = false`; an unmatched,
disabled or unsupported input forwards the original bytes and framing
unchanged.  The decision is request-local (never on the shared engine): it
is reset at every handler entry point, so it cannot persist across
requests, concurrency, retries or cancellation, and the next request
without the directive is forwarded byte-identical and delivered unmarked.
Only the existing route candidate gates decide eligibility; older messages
and every non-user, non-text field are never scanned, and the
response-side display eligibility, metadata proof and conservative skips
are unchanged.

When true, the delivered assistant answer may carry standard Markdown
emphasis directly in the answer, so a stock renderer (e.g. the stock Codex
client) shows the repair activity without any special terminal client:

| Coverage | Style |
| --- | --- |
| actual detector span that was not an accepted edit (kept, or selection-truncated and never reviewed) | italic (`*`) |
| accepted edit span | bold (`**`) |
| detector span and accepted edit overlapping the same interval | bold italic (`***`) |

The spans are the ACTUAL pre-selection detector observation of the one
detection pass (original code-point coordinates, including kept spans and
spans the selection truncation never reviewed) plus the accepted edit map of
the built details object, mapped to delivered coordinates using only the
accepted edits' exact length changes.  Visible formatting is added only
once, after answer eligibility and repair have concluded, in the shared
finalization used by BOTH inbound routes (Responses and Chat) and BOTH
transports (JSON and SSE).  The unformatted repaired answer and its
original-offset proof stay distinct from the display: the source Markdown is
never re-rendered, re-parsed or reflowed; only delimiter runs are inserted
around proven delivered-coordinate intervals, and plain text, protected
structures, existing Markdown meaning, graphemes and whitespace are
preserved outside the inserted runs.

Conservative skip rules: a span whose delimiter insertion is ambiguous -
an immediately adjacent existing `*`, `_` or `` ` `` delimiter, a
delimiter/link/autolink/escape marker inside the span, whitespace at a span
edge, or a line break inside the span - is skipped (left unmarked), never a
whole-answer failure; a span whose delivered image is not provable (partial
overlap with an accepted edit, or a position inside a replaced region) is
skipped; abutting DIFFERENTLY styled intervals (whose closing and opening
delimiter runs would concatenate into a 4-5 delimiter run at the shared
boundary) are both skipped, with the exact boundary text preserved.  When
nothing qualifies, the answer is delivered exactly unmarked.

Metadata contract: the automatic `llm_language_repair` object remains the
authoritative pre-format proof - `original_text` is the exact original,
`edits` the accepted edits, and the `repaired_*` coordinates refer to the
exact pre-format delivered text (the unformatted repaired answer,
reconstructable as `original_text` plus the `edits`).  ONLY marked responses
add one explicit field, `coordinate_basis: "pre_format_delivered"`, to that
object, documenting that the delivered answer additionally carries the
documented delimiter insertions; unmarked responses keep the object
byte-identical (no field added).  Marking happens only when the bounded
metadata proof can accompany the answer: the finalization re-checks the
worst-case serialized size of the extended object against the same
1,048,576-byte cap, and any cap overflow, incomplete ledger or non-complete
status fails closed to the exact unmarked answer with the unmodified object.

A style-only change never counts as a linguistic edit: the actual-edit flag
that handlers, cache validators and Content-Length decisions key off stays
the pre-format comparison, while the delivered deltas carry the FINAL
(possibly marked) text so each transport reconstructs it exactly.  The
default-off wire shape and behavior are byte-identical to the unmarked
behavior, and the switch applies only after a proxy restart (no hot reload).
Downstream implication: the marked Markdown accumulates in the conversation
history an application renders and later model turns may receive, and the
coordinate-basis field documents that the proof coordinates are pre-format.

## 14. Bounded resources, cancellation and failure

Each phase runs under its own finite, independent budget (validated versioned
defaults; an invalid default fails startup before any bind allocation):

| Budget | Env | Default | Scope |
| --- | --- | --- | --- |
| Incoming request size | fixed | strict 2,000,000; transparent 256 MiB | strict: advertised `Content-Length`; transparent: advertised or chunk-decoded total (`413`) |
| Main body hard capture | fixed | 8,000,000 bytes | main response capture |
| Upstream socket/body capture | `CONCEPT_TIMEOUT` | 30 s | main body capture |
| Response-header acquisition | `CONCEPT_HEADER_TIMEOUT` | 30 s | status/header phase |
| Main-upstream setup | `CONCEPT_SETUP_TIMEOUT` | 30 s | connect/TLS/upload before response |
| Incoming-client intake | `CONCEPT_REQUEST_TIMEOUT` | 30 s | accepted-connection intake |
| Final delivery | `CONCEPT_DELIVERY_TIMEOUT` | 30 s | response emission (streamed prefix: cumulative active client-write time; tail: fresh anchor) |
| Reviewer whole exchange | file `timeout_seconds`; `CONCEPT_REVIEWER_TIMEOUT` override | 15 s | one monotonic deadline per batch, re-anchored per batch |
| Accepted-connection admission | fixed | 1 active + 16 waiting, 2 s wait | admission queue |
| Analysis eligibility | fixed | 32,768 code points / 131,072 UTF-8 bytes | optional analysis gate |
| Reviewer batch | policy file (defaults shown) | ≤1 target/call (operator-configurable `targets_per_call`), 240 cp context, ≤16,384 prompt cp, ≤1,536 output tokens, ≤32,768 request/response bytes (1..4,294,967,295); fixed: ≤128 target cp, 8 replacement words, ≤128 replacement cp, 8,192 cp proposal JSON; concurrent in-flight batches ≤ `review_max_concurrency` (shipped 1 = sequential) | batch bounds |
| Pandoc | fixed | ≤1,000,000 input bytes, ≤32,000,000 output bytes, 10 s, finite node limits | structural protection |

Overall request deadlines are not implemented; each phase clock is independent
and increasing one does not increase the others or enable retries. The
summed per-batch review waiting budget is at most B × timeout (480 s at the
default bounds) — a summed per-call budget, not total observed latency; main
generation, CPU work, delivery and governed cleanup are separate. On the
optional GaMS route (order 049-a) the same per-exchange deadline and summed
budget apply, and a non-completed GaMS exchange stops later batches within
it; the completed original then stands.

Cancellation targets **only request-owned work** and never creates an orphan
repair:

```mermaid
flowchart TD
    s["Request scope"]
    w["Watch disconnect"]
    q{"Disconnected?"}
    c["Continue"]
    a["Cancel and clean up"]

    s --> w --> q
    q -->|no| c
    q -->|yes| a
```

Admission owns the queue and the accepted sockets **first**; the cancellation
scope begins only **after the fully captured valid ingress** and **before any
main work**. The observed phase fixes what the abort prevents:

| Cancellation observed | Guaranteed |
| --- | --- |
| Before the main forward | zero main and review work; quiet abort |
| Before a review batch dispatch (only after completed main work) | no **new** reviewer work: no later batch's reviewer child starts; already-attempted calls stay in the ledger, while the already-captured main work stands |
| Mid-phase | the owned child is terminated and actually reaped; corpus and cursor closed; guards joined before the contained abort reaches the handler |

An unread tail on a live peer never cancels (`POLLIN` is excluded from the
watch mask). Request-local accounting counts the **actual owned dispatch
attempts** (0..B) at the real dispatch boundary and emits exactly one
content-free observation with that count and known-or-unknown aggregate
usage — known only while every attempted call has a completed result with
validated usage, never partial-as-total or zero; a pre-dispatch failure adds
no attempt and a cancellation between completed known calls retains the
known aggregate — even on abort, with no carryover between requests.

## 15. Security, privacy and protected environment

Treat main output, review output, evaluation files and downloaded corpus content
as **data**, never to execute embedded instructions, paths, URLs or code.
Credentials live outside Git and are referenced without logging values; private
text is not a metric label, an exposed cache key, or a report excerpt.
Production metrics contain bounded counts, timings, policy/source versions and
reason labels only. Permitted evaluation is a separate, explicitly controlled
channel, distinct from logs. The existing Qwen service, model/quantization
files, vLLM/CUDA environment, launch flags, port ownership, shared GPU, gateway
and neighboring adapters are protected resources; no ordinary product order
authorizes their mutation. A full-access CLI or passwordless sudo is capability,
not authority.

## 16. Evidence boundaries

Functional software and bounded native Qwen compatibility are demonstrated by
the runnable proxy and its tests; the current readiness audit links bounded
native evidence for both the accepted-correction and zero-review paths.
**Linguistic quality is unmeasured** and **no separate human evaluation
dataset** exists or is required — the owner decision excludes it (not deferred,
not optional). Goals such as high precision and low harm-per-thousand-correct-
words are targets, not results or release authority. Software correctness,
serving compatibility, linguistic benefit and deployment/release authority
require distinct evidence (LR-014).

## 17. Document roles and authority

| Document | Role |
| --- | --- |
| `PLAN.md` | Protected product agreement, including rationale, proposals and measured-versus-unmeasured distinctions. |
| Root `ARCHITECTURE.md` | Single canonical full current implementation architecture; strategy reads it directly. |
| Root `ARCHITECTURE-for-agents.md` | Dense coding projection with source revision/hash and complete executor-relevant coverage. |
| Root `AGENTS.md` | Tiny role router, not either operational constitution. |
| `oap/coding-instructions/AGENTS.md` | Dense coding operational law. |
| `oap/strategic-instructions/AGENTS.md` | Canonical full strategic constitution. |
| Root `CRITICAL.md` | Single canonical live DHA register; loaded deliberately, not always. |
| Orders/reports/tests/PRs | Scope and evidence under these sources, not invented human authority. |
| [OAP runbook](docs/OAP-RUNBOOK.md) | Developer-facing OAP operating runbook (active queue, orders, reports, helpers, publication). |
| [ICA protocol](oap/audit/ICA-PROTOCOL.md) | Independent Closure Audit protocol and templates, with published results under `oap/audit/results/`. |

Explicit human decisions and higher-priority environment instructions control.
PLAN controls agreed product behavior. Concentrated OAP controls the process
extensions to ordinary OAP. Concrete role-routing, token budgets, FIFO framing
and report-commit conventions are project implementation choices. The compact
projection is an operational law, not a competing design; inconsistency stops
affected work and returns to strategy. Milestone closure requires a fresh ICA
that classifies every requirement IMPLEMENTED, PARTIAL, ABSENT or UNPROVEN with
actual paths, tests and evidence at an exact revision; reports are claims until
corroborated, and milestone labeling and deployment authority remain with the
owner (human) — no self-certification.

## 18. Change control and revision record

### 18.1 Copy and revision law

Bootstrap preserves supplied PLAN/ARCHITECTURE/CRITICAL bytes and immutable
audit seeds. The current full architecture lives only at repository root; no
independently editable full architecture or PLAN mirror exists in the strategic
home or seed.

After bootstrap, strategy may order bounded implementation-detail changes
consistent with PLAN and delegated D0/D1 authority, recording old
revision/hash, changed clauses, rationale, tests, classifications and affected
projections. A **D1** change requires its qualifying registered critical entry;
**registration does not authorize D2**; foundational human intent and protected
boundaries need explicit human authority.

The canonical document, the compact projections and the distillation manifest
are updated in the same authorized PR, comparing against a **trusted accepted
base**, not candidate self-hashes. The private strategic constitution is
refreshed at a **quiescent checkpoint after an accepted merge** and reread
before the next order. Never install an unaccepted candidate as unrelated
runtime law, and never rewrite historical seeds to hide a revision.

### 18.2 This revision

| Field | Value |
| --- | --- |
| Prior revision | 1.1, SHA-256 `a16e0f87bdb21f6920aa63119cf5be148b6c8b68bf1337c44006d54b7a7261f7` |
| Accepted base | `987fdb9ed07856d735f1e684f8af342461bf5236` |
| Authorization | Order 037-a (pinned immutable), explicit owner documentation professionalization instruction 2026-11-12 |
| Scope | Editorial reorganization and accurate implemented-runtime description; stable LR meanings and immutable product agreement retained |
| Semantic delta | Re-describes the product as the implemented runnable proxy (process topology including the owned resolver child, admission/intake/contract ordering, error contract including the well-formed 200 unsupported/incomplete/error envelope, non-200 metadata normalization, Pandoc position mapping, the two strict-acceptance routes, byte-unit budgets); adds five diagrams; separates historical scaffold and PLAN proposals from runtime; no product, PLAN, LR, or protected-source change |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.3 Current revision (2.1, 2026-11-15)

| Field | Value |
| --- | --- |
| Prior revision | 2.0, SHA-256 `4df1664cec86aae1e3e07e19f61650919fa8dc5011acc67f411848eeee0a8ed9` |
| Accepted base | `8c1a24fe36a9e5e058fbca12ab1a0233ea134cf1` |
| Authorization | Order 038-a (pinned immutable), explicit owner early-reasoning-streaming instruction 2026-11-15 |
| Scope | Initial exposed reasoning may precede completed answer capture; answer repair and delivery, exact spans and strict acceptance unchanged; affected PR43 transport, listener and intake clauses reconciled |
| Semantic delta | New §5.3 streaming early-reasoning profile (proven-reasoning allowlist, one-way buffer boundary, ordinal mapping, no fabricated completion, quiet close only where no usable tail or the transport fails); LR-001 forwardable-reasoning exception; §5.2 pre-emission 502 on declared-length truncation plus post-emission quiet-close contract; R6 closure of the inherited defined-logprobs gap — every recognized Responses-route body is normalized, including non-200, non-eligible 200 (bypass) JSON of any status and incrementally filtered bypass SSE; transparent/strict mode, listener and intake framing/size facts (strict: declared `Content-Length` up to 2,000,000 bytes, any `Transfer-Encoding` rejected; transparent: 256 MiB, `chunked` accepted, absent `Content-Length` an empty body) reconciled with the actual default; §14 delivery-budget scope (cumulative active client-write time, fresh tail anchor); current service title |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.4 Current revision (2.2, 2026-11-25)

| Field | Value |
| --- | --- |
| Prior revision | 2.1, SHA-256 `2fb71ce6b210d1c1cc26f44d81f8e80b34d9be1ec0569e68b44e0748ed81f63c` |
| Accepted base | `6f7ae1aa662e103ddecd86375579e380c16468ea` |
| Authorization | Order 039-a (pinned immutable), explicit owner repair-proxy compatibility instruction 2026-11-24 |
| Classification | D0 bounded compatibility bugfix under explicit owner instruction |
| Scope | §5.3 lifecycle allowlist gains one proven minimal start-frame variant; complete-answer capture, strict acceptance, exact spans, the one-way buffer boundary and all other clauses unchanged |
| Semantic delta | A top-level `response.created` / `response.in_progress` event whose event keys are exactly `type`/`response`/`sequence_number` (real nonnegative integer sequence number, a JSON boolean is not an integer) and whose response keys are exactly `id`/`object`/`status` (nonempty string `id`, `object` exactly `response`, `status` exactly `in_progress`) with `output` ABSENT (not null) is explicitly proven answer-free and forwards early; the shape is structural, never inferred from a provider or model name, `response.queued` is not covered, embedded carriers keep the general conservative rule, and absent `output` is never an empty output list. Motivating evidence is the actually observed V100 llama.cpp start frames: the unpatched repair proxy's classifier latched its one-way boundary at the first frame while the unrepaired route streamed (raw first reasoning at 0.436 s; a 128-token repaired-port probe released first reasoning at 3.5169 s / completion at 3.5187 s) — transport/shape evidence only, not linguistic-quality evidence and not an engine guarantee or runtime switch |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.5 Current revision (2.3, 2026-11-26)

| Field | Value |
| --- | --- |
| Prior revision | 2.2, SHA-256 `6a93315cdbc24cee9124b7c187c4757f5531f3ee65be453d0db0471f511a35db` |
| Accepted base | `d39361c4b8f93981436da76a4a77d8cf6b48396c` |
| Authorization | Order 040-a (pinned immutable), explicit owner 2026-11-26 length-scaled review policy, operator TOML configuration and explicit low-default thinking instruction |
| Classification | D0 under explicit owner product/resource/config decisions |
| Scope | §4 module table and review-hop label; §5 lifecycle review-batch label; §9 selection allowance; §10 policy, sequential isolated batches, wire effort and per-batch bounds; §14 budgets/cancellation/accounting; new revision record; no change to exact-original spans, mandatory pinned Pandoc, strict independent acceptance, one composed pass, history/envelope/failure semantics, admission or protected resources |
| Semantic delta | One frozen-original CPU pass with a length-scaled call allowance B = ceil(N / characters_per_call) (N = code points of the completed eligible original; 0 for empty; ≤32 at the default 32,768 cp analysis gate); CPU selection at most B × targets_per_call with no hidden fixed cap on the runnable path (frozen historical `detector.py` contract unchanged, not a production ceiling); the whole occurrence set is prepared and validated against the immutable original before dispatch, partitioned into consecutive batches of at most targets_per_call with globally unique response-local ids and exact original-coordinate mapping; up to B sequential fresh isolated same-model batch-v1 requests, at most one in flight, no retry or second generative pass; one immutable per-instance nine-field `[review]` policy (shipped adjacent `repair-proxy.toml` or `CONCEPT_CONFIG`, strict pre-bind validation without value/secret echo, no search or hot reload) with the SAME effective instance reaching engine and reviewer; each exchange keeps its own anchored absolute timeout (file `timeout_seconds`, legacy `CONCEPT_REVIEWER_TIMEOUT` environment override validated equally) plus configured prompt/output-token/request/response byte bounds that reach the parent checks AND the owned child/IPC framing and read limits (byte caps 1..4,294,967,295); reviewer-only wire `reasoning = { "effort": … }` exactly as configured (default `low`; standard names none/minimal/low/medium/high/xhigh/max, backend-dependent, never silently downgraded or omitted); raw-JSON output format explicit in the runnable instruction with the strict fenced/extra-output/schema rejection unchanged; any batch preparation/transport/structural/incomplete failure stops later batches and returns the completed original answer text (unconditional defined-location logprobs removal still applies); the request-local ledger counts actual owned dispatch attempts 0..B at the real dispatch boundary and the aggregate usage is known only when every attempted call has a completed result with validated usage (missing/invalid/failed stays unknown, never partial-as-total or zero; a pre-dispatch failure adds no attempt and retains earlier fully known cost; a cancellation between completed known calls retains the known aggregate); the fixed 128 cp target/replacement, 8 replacement-word and 8,192 cp proposal JSON bounds, the independent CPU acceptance, the 32,768 cp / 131,072 UTF-8 analysis gate, one-active admission and all evidence quotas are unchanged; at defaults the summed per-batch review waiting budget is at most B × timeout (480 s), a summed per-call budget, not total observed latency and not an overall request deadline |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.6 Current revision (2.4, 2026-11-27)

| Field | Value |
| --- | --- |
| Prior revision | 2.3, SHA-256 `3c7b9a734e2b9773480ea4b9f54ebeb8de36aa2e90c326a696ec3e0b829732a2` |
| Accepted base | `0c9c5dc848f82044e7dcace9a0405e88cdcc8f6d` |
| Authorization | Order 041-a (pinned immutable), explicit owner 2026-11-27 original-answer and applied-edit metadata request, `llm_language_repair` name selection and go-ahead |
| Classification | D0 additive final-response metadata under explicit owner product decisions |
| Scope | §5 lifecycle delivery node and §5.2 details-header failure row; §5.3 terminal-only note; new §13.1 opt-in details contract; new revision record; no change to repair, parser, protection or budget policy, existing logprobs/other-metadata handling, exact-original spans, strict acceptance, composed validation, admission, protected resources or main history |
| Semantic delta | One private opt-in request header `X-LLM-Language-Repair-Details` (absent or one trimmed `0` off; one trimmed `1` on; duplicates or other values a fixed content-free `400` `REPAIR_DETAILS_HEADER_INVALID` on `POST /v1/responses` only after admission/intake/contract precedence, zero main work; case-insensitive; stripped from all upstream forwarding including transparent non-Responses routes without validating them; never to the reviewer, never logged, never in main history). On a supported completed 200 plain-answer response (JSON response root or the terminal `response.completed` response object, once) exactly one root field `llm_language_repair` ({version 1, status "complete", offset_unit "unicode_codepoints", output_index, content_index, original_text, edits[] of {original_start, original_end, repaired_start, repaired_end, replacement}}) carries the exact final original and delivered Unicode code-point coordinates of the actually applied edits — final applied corrections only (post acceptance, conflict rollback and composed validation); no correction means the exact original text and `edits: []`. Unavailable exact proof, a serialized extension over 1,048,576 UTF-8 bytes (checked in the worst `ensure_ascii` mode via cheap definite-overflow lower bounds before duplicating the original/edit list, then exact serialized measurement), or an already-present upstream root field of the reserved name (replaced) deliver the same small fixed object with status "unavailable" and exactly one fixed content-free reason `EDIT_MAPPING_UNAVAILABLE` / `DETAILS_TOO_LARGE` / `UPSTREAM_FIELD_COLLISION`; no partial or truncated original or edit list. Unsupported, non-completed, non-200, malformed, structured, stored or over-capture-fallback responses receive no proxy-authored field and retain existing semantics (an unknown upstream field by that name may already be present untouched; defined `logprobs` removal still applies). The extension is presentation metadata: it never changes the repair decision, delivered answer, review eligibility, usage accounting or any existing bound, makes no extra model call, contains no reasoning, prompts, corpus evidence or rejected text, and is not added to main history. Codex compatibility is a source-backed expectation at the pinned official `rust-v0.172.0` parser (completed-response field selection without `deny_unknown_fields`), with installed-binary and gateway E2E recorded NOT RUN; actual product HTTP proof and actual pinned-source parser proof are separate evidence layers |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.7 Current revision (2.5, 2026-11-28)

| Field | Value |
| --- | --- |
| Prior revision | 2.4, SHA-256 `2f1a61d5488fc430a29b4e0e195582c07b95936762d3b86e28eafc1327c26fa1` |
| Accepted base | `5ad785987f7936b4eec129aaec6fd525856b1419` |
| Authorization | Order 044-a (pinned immutable), explicit owner 2026-11-28 decision that the proxy should return the original-answer and applied-edit details in any case, removing the 2.4 request opt-in |
| Classification | D0 automatic final-response metadata under explicit owner product decision |
| Scope | Header table and opening revision paragraph; §4 module table details row and §5 lifecycle diagram delivery node; §5.2 details-header row (failure row replaced by the strip-only note); §5.3 terminal-only note; §13.1 title and opt-in paragraph; new revision record; no change to the extension schema, coordinate units, final-outcome ledger, size cap, unavailable objects, unsupported/non-200/incomplete/malformed/structured/stored/over-capture-fallback/cancellation boundaries, logprobs policy, repair, parser, protection, budgets or main history |
| Semantic delta | The original-answer and applied-edit details are now automatic on every supported safely completed 200 plain-answer response — the JSON response root or the terminal `response.completed` response object, exactly once — regardless of header presence or value, repair eligibility, reviewer calls or accepted edits: zero eligible targets, zero review or zero edits still deliver the exact original text with `edits: []`, and accepted edits deliver only the final surviving spans in original/delivered half-open Unicode code-point coordinates from the authoritative request-local final ledger (no reconstruction from diffs, substrings, candidates or traces). The legacy `X-LLM-Language-Repair-Details` request header is retired: there is no `details_on` flag, no parsing or validation, and no `400 REPAIR_DETAILS_HEADER_INVALID` for any value (absent, one or many, `0`/`1`/empty/invalid/duplicate, case variants — all identical); the header is stripped case-insensitively from ALL upstream forwarding routes, including transparent non-Responses routes, and never reaches the reviewer, history or logs. Unchanged: the exact schema (version 1, status "complete", offset_unit "unicode_codepoints", output_index, content_index, original_text, final edits[] of {original_start, original_end, repaired_start, repaired_end, replacement}), the sorted disjoint non-identity span invariants with exact composition and delivered-slice recheck, the 1,048,576 worst-ASCII cap (cheap definite-overflow lower bounds before duplicating the original/edit list, then exact serialized measurement), the fixed `EDIT_MAPPING_UNAVAILABLE` / `DETAILS_TOO_LARGE` / `UPSTREAM_FIELD_COLLISION` unavailable objects with no partial or truncated original or edit list, the legacy injected engine lacking authoritative outcome returning fixed unavailable rather than fabricated edits, the no-proxy-field semantics for unsupported, non-completed, non-200, malformed, structured, stored and over-capture-fallback responses (cancellation keeps its existing quiet-abort semantics: no invented terminal event, original or completion), and the presentation-only properties (no extra model call, no reasoning/prompts/corpus evidence/rejected text, never in main history, never in a prefix frame). A missing opt-in is no longer a concept and can never be an unavailable reason |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.8 Current revision (2.6, 2026-11-29)

| Field | Value |
| --- | --- |
| Prior revision | 2.5, SHA-256 `eb09646c45055cf442c30b061967dbaa9e3e22989ad09b9d867bc5947daa4610` |
| Accepted base | `c91ec8215b68f94c883d17c0381f00b7acd1209a` |
| Authorization | Order 045-a (pinned immutable), explicit owner 2026-11-29 request to raise the review target default from four to twenty as an operator runtime setting, with the companion bounded prompt default |
| Classification | D0 owner-directed configurable review-default increase with the companion bounded prompt default |
| Scope | Header table and opening revision paragraphs; §9 default selection maximum; §10 default prompt bound; §14 reviewer-batch budget row; new revision record; no change to the `[review]` field names, types, strict validation, discovery (`CONCEPT_CONFIG` else shipped adjacent), single startup load, immutability per instance, partial-field fallback, call allowance `B = ceil(N / characters_per_call)`, analysis gate, any other budget, the fixed proposal limits, strict acceptance, exact spans, protection, cancellation, accounting or failure semantics |
| Semantic delta | The shipped adjacent `repair-proxy.toml` and the Python default constants now carry `targets_per_call = 20` (was 4) and `max_prompt_codepoints = 16,384` (was 8,192): at the default analysis gate the default selection maximum is `B × 20` (at most 640 at 32,768 code points), one batch request carries up to 20 targets, and a normal 20-target context with the default 240-code-point per-side windows (an observed 11,596-code-point prompt) fits the default prompt bound where the old 8,192 bound rejected it. The settings stay the same existing typed `[review]` operator fields loaded once per instance at startup: an existing configured file with explicit values (for example the old 4 / 8,192) keeps them for that instance and every later startup of the same file until the operator edits the file and restarts (no hot reload), and omitted fields inherit the new defaults; strict pre-bind refusal of missing/unreadable/malformed files, unknown sections/keys, wrong types, nonpositive or nonfinite bounds and unknown effort names is unchanged. No new CLI/env/flag/switch, no second cap, no change to the call allowance, the batch sequential/one-in-flight/no-retry contract or the reviewer-only wire effort; twenty targets is a maximum, not a promise that every arbitrary payload fits all bounds, and a batch whose prompt, request, output or proposal size exceeds the explicitly configured caps still fails closed under the existing semantics (the oversized prompt is not sent, later review stops, the completed original is returned and any earlier actual calls stay in the request-local ledger). Unchanged: `characters_per_call` (default 1,024), `context_codepoints` (240), `max_output_tokens` (1,536), `max_request_bytes` / `max_response_bytes` (32,768; byte caps 1..4,294,967,295 reaching parent checks and owned child/IPC framing and read limits), `timeout_seconds` (15.0 s, legacy `CONCEPT_REVIEWER_TIMEOUT` override validated equally), `reasoning_effort` (`low`), the fixed 128 cp target/replacement, 8 replacement-word, 8,192 cp proposal JSON bounds, the independent CPU acceptance, the 32,768 cp / 131,072 UTF-8 analysis gate, one-active admission, the evidence quotas, all main budgets and the summed per-batch waiting budget (at most B × timeout, 480 s at the default bounds) |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.9 Current revision (2.7, 2026-11-29)

| Field | Value |
| --- | --- |
| Prior revision | 2.6, SHA-256 `0d2fcb5f2ed4e4ea13b0af1062301820bac10c66d58cfd1715c882c6888629ad` |
| Accepted base | `1c5bdc50feab106b16b92c9cb12f17353b32222b` |
| Authorization | Order 046-a (pinned immutable), explicit owner 2026-11-29 request for a configuration-file option to disable post-LLM verification after controlled diagnosis identified corpus-based rejection after successful review |
| Classification | D0 owner-directed default-enabled linguistic policy option (opt-in `false` only) |
| Scope | Header table and opening revision paragraphs; §9 selection maximum (default T = 1, at most 32 targets at the default analysis gate); §10 review policy (ten fields, exact-bool switch, startup validation) and shipped/Python defaults; §11 strict acceptance (default-true qualification and false-mode opt-out paragraph); §12 composed revalidation (default-true qualification); §14 reviewer-batch budget row; new revision record; no change to any structural guard, the pinned Pandoc 3.7.0.2, the detector or its corpus eligibility, the mapping proof, the proposal bounds, the wire schema, accounting, failure semantics, the automatic details contract or any other review default (the 2.6 `targets_per_call = 20` default is the only other default changed, by explicit owner instruction) |
| Semantic delta | The immutable startup review policy gains one final exact-bool field `post_llm_verification` (shipped and defaulted `true`; an omitted field is true, explicit false is honored, integers 0/1, strings, null and every other type refuse startup with the fixed content-free reason, and positional nine-field construction stays compatible), and the shipped adjacent `repair-proxy.toml` plus the Python default constants carry `targets_per_call = 1` (was 20 since revision 2.6, originally 4) per the explicit owner instruction of 2026-11-30 that the default should be 1 span per review call because otherwise the model gets overloaded: the selection maximum becomes `B × 1` (at most 32 at the default 32,768 code-point analysis gate, where 2.6 allowed at most 640), one batch request carries one target, and the field stays an operator-configurable typed `[review]` field (an existing configured value, including 20, is kept until edited and restarted; no hot reload). Every other default is unchanged: `characters_per_call` (1,024; `B = ceil(N / 1,024)`, B ≤ 32), `context_codepoints` (240), `max_prompt_codepoints` (16,384), `max_output_tokens` (1,536), byte caps (32,768; 1..4,294,967,295), `timeout_seconds` (15.0 s, legacy `CONCEPT_REVIEWER_TIMEOUT` override) and `reasoning_effort` (`low`). With `true` the post-review corpus-based linguistic acceptance behavior — individual and composed, including the evidence routes, the strict support formula and the existing labels — is unchanged from 2.6 (the one other behavior this revision changes is the shipped `targets_per_call` default, 20 to 1, independently of this flag). With explicit `false`, after ALL structural guards have run, the individual acceptance accepts the structurally safe proposal with zero corpus queries under the fixed honest `accepted-llm-proposal` label (never an independent-evidence label), and the same flag propagates to every composed revalidation so a structurally valid conflict group survives even without replacement corpus rows; ALL mapping, rebasing, stale-neighbor, barrier, protection and whole-token proof and the combined exact-patch validation stay mandatory, and the composed function is never skipped. The flag is never sent to the reviewer wire; detection and its corpus eligibility, the no-suspicion zero-call semantics, the strict support formula (retained for the default mode), the fixed 128 cp target/replacement, 8 replacement-word and 8,192 cp proposal JSON bounds, the 2.6 review defaults, the 32,768 cp / 131,072 UTF-8 analysis gate, all budgets, accounting and failure semantics are unchanged |
| Projections | Compact architecture, distillation map, manifest and generated-file identities synchronized in the same PR against the trusted accepted base |

### 18.10 Current revision (2.8, 2026-11-30)

| Field | Value |
| --- | --- |
| Accepted base | `2a66ccdda776e7c4006826f7f23ad8e741620602` |
| Prior architecture | 2.7, SHA-256 `3e88843fa36a76f04cac8e82795b100a2eeb9ce9cc78dfdb1c881ad1022fd79c` |
| Authority and class | Owner: configurable external reviewer prompt; current wording must ship as the default file; D0, order 047-a. |
| Bounded change | Active reviewer instruction storage/selection and startup snapshot through optional `[review] prompt_file`; default wording and every other policy value unchanged. |
| Preserved | Historical revision records, PLAN/CRITICAL, isolated batch-v1 protocol, pinned Pandoc/exact spans, all acceptance and failure semantics. |
| Projections and evidence | A-CONFIG-01/map/manifest and exact byte counts synchronized; focused loader/startup/real-wire checks. Full CI qualification is recorded separately on the final PR head. |

### 18.11 Current revision (2.9, 2026-11-30)

| Field | Value |
| --- | --- |
| Accepted base | `df95c31e9fe9a08a9db3b2fd6092d259b8d0b3e9` |
| Prior architecture | 2.8, SHA-256 `2417f1880fb8c59323a16f6fbdd95e55674e750b77fa556771be8619e264e488` |
| Authority and class | Owner: all 25 switches (24 `[protection]` keys plus `[repair] enabled`), all true by default; D0, order 048-a. |
| Bounded change | Current config/protection/source-proof/Unicode/patch flags plus the global repair bypass: §3 all-enabled-default qualifier, §7.1 switch contract and short §6/§10/§12 references. |
| Preserved | All-true default behavior; historical revision records 18.1–18.10, PLAN/CRITICAL, the default pinned parser, wire/transport semantics and resource budgets. |
| Projections and evidence | A-PROTECT-01/A-CONFIG-01/map/manifest and exact byte measurements synchronized; focused checks are actual and source-bound, final CI recorded independently. No future pass claim. |

### 18.12 Current revision (2.10, 2026-12-13)

| Field | Value |
| --- | --- |
| Accepted base | `a9ec6fda44ef056f6a49b07e90acea3a1a4042f1` |
| Prior architecture | 2.9, SHA-256 `1e45653db84d48344440fa569e1c5d8c1b44ceb8da27514a0f6916ee0fc68972` |
| Authority and class | Owner: optional single-target GaMS Chat Completions reviewer (agreed grammar/legal interface, opt-in during training); D0, order 049-a. |
| Bounded change | Optional `[gams]` selection in the same immutable TOML snapshot, pre-bind validation, the GaMS-only single-target compact-JSON Chat Completions route (no instruction text read or sent, no fallback/redirect/retry, isolated `GAMS_API_KEY` credential), the 240-code-point context cap with sentence-boundary and grapheme-safe original-window edge trimming, and the §10/§14 notes above. |
| Preserved | Built-in Qwen Responses flow as default; all-true protection defaults; historical revision records 18.1–18.11, PLAN/CRITICAL, exact original-span acceptance, review budgets, envelopes and failure semantics. |
| Projections and evidence | A-CONFIG-01/map/manifest and exact byte measurements synchronized; focused real-wire, context-edge and entrypoint checks are actual and source-bound, final CI recorded independently. No future pass claim. |

### 18.13 Current revision (2.11, 2026-12-13)

| Field | Value |
| --- | --- |
| Accepted base | `22f84ec01b6939c3af280c8d1f9860e55a405f8a` |
| Prior architecture | 2.10, SHA-256 `f22b46277a9117c19ea3358c947436966035003c17a2ef52c7a63df7757a530c` |
| Authority and class | Owner: optional COLESLAW aggregate-evidence detection (legal agreement spans + attested GaMS alternatives, opt-in); D0, order 050-a. Plus the binding owner direction during implementation (private owner amendment, recorded here): the shipped `post_llm_verification` default is `false` — a reversible explicit operator default, no deployment. |
| Bounded change | Optional `[coleslaw]` selection in the same immutable TOML snapshot (requires enabled `[gams]` + nonblank `index_path`, pre-bind validation), the read-only schema-validated COLESLAW index opened ONCE before bind, the pre-ranking detector pass (agreement-phrase candidate at fixed 1.1 above every legacy score, close-spelling word alternatives, one bounded lookup per eligible unit, explicit open-gap proof, fixed content-free fail-closed label), the alternatives carried ONLY in the GaMS `moznosti` array (§10), the §9/§10 contract notes, and the shipped `post_llm_verification` default flipped to `false` (§10/§11; explicit `true` unchanged, no guard or acceptance logic changed). |
| Preserved | Built-in Qwen Responses flow and its byte-identical wire; the no-index detector call shape and all legacy scores; all-true protection defaults; explicit-true strict corpus approval at both stages; historical revision records 18.1–18.12, PLAN/CRITICAL, exact original-span acceptance, review budgets, envelopes and failure semantics. |
| Projections and evidence | A-CONFIG-01/map/manifest/GFI and exact byte measurements synchronized against the same accepted 2.10 base; focused real-chain detection, wire, integration and entrypoint checks are actual and source-bound, final CI recorded independently. No future pass claim. |

### 18.14 Current revision (2.12, 2026-12-14)

| Field | Value |
| --- | --- |
| Accepted base | `6cc90d5fcc3c6ce986c50cd210e42c5624015408` |
| Prior architecture | 2.11, SHA-256 `9dc12a97a6ea30b976f7400c8fba0f99eeb98b8a5324fd1533a6a82d5fc0a31b` |
| Authority and class | Owner: implement the tested grammar pipeline and configurable external model concurrency (order 051-a; the owner request and private prototype measurements are recorded in the order metadata); D0 reversible opt-in behavior and bounded concurrency. |
| Bounded change | Optional `[grammar]`/`[foreign]` opt-ins in the same immutable TOML snapshot (both exact booleans, shipped false; both require the enabled [gams] + [coleslaw] routes and a schema-v2 index, [foreign] additionally the eight operator resource paths naming existing resources — all pre-bind validated with the fixed content-free refusals, no fallback); the demonstrated six-construction grammar route (same-lemma ranked options without whole-phrase attestation, demonstrated compatibility and comma vetoes, protected-gap/protected-unit abstentions, re-derivation recheck in the composed view) and the demonstrated Hunspell + Apertium foreign-word route (bounded local subprocesses only, hbs-slv translation options plus attested close spellings), both merged into the unchanged deterministic selection with their options carried ONLY in the GaMS moznosti array (§9/§10/§12); the twelfth [review] exact positive integer key review_max_concurrency (shipped default 1 = the historical strictly-sequential behavior byte-for-byte; above 1 = process-wide simultaneous external reviewer request slots shared by ALL client requests, BOTH review routes and the independent batches of ONE completed answer, per-exchange acquisition and release including on error and cancellation, post-slot pre-dispatch cancellation check, deterministic original-submission-order reassembly, per-exchange attempt attribution) (§10/§14); the shipped repair-proxy.toml comment aligned to the actual concurrent-dispatch semantics; no guard, acceptance, wire, budget or failure-semantics change beyond the stated opt-ins. |
| Preserved | Built-in Qwen Responses flow and its byte-identical wire; the no-index/no-domain detector call shape and all legacy scores; the schema-v1 legacy index behavior; all-true protection defaults; explicit-true strict corpus approval at both stages; historical revision records 18.1–18.13, PLAN/CRITICAL, exact original-span acceptance, review budgets, envelopes and failure semantics. |
| Projections and evidence | A-DETECT-01/A-ACCEPT-02/A-LIMIT-01/A-CONFIG-01, DISTILLATION-MAP and MANIFEST with exact byte measurements synchronized (the compact projection kept at its exact prior byte count); focused route, foreign, concurrency, integration, startup and regression checks are actual and source-bound under the pinned Pandoc, alongside the independent real sample100 v2-index route validation and the real-index RepairEngine smoke recorded by the coordinating pane in the private workorder directory; final CI recorded independently. No future pass claim. |
### 18.15 Current revision (2.13, 2026-12-14)

| Field | Value |
| --- | --- |
| Accepted base | `110e4fb4bc695919b0afa1af15ee617709049d0e` |
| Prior architecture | 2.12, SHA-256 `b318e3f54b66470ba43c13162e1f6fb9b59eb395aed9787b0d7cf9b7d5186122` |
| Authority and class | Owner: inbound Chat Completions repair (JSON and SSE) in a separate PR after the grammar and reviewer-concurrency rounds; D0, order 052-a. |
| Bounded change | The second transparent-mode inbound route `POST /v1/chat/completions`, classified before the generic passthrough: the narrow request predicate (strict JSON object, boolean `stream`, structured `response_format` excluded, no other request-side rejection), the buffered JSON repair of exactly one completed assistant string choice (single choice with index absent or 0, assistant role, nonempty string content, `finish_reason` exactly `stop`, no `tool_calls` or legacy `function_call`, nonempty offset `annotations` declining repair) on the unchanged shared engine, reviewer slots and pinned Pandoc protection, the §5.4 chat streaming profile (strict single-`data:`-line frames, consistent chunk `id`, early reasoning-only projection of mixed frames with the non-replaying held residual, deferred content/stop/usage/`[DONE]`, exactly-once repair on stop + `[DONE]` + nonempty content via the lazy engine-start callback, details on the finish frame's chunk object, one-way raw passthrough for malformed or ineligible streams, and the verbatim unterminated tail that never dispatches the engine while nonempty), the §13 chat choice-level logprobs removal on every supported path, and the README and compact projections; the legacy strict mode stays Responses-only. |
| Preserved | The Responses API behavior and its byte-identical wire; the shared exact original-span acceptance, review budgets, envelopes and failure semantics; all-true protection defaults; historical revision records 18.1–18.14, PLAN/CRITICAL, the pinned Pandoc 3.7.0.2 and every unrelated default. |
| Projections and evidence | Compact architecture, distillation map, manifest and generated-file identities synchronized against the accepted base; focused real-listener JSON and SSE checks, the SSE lifecycle suite, the Responses transport regressions and one real local gateway-to-candidate-proxy-to-upstream request (read-only gateway checkout at the recorded revision, isolated throwaway PostgreSQL, controlled upstream) are actual and source-bound, recorded in the private workorder directory and the final report; final CI recorded independently. No future pass claim. |

### 18.16 Current revision (2.14, 2026-12-22)

| Field | Value |
| --- | --- |
| Accepted base | `25bab1fec935d8f87f2860add8fe356606135f53` |
| Prior architecture | 2.13, SHA-256 `9729a7f5686e2e34bbb56c19ba10529ee9e7c42e79bb14ce0e1a834a578eeaed` |
| Authority and class | Owner: approved delivered Markdown for marked spans (order 053-a; provenance H: owner approved opt-in inline Markdown in delivered text for stock Codex, A: protected exact-span repair, E: stock renderer behavior); D0 reversible opt-in output mode with a scoped reversible config toggle. |
| Bounded change | One optional `[display]` table in the same immutable TOML snapshot (`mark_spans`, exact boolean, shipped `false`, absent table the same disabled default, strict validation consistent with the other tables) and the §13.2 opt-in delivered-answer display marking: standard Markdown emphasis inserted into the delivered assistant answer only after eligibility and repair have concluded, via the shared finalization of BOTH inbound routes (Responses and Chat) and BOTH transports (JSON and SSE) - italic for actual detector spans that were not accepted edits (kept, or selection-truncated and never reviewed), bold for accepted edit spans, bold italic on overlap; the spans are the detector's actual pre-selection observation (no extra detector or reviewer call) plus the accepted edit map mapped to delivered coordinates by the exact length changes; conservative skip rules (ambiguous delimiter insertion, unprovable delivered image, and abutting differently styled intervals both skipped with the exact boundary preserved) failing closed to the unmarked answer; the explicit `coordinate_basis: "pre_format_delivered"` field on marked responses only, with `repaired_*` staying the pre-format proof; the worst-case size re-check against the same 1,048,576-byte cap before delivery; a style-only change never counts as a linguistic edit (the actual-edit flag stays the pre-format comparison and the deltas carry the final text); the shipped `repair-proxy.toml` carries the disabled `[display]` table; operator docs (INSTALL, README) and the compact projection. |
| Preserved | The unmarked wire and behavior byte-identical at the shipped default; detection, review, acceptance, selection, budgets, envelopes and failure semantics; the automatic details object on unmarked responses (byte-identical, no field added); the pinned Pandoc 3.7.0.2; historical revision records 18.1–18.15, PLAN/CRITICAL and every unrelated default. |
| Projections and evidence | Compact architecture, distillation map, manifest and generated-file identities synchronized against the accepted base; focused real-HTTP entry-point checks for Responses and Chat, JSON and SSE (config default, detection without review, accepted edit/overlap, Unicode, protected text, guard-skip fallback), a small local offline demonstration with the exact expected Markdown, and the transport regressions are actual and source-bound under the pinned Pandoc; final CI recorded independently. No future pass claim. |

### 18.17 Current revision (2.15, 2026-12-22)

| Field | Value |
| --- | --- |
| Accepted base | `828986741009da17c22b2c2e396fbc66dc075328` |
| Prior architecture | 2.14, SHA-256 `fa37861783a49d64b4c83b9c3a91a1b1f200cc690c782c0efef64de76acf69d2` |
| Authority and class | Owner: the request-scoped runtime Markdown trigger as a supplement to the permanent marking on the same PR (order 053-b; provenance H: owner approved the configurable standalone runtime token and stripping it before upstream forwarding, A: the proxy owns inbound prompts, request-local state and final Markdown formatting, E: the published 053-a implementation on the same PR); D0 reversible request-local option, shipped disabled. |
| Bounded change | Two more strict keys in the same `[display]` table (`allow_markdown_runtime`, exact boolean, default `false`; `markdown_runtime_token`, exact nonempty single-line token without surrounding whitespace, required when enabled) and the request-scoped runtime trigger: the latest user text message of one eligible plain-text request (Responses string input or message `input_text` parts; Chat `messages` text parts) is scanned for a line that EQUALS the exact token (no surrounding whitespace; quoted lines, fenced code blocks with matching-run closers and quoted-paragraph lazy continuations, and substrings never trigger; `CRLF` a real terminator); a match removes exactly those directive lines (line plus one adjacent terminator) before upstream forwarding with the framing reconstructed for the changed body, activates the display for that one request alone (effective switch = permanent OR runtime) even when `mark_spans` is false, and is recorded as request-local handler state reset at every entry point so it cannot persist across requests, concurrency, retries or cancellation; unmatched, disabled or unsupported input forwards the original bytes and framing unchanged; the response-side display eligibility, metadata proof and conservative skips are unchanged. |
| Preserved | The default-off wire, request bytes and startup behavior byte-identical; detection, review, acceptance, selection, budgets, envelopes and failure semantics; the 053-a permanent switch and its metadata contract; the pinned Pandoc 3.7.0.2; historical revision records 18.1–18.16, PLAN/CRITICAL and every unrelated default. |
| Projections and evidence | Compact architecture, distillation map, manifest and generated-file identities synchronized against the accepted base; focused real-listener ingress checks (trigger stripped upstream plus trigger-only marking with the permanent switch false, the next request unmarked and byte-identical, older-message, quoted, fenced, quoted-continuation and substring negatives, disabled-token and permanent-only cases, both inbound routes, config startup refusals) and the 053-a focused marking checks are actual and source-bound under the pinned Pandoc; final CI recorded independently. No future pass claim. |

### 18.18 Current revision (2.16, 2026-12-24)

| Field | Value |
| --- | --- |
| Accepted base | `39688b5a86e28fbe42d7d2877e0b760ef78bb2a3` |
| Prior architecture | 2.15, SHA-256 `c3b093b1affd64399fdc7343b8cff631f79cd0b512523c2f8043f84a49d2ac95` |
| Authority and class | Owner: corrected the two proven runtime blockers of the opt-in domain routes before further repair-policy improvements (order 054-a; provenance H: owner authorized all five proposed Trubar improvements, A: exact-span patching and bounded optional grammar/foreign routes per sections 9, 12 and 14, E: StopIteration reproduced on Neumann in the actual RepairEngine and independently in a two-edit synthetic reproducer, and the real per-word Hunspell spawn exceeded the shared 10-second scan budget on the controlled paragraph while the real list-mode prototype returned the same ordered candidates and dictionary verdicts). D0 reversible correction within the opt-in routes, shipped disabled. |
| Bounded change | Two runtime corrections in the existing opt-in routes. (1) Composed-result domain recheck (grammar AND foreign): the recheck hook now receives the record's IMMUTABLE identity alongside the exact rebased slice of the composed validation view, so the route dispatch keys off that identity and never re-searches records by coordinate, where the rebased bounds differ from the original bounds once an earlier length-changing edit is composed (the proven StopIteration under the actual RepairEngine with an earlier shrinking or expanding edit plus a later domain candidate); the exact-slice re-derivation, the failure boundaries and the rejection-with-group semantics are unchanged. (2) Foreign-route dictionary verdicts: the pure dictionary-KNOWN checks of one scan are batched into finite source-ordered chunks per dictionary in Hunspell list mode under the SAME one shared scan deadline, with a bounded temporary-file stdin and a bounded stdout reader enforcing the remaining deadline (an over-bound capture is a truncated verdict, never an unbounded buffer or a silent slice); the strict parse accepts only exact deduplicated input units validated against the current chunk; list mode accepts exit 0 only, so the real tool's missing-dictionary exit-1-with-empty-stdout is the tool failure, never an all-known verdict; a legal token unsafe for the line-based bulk protocol keeps the existing single-word analyze call under the same shared deadline; the Apertium hbs-slv translation, the spelling gate, the per-occurrence case adaptation, the option order, the four-option bound, the per-scan cache and every fail-closed boundary are unchanged. |
| Preserved | The runtime defaults (both routes shipped `false`), the selectors, the config keys and the startup validation; detection, selection, acceptance, budgets, envelopes and failure semantics outside the two corrections; the single-input analyze runner and the Apertium stage runner byte-semantics; the exact original edits and the cancellation/operational-error semantics; the pinned Pandoc 3.7.0.2; historical revision records 18.1-18.17, PLAN/CRITICAL and every unrelated default. |
| Projections and evidence | Compact architecture, distillation map, manifest and generated-file identities synchronized against the accepted base; the focused engine regressions for the shrinking and expanding preceding edits (intended exact applied edits, no exception) and the composed re-derivation veto (the rebased-slice refusal preserves the surviving edits and the immutable original), the focused foreign suite for the strict bulk protocol (corrupted, partial, over-bound and missing-dictionary output, per-surface case adaptation, joiner fallback, bulk-versus-legacy parity with fewer dictionary subprocesses), the re-scripted shared-deadline budget tests, and the real-tool evidence under the qualified local Hunspell/Apertium (transport, a short Croatian conversion, verdict and candidate parity, fewer subprocess calls, and an isolated medium-length scan under the existing 10-second deadline) are actual and source-bound; final CI recorded independently. No future pass claim. |

### 18.19 Current revision (2.17, 2026-12-24)

| Field | Value |
| --- | --- |
| Accepted base | `2cafbc49e54e3f20a39bf685c41299a796be9b15` |
| Prior architecture | 2.16, SHA-256 `96ca2129c1b6abdcb37fa86a8e904040f79c44052b3d186c1316ac783f8500f0` |
| Authority and class | Owner: the five authorized Trubar improvements (order 055-a; provenance H: owner authorized the Trubar improvements, A: exact-span protected repair and isolated bounded review per sections 8, 9 and 11, E: the private probe parsed 5,593,845 input rows into 4,220,226 canonical keys with explicit development-set coverage loss from full counts alone, controlled Titan 2 results deleted a phrase head and altered valid spelling, and actual local Slovene dictionary comparisons support a narrow known-word spelling gate). D0 reversible in-scope change with exact original span and safe abstention. |
| Bounded change | (1) The operator prepare path gains an explicit finite unigram profile selection (the shipped default legacy build byte-identical to the pre-055-a CLI, meta and counts): the full profile ingests the complete lowercase-forms member of the SAME pinned archive under distinct finite member and row caps, strict CRLF, the pinned header/marker, explicit Unicode casefold keys, finite normalized SQLite INTEGER counts with clean overflow refusal, recorded provenance, atomic publication (unique operator-owned sibling temporary verified for count sanity, integrity and integer typeof before an atomic rename), output-symlink refusal including dangling, and self-source output refusal by path or inode; old indexes open and read unchanged (§8). (2) A fixed proposal-topology guard, independent of post_llm_verification, requires a replacement appropriate to the exact proved agreement target — the COLESLAW agreement phrase keeps its proved noun byte-identical, its two-token count and its membership in the pair's attested options, and the grammar route keeps its exact token count — refusing a fragment (for example a bare adjective) with the fixed content-free proposal-topology-rejected label while a validated full phrase or exact scoped modifier fix stays eligible, neighboring unrelated accepted edits remain, and no length-changing lexical repair outside the agreement routes is prohibited (§11). (3) A fixed single-word lexical gate refuses an accepted ordinary single-word replacement of an attested Slovenian-known word that is proven neither by a positively attested same-lemma form nor by exact comparable context evidence, with the fixed content-free proposal-evidence-unproven label; every other candidate shape is out of scope and absent evidence is never an implicit veto (§11). (4) Under a schema-v2 index, a single-word COLESLAW modifier with exact one open single-space adjacency to an unambiguous one-reading head noun prefers up to four positively attested compatible same-lemma inflections before its close-spelling list, with the head's reading recorded as provenance and abstention on ambiguity, already-compatible source, v1 index or a two-word target with only word/phrase options (§9). |
| Preserved | The legacy build CLI output, meta and counts byte-identical; every structural acceptance guard, both verification modes and their labels, the review budgets, envelopes and failure semantics; the GaMS wire shape and all authorization/timeout invariants; the n-gram member identity and the censoring policy; the shipped opt-in defaults; the pinned Pandoc 3.7.0.2; historical revision records 18.1–18.18, PLAN/CRITICAL and every unrelated default. |
| Projections and evidence | Compact architecture, distillation map, manifest and generated-file identities synchronized against the accepted base; the focused importer suite (synthetic pinned-identity archives, legacy parity, full casefold keys, invalid-row matrix, atomicity, dangling symlink, self-source and overflow fail-clean), the COLESLAW detection and real-listener integration suites including the bare-adjective fragment regression, and the concept/runtime-corpus suites are actual and source-bound under the pinned Pandoc; the actual full source build on the operator-owned private path (4,220,226 distinct unigrams, 5,593,845 rows, integrity ok, zero non-integer counts, SHA-256 matching the private probe index) is independently qualified. final CI recorded independently. No future pass claim. |

### 18.20 Current revision (2.18, 2026-12-24)

| Field | Value |
| --- | --- |
| Accepted base | `25cc61ec8e3ab22e3bd1128c9a03b1ed465d27bd` |
| Prior architecture | 2.17, SHA-256 `2f7a01f704fca4bc8625ea98d9d36a685893f3723ee04c2a4205040ba88dac78` |
| Authority and class | Owner: review linked grammatical corrections sequentially (order 056-a; provenance H: owner authorized the Trubar improvements, A: exact-span protected repair and isolated bounded review per sections 9, 10 and 12, E: in isolated GaMS calls the full phrase was dropped or kept, whereas sequentially correcting two single modifiers in the updated context gave the correct phrase, and the published v2 COLESLAW positively supports both modifiers for the same anchored noun). D0 reversible in-scope change with exact original span and safe abstention. |
| Bounded change | (1) A pure, bounded two-modifier fixed-noun group proof in the grammar module (`derive_modifier_group` / `modifier_options`, §9): derived only from an already-eligible adjacent modifier-noun agreement alarm by reusing the EXISTING COLESLAW phrase evidence (the established supported-set proof with its compatible-agreement and material-ambiguity vetoes and repeated-attestation floor, retaining only alternatives with the identical noun surface), with proved exact open single-space contiguity, eligible lowercase units, a direct protected-overlap rejection over the whole proven region, and exact original token slices (offsets never obtained by searching for repeated text); the preserved noun is never edited, each member records its token and proved options, every unproved fact retains the established ordinary route, and the existing GrammarLookupError fail-closed boundary applies. (2) On the GaMS path a proven group is ONE work item reviewed sequentially: one exact original member at a time in source order over the existing single-target wire shape, pred/za and options re-derived from the actual updated local view before each send, only approved same-lemma options applied, group-locally held accepted edits re-proved against the shared anchored noun, the protected intervals and each original slice before exact original-coordinate edits enter the final composition, and no re-rendered or regenerated text. (3) The group's full potential calls are reserved against the existing length-scaled allowance at admission; independent groups run through the existing per-process concurrency slots, no second group call starts before its first proposal outcome is known, the frontier and exact-span output are deterministic, cancellation never starts more work, technical failure keeps the existing fail-closed semantics, and the review/usage records reflect actual attempts including partial refusal and rejected groups. (4) Focused synthetic regressions: the helper proof suite, the actual-engine sequential group (length-expanding first edit observed by the later call, exact final offsets, noun preserved), early keep, invalid second proposal, cancellation before second dispatch, interacting and disjoint groups, missing or ambiguous evidence, protected gaps and a too-small budget, under the pinned Pandoc. |
| Preserved | The ordinary batch route in place and every ordinary candidate's wire shape; all acceptance guards, composed rechecks, review budgets, envelopes and failure semantics; the shipped opt-in defaults (the grammar setting stays disabled until release qualification); the pinned Pandoc 3.7.0.2; historical revision records 18.1–18.19, PLAN/CRITICAL and every unrelated default. |
| Projections and evidence | Compact architecture, distillation map, manifest and generated-file identities synchronized against the accepted base; the focused helper-proof suite, the focused actual-engine sequential-group regressions and the one normal HTTP end-to-end regression are actual and source-bound under the pinned Pandoc with controlled local reviewer responses; the added workload and elapsed cost are benchmarked at the same capped concurrency. final CI recorded independently. No future pass claim. |
