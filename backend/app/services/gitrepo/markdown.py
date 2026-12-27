"""Markdown helpers: YAML front matter, slugs, excerpts, table cells."""

from __future__ import annotations

import re
import secrets
import unicodedata
from typing import Any

import yaml

MAX_FRONT_MATTER = 16 * 1024
_FRONT = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.S)


def split_front_matter(text: str) -> tuple[dict[str, Any], str]:
    match = _FRONT.match(text)
    if not match or len(match.group(1)) > MAX_FRONT_MATTER:
        return {}, text
    try:
        data = yaml.safe_load(match.group(1))  # safe_load: no object construction
    except yaml.YAMLError:
        return {}, text
    return (data if isinstance(data, dict) else {}), text[match.end() :].lstrip("\r\n")


def join_front_matter(meta: dict[str, Any], body: str) -> str:
    clean = {k: v for k, v in meta.items() if v not in (None, "", [])}
    if not clean:
        return body
    head = yaml.safe_dump(clean, allow_unicode=True, sort_keys=False, default_flow_style=False).strip()
    return f"---\n{head}\n---\n\n{body.lstrip(chr(10))}"


def slugify(text: str, fallback: str = "notiz") -> str:
    translit = (
        text.replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("Ä", "Ae")
        .replace("Ö", "Oe")
        .replace("Ü", "Ue")
        .replace("ß", "ss")
    )
    ascii_text = unicodedata.normalize("NFKD", translit).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")[:60].strip("-")
    return slug or fallback


def first_heading(body: str) -> str | None:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip() or None
    return None


def excerpt(body: str, length: int = 160) -> str:
    lines = [line for line in body.splitlines() if line.strip() and not line.startswith("#")]
    text = re.sub(r"[*_`>\[\]]|!\[[^\]]*\]\([^)]*\)|\(https?://[^)]*\)", "", " ".join(lines))
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"


def new_id() -> str:
    return secrets.token_hex(4)


def cell(value: str) -> str:
    """Escapes a value for a Markdown table cell."""
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def split_row(line: str) -> list[str]:
    """Splits `| a | b \\| c |` into cells (escaped pipes stay in the cell)."""
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells, current, escape = [], "", False
    for char in body:
        if escape:
            current += char
            escape = False
        elif char == "\\":
            escape = True
        elif char == "|":
            cells.append(current.strip())
            current = ""
        else:
            current += char
    cells.append(current.strip())
    return cells
