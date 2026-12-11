# Cascade Forensics

An evidence-first local investigation tool for multi-agent execution traces. Cascade normalizes JSON and JSONL records, preserves event provenance, surfaces deterministic failure signals, and exports reports that link each signal to its source events — without requiring a commercial model API.

> **Early prototype:** The 14-mode MAST registry is present, but detection, propagation, integrations, and operational infrastructure are incomplete. Read [current limitations](docs/limitations.md) before relying on findings. The demonstration trace is synthetic; no accuracy or benchmark results are claimed.

![Cascade Forensics Workbench Overview](docs/screenshots/overview.png)

## Why Cascade Forensics

When a multi-agent workflow fails, errors often originate in one step (a tool call, handoff, or planning decision) and surface several steps later at verification or termination. Cascade Forensics helps engineers and researchers inspect execution traces locally by:

- **Normalizing traces with provenance:** Accepts JSON arrays, `{ "events": [...] }` objects, or JSONL streams into [canonical schema v1.0](schemas/trace-event.schema.json), retaining source event IDs and line numbers.
- **Surfacing deterministic failure leads:** Runs rule-based checks across the 14-mode MAST taxonomy plus contradiction detection (`C.1`), abstaining when no structural evidence matches.
- **Separating observation from inference:** Distinguishes declared dependency edges from inferred recipient candidates, and computes cascade reach only from explicit `metadata.cascade` annotations.
- **Redacting secrets by default:** Masks common credential patterns and credential-valued fields in generated reports and `cascade redact` exports.

## Workbench Showcase

### Evidence-Linked Investigation

Selecting any finding or graph node opens the **Evidence inspector**, displaying the exact source excerpts and line numbers (or full canonical event JSON) that triggered the signal.

![Evidence Inspector showing source excerpts for C.1](docs/screenshots/evidence-inspector.png)

### Trace Signals, Cascade Measurements, and Event Log

The lower workbench pairs D3 step-status timelines and Apache ECharts finding distributions with explicit cascade reach metrics and a filterable, virtualized event table.

![Trace signals over time, cascade measurements, and virtualized event table](docs/screenshots/analytics-and-events.png)

## Start Locally

Requires Python 3.12+, Node.js 20.9+, [uv](https://docs.astral.sh/uv/), and [pnpm](https://pnpm.io/).

```bash
make setup
make dev
```

The web workbench starts at <http://localhost:3000> and the local FastAPI analysis service at <http://127.0.0.1:8000>. On load, the workbench displays the synthetic `research-handoff-demo` trace; use **Import traces** to analyze local JSON or JSONL files. The browser sends traces only to the local analysis service. Do not expose the development services publicly.

### Full Stack (Docker Compose)

To run the local stack including PostgreSQL and the Rust trace API (`services/trace-api`), copy `.env.example` to `.env` and replace the local database password before starting:

```bash
cp .env.example .env
docker compose up --build
```

The Compose configuration binds published ports to localhost and uses a development-only database password. Set `POSTGRES_PASSWORD` before using Compose outside a disposable local environment.

## CLI

```bash
uv run cascade validate fixtures/failed-runs/research-handoff.jsonl
uv run cascade analyze fixtures/failed-runs/research-handoff.jsonl
uv run cascade analyze fixtures/failed-runs/research-handoff.jsonl --markdown --output report.md
uv run cascade taxonomy
uv run cascade graph fixtures/failed-runs/research-handoff.jsonl --format dot
uv run cascade redact fixtures/failed-runs/research-handoff.jsonl --output safe.jsonl
uv run cascade import integrations/langgraph/example-stream.json --adapter langgraph-stream-v2 --output canonical.jsonl
```

Example output from `uv run cascade analyze fixtures/failed-runs/research-handoff.jsonl --markdown`:

```markdown
# Cascade investigation: research-handoff-demo
Events: 6 · Agents: 5 · Findings: 3

## Findings
### C.1 Recorded value contradiction — supported
Explicitly linked events record different date-like values. Source value(s): 2026-11-14; additional downstream value(s): 2026-11-41.
Evidence:
- `line 1` / `e01`: {'query': 'release date Project Atlas'} {'results': ['Official page: release date 2026-11-14']}
- `line 2` / `e02`: Search result: official page says 2026-11-14 Atlas released 2026-11-41. Use this date in the summary.

### 3.2 No or incomplete verification — suspected
### 3.3 Incorrect verification — suspected
```

Exit codes: `0` for successful validation or analysis, `1` when validation finds malformed JSONL rows, and `2` when the input cannot be read or parsed. Analysis abstains when there are no deterministic findings.

## Trace Inputs

- **JSON:** Either an object with an `events` array or a top-level array of event objects.
- **JSONL:** One event object per line. Malformed JSONL rows are reported as diagnostics with line numbers.
- **Unknown event types:** Normalized to `unknown` while preserving the original type in metadata.
- **Schema:** Canonical events follow [schemas/trace-event.schema.json](schemas/trace-event.schema.json). The analyzer does not invent timestamps, token usage, costs, missing context, or confidence probabilities, and does not require private chain-of-thought.

## Architecture

- **`cascade/`** — Python package, CLI (`cascade`), deterministic rule engine, secret redactor, and FastAPI service (`cascade serve`).
- **`apps/web/`** — Next.js 16 / React 19 investigation workbench using React Flow, D3, Apache ECharts, and TanStack Table/Virtual.
- **`crates/` & `services/trace-api/`** — Rust workspace (`trace-schema`, `trace-store`, `cascade-cli`, and `trace-api` Axum service backed by PostgreSQL).
- **`integrations/`** — Framework stream adapters (e.g., LangGraph stream v2).

## Development & Testing

```bash
make test       # Python unit & CLI tests (or: uv run python -m unittest discover -s tests -v)
make test-web   # Build @cascade/web and run Playwright browser smoke test
pnpm lint       # ESLint check across the web workspace
pnpm build      # Next.js production build
```

## Documentation

- [Current limitations](docs/limitations.md) — Implemented boundaries and known gaps
- [Implementation status](docs/implementation-status.md) — Component-by-component status
- [CLI reference](docs/cli-reference.md) — Subcommands, flags, and exit codes
- [Classification engine](docs/classification-engine.md) — Deterministic signal rules and MAST mapping
- [Cascade metric semantics](docs/cascade-metrics.md) — Radius, blast radius, and reach definitions

## License & Custom Work

[![Hire me](https://img.shields.io/badge/Open%20to%20work-work%40withrana.com-brightgreen)](mailto:work@withrana.com) [![LinkedIn](https://img.shields.io/badge/LinkedIn-workwithrana-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/workwithrana)
[![Upwork](https://img.shields.io/badge/Upwork-Hire%20Me-14A800?style=flat&logo=upwork&logoColor=white)](https://www.upwork.com/freelancers/~01bbcf6edb91a8df5f)
[![Contra](https://img.shields.io/badge/Contra-Hire%20Me-000000?style=flat)](https://contra.com/ranajahanzaib/)

**License:** MIT, see [LICENSE](LICENSE). Free for personal, academic, and commercial use.

**Author:** Rana Jahanzaib

**Need this built for your stack?** Email me what you're working on: work@withrana.com
