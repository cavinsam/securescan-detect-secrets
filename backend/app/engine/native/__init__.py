"""Native secret detection engine."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Match:
    value: str
    secret_type: str
    rule_key: str
    category: str
    line_start: int
    confidence: float


RULES = (
    (
        "aws-access-key-id",
        "AWS Access Key ID",
        "api_key_secret",
        re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
        0.96,
    ),
    (
        "github-pat",
        "GitHub Personal Access Token",
        "authentication",
        re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{36,255}\b"),
        0.94,
    ),
    (
        "private-key",
        "Private Key",
        "private_key",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
        0.99,
    ),
)


def scan_text(text: str) -> list[Match]:
    matches: list[Match] = []
    for rule_key, secret_type, category, pattern, confidence in RULES:
        for match in pattern.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            matches.append(Match(match.group(0), secret_type, rule_key, category, line, confidence))
    return matches
