"""Minimum-Bug Quality Gate: Python AST safety scan, syntax check, and secret-leak detector."""

from __future__ import annotations

import ast
import re
from typing import Any

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("Google/Gemini API Key", re.compile(r"AIza[0-9A-Za-z\-_]{32,}")),
    ("OpenAI-style Secret Key", re.compile(r"sk-[A-Za-z0-9\-_]{24,}")),
    ("GitHub Token", re.compile(r"gh[pousr]_[A-Za-z0-9]{24,}")),
    ("AWS Access Key", re.compile(r"AKIA[0-9A-Z]{16}")),
]

_DANGEROUS_CALLS = {
    "eval": "Avoid eval() — use ast.literal_eval() or an AST allow-list evaluator.",
    "exec": "Avoid exec() — dynamic code execution introduces RCE risks.",
    "pickle.loads": "Avoid pickle.loads() on untrusted bytes — use JSON/Parquet instead.",
    "pickle.load": "Avoid pickle.load() on untrusted files — use JSON/Parquet instead.",
}


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
        return f"{node.func.value.id}.{node.func.attr}"
    return ""


def audit_python_code(code: str, filename: str = "snippet.py") -> dict[str, Any]:
    """Audit Python source code for syntax errors, risky calls, and leaked secret patterns."""
    findings: list[dict[str, Any]] = []

    for label, pattern in _SECRET_PATTERNS:
        for match in pattern.finditer(code):
            line_no = code.count("\n", 0, match.start()) + 1
            findings.append(
                {
                    "severity": "critical",
                    "rule": "secret-leak",
                    "line": line_no,
                    "message": f"Possible hardcoded {label} detected. Move it to an env var / .env.",
                }
            )

    try:
        tree = ast.parse(code, filename=filename)
    except SyntaxError as exc:
        findings.append(
            {
                "severity": "critical",
                "rule": "syntax-error",
                "line": exc.lineno or 1,
                "message": f"SyntaxError: {exc.msg}",
            }
        )
        return {"filename": filename, "passed": False, "score": 0, "findings": findings}

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _call_name(node)
            if name in _DANGEROUS_CALLS:
                findings.append(
                    {
                        "severity": "high",
                        "rule": f"unsafe-{name.replace('.', '-')}",
                        "line": getattr(node, "lineno", 1),
                        "message": _DANGEROUS_CALLS[name],
                    }
                )
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    findings.append(
                        {
                            "severity": "high",
                            "rule": "subprocess-shell-true",
                            "line": getattr(node, "lineno", 1),
                            "message": "Avoid shell=True — pass an argument list instead to prevent command injection.",
                        }
                    )
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(
                {
                    "severity": "medium",
                    "rule": "bare-except",
                    "line": getattr(node, "lineno", 1),
                    "message": "Avoid bare except: — catch specific exception types instead.",
                }
            )

    penalty = sum(
        35 if f["severity"] == "critical" else 20 if f["severity"] == "high" else 8
        for f in findings
    )
    score = max(0, 100 - penalty)
    has_blocking = any(f["severity"] in {"critical", "high"} for f in findings)
    return {
        "filename": filename,
        "passed": not has_blocking,
        "score": score,
        "findings": findings,
    }
