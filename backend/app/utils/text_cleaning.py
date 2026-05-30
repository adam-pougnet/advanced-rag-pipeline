from __future__ import annotations

import re


WHITESPACE_RE = re.compile(r"[ \t]+")
MULTI_NEWLINE_RE = re.compile(r"\n{3,}")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def clean_text(text: str) -> str:
    text = CONTROL_RE.sub("", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(WHITESPACE_RE.sub(" ", line).strip() for line in text.splitlines())
    text = MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def normalize_query(query: str) -> str:
    query = clean_text(query)
    query = query.strip().rstrip("?")
    return query


def simple_tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9][a-zA-Z0-9_\-']*", text.lower())


def is_probable_heading(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 120:
        return False
    if stripped.startswith("#"):
        return True
    if re.match(r"^(\d+(\.\d+)*\.?|[A-Z]\.)\s+[A-Z][\w ,:/&()'-]+$", stripped):
        return True
    words = stripped.split()
    if 2 <= len(words) <= 10 and stripped == stripped.title() and not stripped.endswith("."):
        return True
    if 1 <= len(words) <= 8 and stripped.isupper() and any(ch.isalpha() for ch in stripped):
        return True
    return False


def heading_text(line: str) -> str:
    return line.strip().lstrip("#").strip(" :-")
