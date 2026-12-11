# Security policy

Cascade traces can contain credentials, personal data, or proprietary prompts. The local development service binds to `127.0.0.1`, accepts uploads up to 25 MiB each and 20 files per request, parses them in temporary files, and removes those files after the request. It has no authentication, workspace separation, rate limiting, durable deletion controls, or complete secret or personal-data scanner. Do not expose it to a network or use it as a production service.

Reports redact common credential formats and values in credential-named fields. Redaction is best effort and cannot guarantee that every secret or personal identifier is removed. Review output before sharing it.

## Reporting a vulnerability

Please do not report vulnerabilities through public issues. Use [GitHub private vulnerability reporting](https://github.com/ranajahanzaib/agent-failure-attribution-engine/security/advisories/new) and include a description, reproduction steps, and potential impact. Do not attach real traces unless they have been reviewed and scrubbed.
