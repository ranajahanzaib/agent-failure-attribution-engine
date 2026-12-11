# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Local JSON and JSONL trace parsing, deterministic MAST signals, and evidence-linked JSON and Markdown reports.
- A localhost investigation UI, cascade measurements from explicit trace annotations, and a LangGraph v2 `updates` stream importer.
- Synthetic fixtures, a canonical trace schema, contributor guidance, and automated Python checks.

### Limitations

- Findings are narrow deterministic signals, not validated causal attributions or benchmark results. See [current limits](docs/limitations.md).
