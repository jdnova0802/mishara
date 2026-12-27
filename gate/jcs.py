"""RFC 8785 JSON Canonicalization Scheme (JCS).

Used for Stripe payload hash and policy-state hash before Ed25519.
Receipt body hashing stays sort_keys JSON unless a later pass migrates it.
"""
from __future__ import annotations

import math
import re
from typing import Any

SPEC = "RFC8785"

_CTRL = re.compile(r"[\x00-\x1f]")


def dumps(obj: Any) -> str:
    return _serialize(obj)


def _string(s: str) -> str:
    out = ['"']
    for ch in s:
        o = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\r":
            out.append("\\r")
        elif o < 0x20:
            out.append(f"\\u{o:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _es6_number(n: float) -> str:
    if n != n or math.isinf(n):
        raise ValueError("jcs_nonfinite")
    if n == 0:
        return "0"
    # ES6 NumberToString for integers in range.
    if n == int(n) and abs(n) < 1e21:
        return str(int(n))
    text = format(n, ".16g")
    if "e" in text or "E" in text:
        mant, exp = re.split(r"[eE]", text)
        sign = "-" if exp.startswith("-") else ""
        exp_n = int(exp.lstrip("+-"))
        return f"{mant}e{sign}{exp_n}"
    return text


def _serialize(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return _string(value)
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, float):
        return _es6_number(value)
    if isinstance(value, list):
        return "[" + ",".join(_serialize(x) for x in value) + "]"
    if isinstance(value, dict):
        keys = sorted((str(k) for k in value.keys()), key=lambda k: k.encode("utf-16be"))
        parts = [_string(k) + ":" + _serialize(value[k]) for k in keys]
        return "{" + ",".join(parts) + "}"
    raise TypeError(f"jcs_unsupported:{type(value).__name__}")
