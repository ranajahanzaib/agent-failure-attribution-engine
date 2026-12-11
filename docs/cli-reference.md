# CLI reference

Run commands with `uv run cascade <command>`.

| Command                      | Purpose                                                                                              |
| ---------------------------- | ---------------------------------------------------------------------------------------------------- |
| `validate TRACE`             | Parse JSON or JSONL and report malformed rows. Exit 1 on JSONL row errors, 2 on fatal input errors.  |
| `analyze TRACE`              | Print a redacted JSON report. `--markdown` selects Markdown; `--output FILE` writes a file.          |
| `report TRACE`               | Write a redacted JSON or Markdown report with `--format` and optional `--output`.                    |
| `inspect TRACE --step N`     | Show normalized events and findings linked to the recorded step.                                     |
| `graph TRACE`                | Write Graphviz DOT for declared dependencies. `--include-inferred` adds dashed recipient candidates. |
| `compare TRACE_A TRACE_B`    | Compare observed summary counts; this is not a controlled topology experiment.                       |
| `redact TRACE --output FILE` | Write normalized JSONL with common credentials masked. Refuses malformed input.                      |
| `taxonomy`                   | Print the 14-entry MAST registry.                                                                    |
| `serve`                      | Start the local UI on the first available port in 3000–3099.                                         |

The CLI invokes the same Python analysis functions as the local API. JSONL provenance line numbers are retained. `cascade import run.json --adapter langgraph-stream-v2 -o canonical.jsonl` converts a JSON array of LangGraph v2 stream chunks, or an object with `traceId` and `chunks`, into canonical JSONL. It currently supports the documented `updates` mode; unsupported chunks are retained as `unknown` events and cause exit status 1. Redaction covers common credential patterns and secret-valued field names; it is not a full personal-data scanner. HTML/PDF reports and benchmark commands are not implemented.
