## Contributing

Bug reports, documentation improvements, and code contributions are welcome. For security concerns, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

### Set up the project

```bash
git clone https://github.com/ranajahanzaib/agent-failure-attribution-engine.git
cd agent-failure-attribution-engine
uv sync
```

Create a branch for your change, then run the checks before opening a pull request:

```bash
git switch -c descriptive-branch-name
make test
```

Include tests for behavior changes, keep trace examples synthetic or scrubbed of private data, and describe known limitations in the pull request. Use clear commit messages and link related issues when applicable.

To report a bug or propose a feature, use the repository's issue templates. Include reproduction steps and environment details, but do not include credentials, private traces, or personal data.
