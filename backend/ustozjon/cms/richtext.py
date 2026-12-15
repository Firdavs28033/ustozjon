"""Server-side validation of lesson body documents (ADR-0011, SECURITY T4, AC2-5).

Bodies are ProseMirror/TipTap-style JSON. Only the node types, marks and attributes listed here are accepted;
anything else is rejected with a path so Studio can point at the problem. There are no links, raw HTML, iframes,
scripts or style attributes in the schema at all. Text is stored as plain strings and escaped by the renderers.
LaTeX is rendered by KaTeX with `trust: false`; commands that could produce links, HTML attributes or macro
expansion bombs are rejected here as a second line of defence.
"""

import json
import re
import uuid
from collections.abc import Callable
from typing import Any

MAX_BYTES = 200_000
MAX_DEPTH = 12
MAX_NODES = 5_000
MAX_TEXT = 10_000
MAX_LATEX_INLINE = 1_000
MAX_LATEX_BLOCK = 2_000
MAX_ALT = 300

FORBIDDEN_LATEX = re.compile(
    r"\\(href|url|includegraphics|htmlClass|htmlId|htmlStyle|htmlData|html|def|gdef|edef|xdef|let|"
    r"newcommand|renewcommand|providecommand|DeclareMathOperator|futurelet|expandafter)(?![A-Za-z])"
)

MARKS = frozenset({"bold", "italic", "underline", "strike", "code"})
BLOCK = frozenset(
    {
        "paragraph",
        "heading",
        "bulletList",
        "orderedList",
        "blockquote",
        "horizontalRule",
        "mathBlock",
        "image",
        "callout",
    }
)
INLINE = frozenset({"text", "hardBreak", "mathInline"})
# Blocks allowed inside list items, blockquotes and callouts (no nested callouts).
NESTED = BLOCK - {"callout"}


class DocumentError(ValueError):
    def __init__(self, path: str, code: str) -> None:
        super().__init__(f"{path}: {code}")
        self.path = path
        self.code = code


AttrCheck = Callable[[Any], bool]


def _latex(limit: int) -> AttrCheck:
    return lambda v: isinstance(v, str) and 0 < len(v) <= limit and not FORBIDDEN_LATEX.search(v)


def _uuid(v: Any) -> bool:
    try:
        uuid.UUID(str(v))
    except ValueError:
        return False
    return isinstance(v, str)


# node type -> (allowed children, required attrs, optional attrs)
SCHEMA: dict[str, tuple[frozenset[str] | None, dict[str, AttrCheck], dict[str, AttrCheck]]] = {
    "doc": (BLOCK, {}, {}),
    "paragraph": (INLINE, {}, {}),
    "heading": (INLINE, {"level": lambda v: v in (2, 3)}, {}),
    "bulletList": (frozenset({"listItem"}), {}, {}),
    "orderedList": (
        frozenset({"listItem"}),
        {},
        {"start": lambda v: isinstance(v, int) and 0 <= v <= 999, "type": lambda v: v in (None, "1")},
    ),
    "listItem": (frozenset({"paragraph", "bulletList", "orderedList"}), {}, {}),
    "blockquote": (frozenset({"paragraph", "bulletList", "orderedList"}), {}, {}),
    "callout": (
        frozenset({"paragraph", "bulletList", "orderedList"}),
        {"variant": lambda v: v in ("info", "tip", "warning")},
        {},
    ),
    "horizontalRule": (None, {}, {}),
    "hardBreak": (None, {}, {}),
    "mathInline": (None, {"latex": _latex(MAX_LATEX_INLINE)}, {}),
    "mathBlock": (None, {"latex": _latex(MAX_LATEX_BLOCK)}, {}),
    "image": (None, {"asset": _uuid}, {"alt": lambda v: isinstance(v, str) and len(v) <= MAX_ALT}),
    "text": (None, {}, {}),
}
NODE_KEYS = frozenset({"type", "content", "text", "marks", "attrs"})


def validate_document(doc: Any) -> set[str]:
    """Validate a body document. Returns the referenced image asset ids. Raises DocumentError."""
    if len(json.dumps(doc, ensure_ascii=False)) > MAX_BYTES:
        raise DocumentError("$", "too_large")
    if not isinstance(doc, dict) or doc.get("type") != "doc":
        raise DocumentError("$", "not_a_document")
    counter = {"nodes": 0}
    assets: set[str] = set()
    _node(doc, "$", 0, counter, assets, allowed=frozenset({"doc"}))
    return assets


def _node(node: Any, path: str, depth: int, counter: dict[str, int], assets: set[str], allowed: frozenset[str]) -> None:
    if depth > MAX_DEPTH:
        raise DocumentError(path, "too_deep")
    counter["nodes"] += 1
    if counter["nodes"] > MAX_NODES:
        raise DocumentError(path, "too_many_nodes")
    if not isinstance(node, dict):
        raise DocumentError(path, "invalid_node")
    kind = node.get("type")
    if not isinstance(kind, str) or kind not in SCHEMA:
        raise DocumentError(path, "unknown_node")
    if kind not in allowed:
        raise DocumentError(path, "node_not_allowed_here")
    if set(node) - NODE_KEYS:
        raise DocumentError(path, "unknown_key")
    children, required, optional = SCHEMA[kind]
    _attrs(node.get("attrs"), required, optional, path)
    if kind == "image":
        assets.add(str(node["attrs"]["asset"]))
    if kind == "text":
        text = node.get("text")
        if not isinstance(text, str) or not text or len(text) > MAX_TEXT:
            raise DocumentError(path, "invalid_text")
        if "content" in node:
            raise DocumentError(path, "unexpected_content")
        _marks(node.get("marks"), path)
        return
    if "text" in node or "marks" in node:
        raise DocumentError(path, "unexpected_key")
    content = node.get("content")
    if children is None:
        if content not in (None, []):
            raise DocumentError(path, "unexpected_content")
        return
    if content is None:
        content = []
    if not isinstance(content, list):
        raise DocumentError(path, "invalid_content")
    if kind in ("bulletList", "orderedList", "listItem", "blockquote", "callout") and not content:
        raise DocumentError(path, "empty_container")
    for index, child in enumerate(content):
        _node(child, f"{path}.content[{index}]", depth + 1, counter, assets, children)


def _attrs(attrs: Any, required: dict[str, AttrCheck], optional: dict[str, AttrCheck], path: str) -> None:
    if attrs is None:
        attrs = {}
    if not isinstance(attrs, dict):
        raise DocumentError(path, "invalid_attrs")
    for key, value in attrs.items():
        check = required.get(key) or optional.get(key)
        if check is None:
            raise DocumentError(f"{path}.attrs.{key}", "unknown_attr")
        if not check(value):
            raise DocumentError(f"{path}.attrs.{key}", "invalid_attr")
    for key in required:
        if key not in attrs:
            raise DocumentError(f"{path}.attrs.{key}", "missing_attr")


def _marks(marks: Any, path: str) -> None:
    if marks is None:
        return
    if not isinstance(marks, list) or len(marks) > len(MARKS):
        raise DocumentError(path, "invalid_marks")
    for mark in marks:
        if not isinstance(mark, dict) or set(mark) - {"type", "attrs"} or mark.get("type") not in MARKS:
            raise DocumentError(path, "unknown_mark")
        if mark.get("attrs") not in (None, {}):
            raise DocumentError(path, "unknown_mark")


def plain_text(doc: Any) -> str:
    """Concatenated text and LaTeX (for emptiness checks, search and diffs)."""
    parts: list[str] = []

    def walk(node: Any) -> None:
        if not isinstance(node, dict):
            return
        if node.get("type") == "text":
            parts.append(str(node.get("text", "")))
        elif node.get("type") in ("mathInline", "mathBlock"):
            parts.append(str((node.get("attrs") or {}).get("latex", "")))
        for child in node.get("content") or []:
            walk(child)
        if node.get("type") in BLOCK:
            parts.append("\n")

    walk(doc)
    return "".join(parts).strip()


EMPTY_DOCUMENT: dict[str, Any] = {"type": "doc", "content": [{"type": "paragraph"}]}
