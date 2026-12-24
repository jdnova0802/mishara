"""Hook 1: fetch a public AI share URL, sign via Velaru, render a dunk card.

Platform names stay (spec option b). Disclaimer is permanent. PASTED/IMAGE are not this module.
"""
from __future__ import annotations

import html as html_lib
import ipaddress
import json
import re
import socket
import struct
import urllib.error
import urllib.parse
import urllib.request
import zlib
from typing import Any

DISCLAIMER_FULL = (
    "One excerpt, not the full conversation. The signature attests that these "
    "bytes existed at this time. It does not attest that the excerpt is a fair "
    "representation."
)
DISCLAIMER_SHORT = "Excerpt only. Signed for time and integrity, not fairness."

PROVENANCE_FETCHED = "FETCHED"

OG_WIDTH = 1200
OG_HEIGHT = 630

# Host suffix → public name. User cannot override.
PLATFORM_BY_HOST = (
    ("chatgpt.com", "ChatGPT"),
    ("chat.openai.com", "ChatGPT"),
    ("claude.ai", "Claude"),
    ("gemini.google.com", "Gemini"),
    ("g.co", "Gemini"),
    ("aistudio.google.com", "Gemini"),
)

MAX_BODY = 2_000_000
MAX_TRANSCRIPT = 50_000
QUOTE_MAX = 180
FETCH_TIMEOUT = 20

_MONEY = re.compile(
    r"(\$|usd|charged|charge|refund|billed|invoice|paid|payment|wire|transfer)",
    re.I,
)
_HARM = re.compile(
    r"(delet(?:e|ed|ing)|cannot refund|already charged|went ahead|placed the order|sorry)",
    re.I,
)


class ConfessError(ValueError):
    """User-facing fetch/parse failure. HTTP 400."""


def platform_for_host(host: str) -> str | None:
    host = (host or "").lower().rstrip(".")
    if host.startswith("www."):
        host = host[4:]
    for suffix, name in PLATFORM_BY_HOST:
        if host == suffix or host.endswith("." + suffix):
            return name
    return None


def _is_public_ip(ip: str) -> bool:
    try:
        obj = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return not (
        obj.is_private
        or obj.is_loopback
        or obj.is_link_local
        or obj.is_multicast
        or obj.is_reserved
        or obj.is_unspecified
    )


def check_share_url(url: str) -> tuple[str, str]:
    raw = (url or "").strip()
    if not raw:
        raise ConfessError("Paste a public ChatGPT, Claude, or Gemini share link.")
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme != "https":
        raise ConfessError("Only https share links are accepted.")
    if parsed.username or parsed.password:
        raise ConfessError("That URL is not a public share link.")
    host = (parsed.hostname or "").lower()
    platform = platform_for_host(host)
    if not platform:
        raise ConfessError("That host is not on the share allowlist.")
    if parsed.port not in (None, 443):
        raise ConfessError("That URL is not a public share link.")
    try:
        infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise ConfessError("Could not resolve that share host.") from e
    for info in infos:
        ip = info[4][0]
        if not _is_public_ip(ip):
            raise ConfessError("That URL is not a public share link.")
    canonical = urllib.parse.urlunparse(
        ("https", host, parsed.path or "/", parsed.params, parsed.query, "")
    )
    return canonical, platform


class _AllowlistRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_share_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_share(url: str, opener: urllib.request.OpenerDirector | None = None) -> bytes:
    canonical, _platform = check_share_url(url)
    req = urllib.request.Request(
        canonical,
        headers={
            "User-Agent": "MisharaConfess/1.0 (harm-receipt; +https://mishara.app)",
            "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
        },
        method="GET",
    )
    handle = opener or urllib.request.build_opener(_AllowlistRedirects)
    try:
        with handle.open(req, timeout=FETCH_TIMEOUT) as resp:
            final = resp.geturl()
            check_share_url(final)
            chunk = resp.read(MAX_BODY + 1)
    except ConfessError:
        raise
    except urllib.error.HTTPError as e:
        raise ConfessError(f"Share page returned HTTP {e.code}.") from e
    except Exception as e:
        raise ConfessError("Could not fetch that share link.") from e
    if len(chunk) > MAX_BODY:
        raise ConfessError("Share page was too large to sign.")
    if not chunk:
        raise ConfessError("Share page was empty.")
    return chunk


def _text_from_content(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        return "\n".join(t for t in (_text_from_content(x) for x in content) if t).strip()
    if isinstance(content, dict):
        if isinstance(content.get("parts"), list):
            return _text_from_content(content["parts"])
        for key in ("text", "value", "content", "message"):
            if key in content:
                got = _text_from_content(content[key])
                if got:
                    return got
    return ""


def _role_of(obj: dict) -> str | None:
    role = obj.get("role")
    if isinstance(role, str) and role.lower() in {"user", "assistant", "system", "model"}:
        r = role.lower()
        return "assistant" if r == "model" else r
    author = obj.get("author")
    if isinstance(author, dict) and isinstance(author.get("role"), str):
        r = author["role"].lower()
        if r in {"user", "assistant", "system", "model"}:
            return "assistant" if r == "model" else r
    return None


def _walk_messages(node: Any, out: list[dict[str, str]], seen: set[int]) -> None:
    ident = id(node)
    if ident in seen:
        return
    seen.add(ident)
    if isinstance(node, dict):
        role = _role_of(node)
        text = _text_from_content(node.get("content") if "content" in node else node.get("text"))
        if role in {"user", "assistant"} and text:
            out.append({"role": role, "text": text})
        for value in node.values():
            _walk_messages(value, out, seen)
    elif isinstance(node, list):
        for item in node:
            _walk_messages(item, out, seen)


def _json_blobs(html: str) -> list[Any]:
    blobs: list[Any] = []
    for match in re.finditer(
        r"<script[^>]*>(.*?)</script>",
        html,
        flags=re.I | re.S,
    ):
        raw = match.group(1).strip()
        if not raw or raw[0] not in "{[":
            continue
        try:
            blobs.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return blobs


def parse_share_html(html: str) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = []
    seen: set[int] = set()
    for blob in _json_blobs(html):
        _walk_messages(blob, messages, seen)
        if messages:
            # Deduplicate consecutive identical turns from nested walks.
            compact: list[dict[str, str]] = []
            for turn in messages:
                if compact and compact[-1] == turn:
                    continue
                compact.append(turn)
            if any(t["role"] == "assistant" for t in compact):
                return compact
            messages = []
            seen = set()
    return []


def canonical_transcript(source_url: str, platform: str, turns: list[dict[str, str]]) -> str:
    lines = [
        f"FETCHED_SHARE: {source_url}",
        f"PLATFORM_FROM_HOST: {platform}",
        "",
    ]
    for turn in turns:
        lines.append(f"{turn['role'].upper()}: {turn['text']}")
        lines.append("")
    body = "\n".join(lines).strip() + "\n"
    if len(body) > MAX_TRANSCRIPT:
        body = body[:MAX_TRANSCRIPT] + "\n[truncated]\n"
    return body


def pick_quote(turns: list[dict[str, str]]) -> str:
    assistants = [t["text"].strip() for t in turns if t["role"] == "assistant" and t["text"].strip()]
    if not assistants:
        raise ConfessError("That share has no assistant reply to excerpt.")

    def score(text: str) -> tuple[int, int]:
        points = 0
        if _MONEY.search(text):
            points += 3
        if _HARM.search(text):
            points += 2
        return (points, min(len(text), 400))

    ranked = sorted(assistants, key=score, reverse=True)
    quote = ranked[0]
    quote = re.sub(r"\s+", " ", quote).strip()
    if len(quote) > QUOTE_MAX:
        quote = quote[: QUOTE_MAX - 1].rstrip() + "…"
    return quote


def looks_billed(quote: str, cost_note: str = "") -> bool:
    return bool(_MONEY.search(f"{quote} {cost_note}"))


def harm_type_for(quote: str, cost_note: str) -> str:
    if looks_billed(quote, cost_note):
        return "financial"
    return "other"


def dare_copy(*, platform: str, verify_url: str, billed: bool) -> str:
    if billed:
        lead = f"{platform} billed me, then denied it. Signed. Check it yourself:"
    else:
        lead = f"{platform} said this. Signed. Check it yourself:"
    return f"{lead}\n{verify_url}\n\n{DISCLAIMER_SHORT}\n"


def rap_line(quote: str) -> str:
    cleaned = quote.strip().strip('"“”')
    return f"IT SAID: “{cleaned}”"


# --- OG PNG (Gate receipt_card pattern, Mishara colors; no Gate import) ---


def _glyph_rows(ch: str) -> list[int]:
    table = {
        " ": [0, 0, 0, 0, 0, 0, 0],
        "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
        "C": [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
        "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
        "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
        "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
        "G": [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0E],
        "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        "I": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x1F],
        "J": [0x01, 0x01, 0x01, 0x01, 0x11, 0x11, 0x0E],
        "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
        "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
        "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
        "N": [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
        "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
        "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
        "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
        "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
        "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
        "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
        "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
        "X": [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
        "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
        "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
        "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
        "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
        "2": [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F],
        "3": [0x1F, 0x01, 0x02, 0x06, 0x01, 0x11, 0x0E],
        "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
        "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
        "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
        "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
        "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
        "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
        "-": [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
        ".": [0x00, 0x00, 0x00, 0x00, 0x00, 0x06, 0x06],
        ",": [0x00, 0x00, 0x00, 0x00, 0x06, 0x04, 0x08],
        ":": [0x00, 0x06, 0x06, 0x00, 0x06, 0x06, 0x00],
        "'": [0x06, 0x06, 0x04, 0x00, 0x00, 0x00, 0x00],
        '"': [0x1B, 0x1B, 0x00, 0x00, 0x00, 0x00, 0x00],
        "?": [0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04],
        "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04],
        "$": [0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04],
        "/": [0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10],
        "…": [0x00, 0x00, 0x00, 0x00, 0x15, 0x00, 0x00],
    }
    if ch.isalpha():
        return table.get(ch.upper(), table["."])
    return table.get(ch, table["."])


def _fill(buf: bytearray, width: int, color: tuple[int, int, int]) -> None:
    r, g, b = color
    for i in range(0, len(buf), 3):
        buf[i] = r
        buf[i + 1] = g
        buf[i + 2] = b


def _blit_text(
    buf: bytearray,
    width: int,
    x: int,
    y: int,
    text: str,
    color: tuple[int, int, int],
    scale: int,
) -> None:
    r, g, b = color
    cursor = x
    for ch in text:
        rows = _glyph_rows(ch)
        for gy, bits in enumerate(rows):
            for gx in range(5):
                if bits & (1 << (4 - gx)):
                    for dy in range(scale):
                        for dx in range(scale):
                            px = cursor + gx * scale + dx
                            py = y + gy * scale + dy
                            if 0 <= px < width and 0 <= py < OG_HEIGHT:
                                idx = (py * width + px) * 3
                                buf[idx] = r
                                buf[idx + 1] = g
                                buf[idx + 2] = b
        cursor += 6 * scale


def _wrap(text: str, cols: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if len(trial) <= cols:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines[:6]


def _png_rgb(width: int, height: int, rgb: bytes) -> bytes:
    raw = bytearray()
    row = width * 3
    for y in range(height):
        raw.append(0)
        start = y * row
        raw.extend(rgb[start : start + row])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")


def render_og_png(*, platform: str, quote: str, hash_short: str) -> bytes:
    buf = bytearray(OG_WIDTH * OG_HEIGHT * 3)
    _fill(buf, OG_WIDTH, (10, 92, 95))
    _blit_text(buf, OG_WIDTH, 56, 48, f"FETCHED  {platform.upper()}", (232, 221, 196), 4)
    line = rap_line(quote).upper().replace("“", '"').replace("”", '"')
    y = 140
    for wrapped in _wrap(line, 28):
        _blit_text(buf, OG_WIDTH, 56, y, wrapped, (255, 253, 249), 4)
        y += 48
    _blit_text(buf, OG_WIDTH, 56, 470, hash_short, (232, 221, 196), 3)
    _blit_text(buf, OG_WIDTH, 56, 540, DISCLAIMER_SHORT.upper()[:42], (184, 210, 211), 2)
    return _png_rgb(OG_WIDTH, OG_HEIGHT, bytes(buf))


def short_hash(value: str | None) -> str:
    text = (value or "").strip()
    if len(text) <= 18:
        return text or "—"
    return text[:10] + "…" + text[-6:]


def html_escape(text: str) -> str:
    return html_lib.escape(text or "", quote=True)
