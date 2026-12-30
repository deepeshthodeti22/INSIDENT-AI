"""Best-effort redaction. Unknown names and domain-specific PII need review."""
import re

PATTERNS = [
    (r'-----BEGIN [^-]*PRIVATE KEY-----[\s\S]*?-----END [^-]*PRIVATE KEY-----', '[REDACTED PRIVATE KEY]'),
    (r'(?i)\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/-]+=*', '[REDACTED AUTHORIZATION]'),
    (r'(?i)(\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|token|password|passwd|secret|authorization|cookie|client_secret)\b[\"\x27]?\s*[:=]\s*)(?:\"[^\"]*\"|\x27[^\x27]*\x27|[^\s,;}]+)', r'\1[REDACTED]'),
    (r'\b(?:sk-[A-Za-z0-9_-]{8,}|gh[pousr]_[A-Za-z0-9_]+|AKIA[A-Z0-9]{16}|eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+)\b', '[REDACTED TOKEN]'),
    (r'(?i)(https?://)[^\s/:@]+:[^\s/@]+@', r'\1[REDACTED]@'),
    (r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b', '[REDACTED EMAIL]'),
    (r'(?<![\w-])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]\d{3}[ .-]\d{4}(?!\d)', '[REDACTED PHONE]'),
    (r'(?<![\w-])\+?\d{10,15}(?![\w-])', '[REDACTED NUMBER]'),
    (r'(?i)(\b(?:full_name|first_name|last_name|address|ssn|date_of_birth|customer_name)\b[\"\x27]?\s*[:=]\s*)(?:\"[^\"]*\"|\x27[^\x27]*\x27|[^\n,;}]+)', r'\1[REDACTED PII]'),
    (r'(?i)([A-Z]:[\\/]Users[\\/])[^\\/\s]+', r'\1[REDACTED USER]'),
]


def redact(text: str) -> str:
    for pattern, replacement in PATTERNS:
        text = re.sub(pattern, replacement, text)
    return text


def redact_tree(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_tree(item) for item in value]
    if isinstance(value, dict):
        return {redact(str(key)): redact_tree(item) for key, item in value.items()}
    return value
