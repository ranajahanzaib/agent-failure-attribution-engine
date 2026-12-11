# Security policy

Report vulnerabilities through GitHub's private Security Advisories rather than public issues.

Cascade traces can contain credentials, personal data, or proprietary prompts. The current development service binds to `127.0.0.1`, accepts uploads up to 25 MiB each and 20 files per request, parses them in temporary files, and removes those files after the request. It has no authentication, workspace separation, rate limiting, durable deletion controls, or complete secret/PII scanner. Do not expose it to a network or use it as a production service.

Reports redact common credential formats and values in credential-named fields. Redaction is best effort and does not guarantee that every secret or personal identifier is removed. Review any output before sharing it.
