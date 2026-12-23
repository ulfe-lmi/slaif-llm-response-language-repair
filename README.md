<div align="center">
  <a href="https://www.slaif.si">
    <img src="docs/assets/slaif-logo.svg" width="300" alt="SLAIF">
  </a>
</div>

# SLAIF LLM Response Language Repair

<div align="center">

**A proxy that checks and corrects LLM responses before they reach your application.**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

[**Quickstart** — first request in the shortest supported path](QUICKSTART.md) ·
[**Install** — full setup](INSTALL.md)

</div>

Works online with your existing LLM service to correct short passages while
preserving the rest of each answer. Currently configured for Slovenian.

Designed with smaller or highly quantized LLMs in mind, especially when working
in languages with less training data and tooling support.

**Your application → Repair proxy → LLM service**

**Your application ← Checked response ← Repair proxy**

This is experimental software that you install and run yourself. The proxy
listens on loopback by default and checks the completed answer
before delivering it when the response is eligible for repair. Other API traffic
passes through to your existing service. Its effectiveness at improving wording has not yet been
systematically measured.

## How it works

```mermaid
flowchart TD
    client["Client — Responses API and Chat Completions"]
    proxy["SLAIF proxy<br/>configurable listener"]
    admit["Admission + forwarding"]
    main["Main upstream Qwen"]
    gate["Repair eligibility + Pandoc protection<br/>completed answer, exact spans"]
    cpu["CPU detection<br/>bounded exact-coordinate targets"]
    review["Sequential isolated review batches<br/>fresh requests, strict JSON"]
    accept["Strict lexical acceptance"]
    out["Final response<br/>only approved spans changed"]

    client --> proxy --> admit --> main --> gate
    gate -->|eligible completed text| cpu
    gate -->|passthrough| out
    cpu -->|eligible targets| review --> accept
    cpu -->|no eligible target| out
    review -->|decline or fail| out
    accept -->|validated edit| out
    accept -->|no accepted edit| out
```

One proxy process owns each request end to end. Main generation and the optional
review for one answer are sequential, and the CPU side never loads a second large
model.

## Supported behavior and limits

- **Transparent forwarding** — tools, images, models/health routes, stored
  conversations and upstream errors pass through. Repair is limited to eligible
  completed text answers from stateless `POST /v1/responses` calls with
  `store: false` and to eligible single-choice Chat Completions answers (next
  bullet); declaring tools does not exclude a final text answer. Structured
  output and tool-call responses are preserved unchanged.
- **Chat Completions route** — `POST /v1/chat/completions` is the second repair
  route, sharing the same engine, reviewer slots and exact-span integrity. A
  buffered JSON answer is repaired only when it is exactly one completed
  assistant string choice finished `stop`, with no tool or legacy function
  calls and no offset annotations; an accepted edit replaces that one content
  field and adds the automatic details, other fields keep their values and
  text changes only at approved spans. A
  streamed answer keeps its wire order: reasoning-only frames are emitted as
  they arrive while the answer text is held until completion, then content,
  finish, usage and `[DONE]` are delivered in order; an accepted edit rewrites
  the first answer frame, and the details ride the finish frame's chunk object.
  Non-eligible or malformed answers are returned or streamed unchanged apart
  from the defined `logprobs` removal.
- **Listener** — default `127.0.0.1:18024`; set `CONCEPT_HOST` and `CONCEPT_PORT`
  to choose the bind address and port. `CONCEPT_HOST=0.0.0.0` accepts IPv4 network
  connections. See [proxy chaining](docs/PROXY-CHAINING.md) for the
  `18023 → 18021` configuration and streaming behavior.
- **No repair probabilities** — defined `logprobs` metadata is removed from
  every recognized Responses body and chat choice, eligible or not, even when
  no correction is made: the defined Responses token-probability locations and
  the choice-level Chat locations in every parsed chat body or SSE frame.
  Same-named fields at the top level or inside `delta` / `message` are
  unrelated user metadata and are preserved.
- **Exact, conservative edits** — only approved original-coordinate spans change;
  protected material, formatting and every other code point are preserved.
- **Configurable review policy** — the optional review phase reads one TOML
  file at startup (the shipped `concept-verification/repair-proxy.toml` by
  default): how many review calls a longer answer may make, the batch bounds
  and the reviewer thinking effort (default `low`) are operator settings.
  Longer eligible answers can get more spans corrected. Corpus verification
  is off by default. Set `post_llm_verification = true` to require corpus
  evidence for each proposed correction. See
  [INSTALL.md — Review policy configuration](INSTALL.md#review-policy-configuration).
- **Automatic repair details** — every supported completed plain-answer
  response also carries one `llm_language_repair` field: the JSON root on the
  JSON routes, the terminal `response.completed` response on Responses
  streams and the finish frame's chunk object on a chat stream — in each case
  the exact original final answer and the final applied edits in Unicode
  code-point coordinates (original and delivered). No request header, startup
  setting or opt-in; the legacy `X-LLM-Language-Repair-Details` header is
  ignored and never forwarded upstream. See
  [INSTALL.md — Original answer and applied-edit details](INSTALL.md#original-answer-and-applied-edit-details).
- **Optional display marking** — `mark_spans = true` under the optional
  `[display]` table puts standard Markdown emphasis directly in the
  delivered assistant answer (italic for detected spans without an accepted
  correction, bold for accepted corrections, bold italic on overlap) so a
  stock Markdown renderer shows the repair activity; off by default, never a
  linguistic edit, and marked responses carry the explicit
  `coordinate_basis: "pre_format_delivered"` metadata. A separate
  `allow_markdown_runtime` switch (default off) lets one exact single-line
  token in the latest user message of a request strip itself before
  forwarding and enable the display for that request alone. See
  [INSTALL.md — Optional display marking of repaired spans](INSTALL.md#optional-display-marking-of-repaired-spans).
- **Fail-closed** — a missing or incompatible index, or a technical failure
  of the optional repair after safe completion, returns the completed original;
  truncated transport remains a transport failure. Ineligible or error
  envelopes keep their status and error semantics, with defined logprobs
  removed where recognized; malformed bodies pass through byte-identical.
- **Mandatory pinned Pandoc 3.7.0.2** for structural original-span protection.
- **External statistics** — real unigram/bigram/trigram counts (CC BY-SA 4.0) are
  not bundled in the repository; the installation fetches them into an external
  read-only index location (INSTALL.md), and the code's Apache-2.0 licence does
  not relicense them.
- **No separate human evaluation dataset**; linguistic benefit is unmeasured.

## Documentation

| Topic | Document |
| --- | --- |
| Architecture and the current runtime | [ARCHITECTURE.md](ARCHITECTURE.md) |
| First request (quickstart) | [QUICKSTART.md](QUICKSTART.md) |
| Full installation | [INSTALL.md](INSTALL.md) |
| Transparent forwarding and proxy chains | [PROXY-CHAINING.md](docs/PROXY-CHAINING.md) |
| Security model | [SECURITY.md](SECURITY.md) |
| Testing and verification strategy | [TESTING.md](TESTING.md) |
| Topic index and navigation | [docs/README.md](docs/README.md) |
| Development history and evidence | [docs/HISTORY.md](docs/HISTORY.md) |
| Product agreement (protected) | [PLAN.md](PLAN.md) |

## License and attribution

The code is released under the [Apache License 2.0](LICENSE). The linguistic
statistics it queries are a separate [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
publication, not bundled in the repository (the installation fetches it into an
external index location; see INSTALL.md) and not relicensed by the code. SLAIF
artwork is reused from the SLAIF project.

## Project and support

- Project website: [slaif.si](https://www.slaif.si)
- Questions and bug reports: [GitHub issues](https://github.com/ulfe-lmi/slaif-llm-response-language-repair/issues)
- Security guidance: [SECURITY.md](SECURITY.md)

Maintainers: Janez Perš and Jon Muhovič, Laboratory for Machine Intelligence,
Faculty of Electrical Engineering, University of Ljubljana.

## Acknowledgements

We acknowledge support from the EC/EuroHPC JU and the Slovenian Ministry of
Higher Education, Science and Innovation through SLAIF (grant 101254461).
