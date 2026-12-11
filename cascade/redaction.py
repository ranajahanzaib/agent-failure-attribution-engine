"""Default report redaction for common credentials found in untrusted traces."""
from __future__ import annotations

import re
from typing import Any

_SECRET_KEYS = re.compile(r"(?:api[_-]?key|access[_-]?token|refresh[_-]?token|token|secret|password|passwd|credential|private[_-]?key)$", re.I)
_PATTERNS = [
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----.*?-----END (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", re.S), "[REDACTED PRIVATE KEY]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]+=*"), "Bearer [REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED AWS KEY]"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{16,}|sk-(?:proj-)?[A-Za-z0-9_-]{20,})\b"), "[REDACTED TOKEN]"),
    (re.compile(r"(?i)['\"]?\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password|passwd|secret)\b['\"]?\s*[:=]\s*['\"]?[^\s,;\"']{8,}"), "[REDACTED CREDENTIAL]"),
]

def redact_text(value: str) -> str:
    result=value
    for pattern,replacement in _PATTERNS:
        result=pattern.sub(replacement,result)
    return result

def redact_value(value: Any, key: str | None = None) -> Any:
    if key is not None and _SECRET_KEYS.search(key):
        return "[REDACTED]"
    if isinstance(value,str):
        return redact_text(value)
    if isinstance(value,dict):
        return {str(k):redact_value(v,str(k)) for k,v in value.items()}
    if isinstance(value,list):
        return [redact_value(v) for v in value]
    if isinstance(value,tuple):
        return [redact_value(v) for v in value]
    return value
