#!/usr/bin/env python3
"""Guarded paper-humanization workflow for Markdown sources.

The tool freezes a V1 snapshot, masks protected facts, restores an edited copy,
and binds a human approval to the resulting V2. It intentionally does not try
to prove semantic equivalence; that remains a human and W2 review task.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


SCHEMA_VERSION = 2
LOCK_RE = re.compile(r"@@HLOCK_(\d{6})@@")
LOCK_LIKE_RE = re.compile(r"@@HLOCK_[^@\r\n]*@@")
UTF8_BOM = b"\xef\xbb\xbf"
PERSONAL_CLAIM_RE = re.compile(
    r"(?:从(?:笔者|本人|我(?:们)?)的?(?:研究|实践|工作)?经验(?:来看|出发)?|"
    r"笔者(?:认为|发现|经验|看来)|本人(?:认为|发现|经验)|"
    r"我(?:们)?(?:认为|发现|觉得|的经验|亲身|可以看到|可以看出)|"
    r"作者(?:认为|发现|看来))"
)
TOOL_WRAPPER_RE = re.compile(
    r"(?:PaperCash|降\s*AI\s*率|原文\s*$|改写后|修改摘要|预估修改率|策略说明)",
    re.I | re.M,
)


class GuardError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def read_utf8(path: Path) -> tuple[str, bool]:
    raw = path.read_bytes()
    has_bom = raw.startswith(UTF8_BOM)
    if has_bom:
        raw = raw[len(UTF8_BOM) :]
    try:
        return raw.decode("utf-8"), has_bom
    except UnicodeDecodeError as exc:
        raise GuardError(f"文件不是 UTF-8：{path}") from exc


def write_utf8(path: Path, text: str, *, bom: bool = False) -> None:
    data = text.encode("utf-8")
    path.write_bytes((UTF8_BOM if bom else b"") + data)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GuardError(f"无法读取 JSON：{path}") from exc
    if not isinstance(value, dict):
        raise GuardError(f"JSON 顶层必须是对象：{path}")
    return value


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def ensure_new_output_dir(path: Path) -> None:
    if path.exists():
        raise GuardError(f"运行目录已存在；为保护 V1，请使用新的目录：{path}")
    path.mkdir(parents=True)


def ensure_new_file(path: Path) -> None:
    if path.exists():
        raise GuardError(f"拒绝覆盖已有文件：{path}")


def run_artifact(run_dir: Path, name: Any, label: str) -> Path:
    """Resolve a manifest artifact without allowing traversal or symlink escape."""

    if not isinstance(name, str) or not name or Path(name).name != name:
        raise GuardError(f"{label} 必须是运行目录内的纯文件名")
    base = run_dir.resolve()
    path = base / name
    resolved = path.resolve(strict=False)
    if resolved.parent != base:
        raise GuardError(f"{label} 逃逸出运行目录：{name}")
    if path.exists() and path.is_symlink():
        raise GuardError(f"{label} 不得是符号链接：{path}")
    return path


def _trailing_newlines(text: str) -> str:
    match = re.search(r"(?:(?:\r\n)|\r|\n)+\Z", text)
    return match.group(0) if match else ""


def normalize_eof_newlines(candidate: str, original: str) -> str:
    """Treat editor-added EOF newlines as serialization, not a prose change."""

    return candidate.rstrip("\r\n") + _trailing_newlines(original)


def read_w1_status(path: Path) -> tuple[str, bool, str]:
    text, bom = read_utf8(path)
    if path.suffix.lower() == ".json":
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise GuardError("W1 证据 JSON 无法解析") from exc
        if not isinstance(payload, dict):
            raise GuardError("W1 证据 JSON 顶层必须是对象")
        gate = str(payload.get("gate", payload.get("stage", ""))).upper()
        status = str(payload.get("status", "")).upper()
        if gate not in {"W1", "论文W1", "论文证据大纲"}:
            raise GuardError("W1 证据 JSON 缺少 gate/stage=W1")
    else:
        matches = re.findall(
            r"(?im)^\s*(?:STATUS|状态|W1)\s*(?:[:=：-]\s*)?"
            r"(PASS|FAIL|BLOCKED)\b",
            text,
        )
        normalized = {value.upper() for value in matches}
        if not normalized:
            raise GuardError("W1 证据必须含独立状态行，如 `STATUS: PASS` 或 `W1 PASS`")
        if len(normalized) != 1:
            raise GuardError(f"W1 证据包含冲突状态：{sorted(normalized)}")
        status = normalized.pop()
    if status != "PASS":
        raise GuardError(f"W1 证据状态不是 PASS：{status or '<missing>'}")
    return text, bom, status


def _line_ranges(text: str) -> Iterable[tuple[int, int, str]]:
    offset = 0
    for raw_line in text.splitlines(keepends=True):
        body = raw_line.rstrip("\r\n")
        yield offset, offset + len(body), body
        offset += len(raw_line)
    if text and not text.endswith(("\n", "\r")):
        return


def _overlaps(start: int, end: int, spans: list[tuple[int, int, str]]) -> bool:
    return any(start < old_end and end > old_start for old_start, old_end, _ in spans)


def _add_span(
    spans: list[tuple[int, int, str]], start: int, end: int, category: str
) -> None:
    if start >= end or _overlaps(start, end, spans):
        return
    spans.append((start, end, category))


TABLE_SEPARATOR_RE = re.compile(
    r"^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$"
)
ATX_HEADING_RE = re.compile(r"^[ ]{0,3}(#{1,6})[ \t]+(.*)$")
SETEXT_UNDERLINE_RE = re.compile(r"^[ ]{0,3}(=+|-+)[ \t]*$")
INDENTED_CODE_RE = re.compile(r"^(?: {4,}| {0,3}\t)[ \t]*\S")
THEMATIC_BREAK_RE = re.compile(
    r"^[ ]{0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$"
)


def _table_line_indexes(lines: list[tuple[int, int, str]]) -> set[int]:
    """Recognize pipe tables with or without a leading/trailing pipe."""

    indexes: set[int] = set()
    for index, (_, _, line) in enumerate(lines):
        if not TABLE_SEPARATOR_RE.match(line) or index == 0:
            continue
        header = lines[index - 1][2]
        if "|" not in header or not header.strip():
            continue
        indexes.update({index - 1, index})
        cursor = index + 1
        while cursor < len(lines):
            body = lines[cursor][2]
            if not body.strip() or "|" not in body:
                break
            indexes.add(cursor)
            cursor += 1
    return indexes


def _setext_line_indexes(lines: list[tuple[int, int, str]]) -> set[int]:
    indexes: set[int] = set()
    for index in range(1, len(lines)):
        previous = lines[index - 1][2]
        current = lines[index][2]
        if previous.strip() and SETEXT_UNDERLINE_RE.match(current):
            indexes.update({index - 1, index})
    return indexes


def extract_protected_spans(text: str) -> list[tuple[int, int, str]]:
    """Return non-overlapping protected spans in source order."""

    spans: list[tuple[int, int, str]] = []

    block_patterns = [
        ("frontmatter", re.compile(r"\A---[ \t]*\r?\n.*?^---[ \t]*$", re.M | re.S)),
        ("reference_section", re.compile(r"(?ims)^#{1,6}[ \t]*(?:参考文献|references)[ \t]*\r?\n.*?(?=^#{1,6}[ \t]+|\Z)")),
        ("code_block", re.compile(r"(?ms)^(```|~~~)[^\r\n]*\r?\n.*?^\1[ \t]*$")),
        ("display_math", re.compile(r"(?s)\$\$.*?\$\$")),
        ("display_math", re.compile(r"(?s)\\\[.*?\\\]")),
        ("latex_environment", re.compile(r"(?s)\\begin\{([^{}]+)\}.*?\\end\{\1\}")),
    ]
    for category, pattern in block_patterns:
        for match in pattern.finditer(text):
            end = match.end()
            if category == "reference_section":
                while end > match.start() and text[end - 1] in "\r\n":
                    end -= 1
            _add_span(spans, match.start(), end, category)

    lines = list(_line_ranges(text))
    table_indexes = _table_line_indexes(lines)
    setext_indexes = _setext_line_indexes(lines)
    for index, (start, end, line) in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        if index in table_indexes:
            _add_span(spans, start, end, "table_row")
            continue
        if index in setext_indexes:
            _add_span(spans, start, end, "setext_heading")
            continue
        if INDENTED_CODE_RE.match(line):
            _add_span(spans, start, end, "indented_code")
            continue
        if THEMATIC_BREAK_RE.match(line):
            _add_span(spans, start, end, "thematic_break")
            continue
        if ATX_HEADING_RE.match(line):
            _add_span(spans, start, end, "heading")
            continue
        if line.lstrip().startswith("|") and line.count("|") >= 2:
            _add_span(spans, start, end, "table_row")
            continue
        if re.match(r"^[ \t]*\|?[ \t]*:?-{3,}", line) and "|" in line:
            _add_span(spans, start, end, "table_separator")
            continue
        if re.search(r"!\[[^\]]*\]\([^)]+\)", line):
            _add_span(spans, start, end, "image_line")
            continue
        if re.search(r"【[ \t]*(?:图|表)\s*\d+[^】]*】", line):
            _add_span(spans, start, end, "figure_placeholder")
            continue
        list_match = re.match(r"^[ \t]*(?:[-+*]|\d+[.)]|[①-⑳])[ \t]+", line)
        if list_match:
            _add_span(spans, start + list_match.start(), start + list_match.end(), "list_marker")
        blockquote = re.match(r"^[ ]{0,3}>[ \t]?", line)
        if blockquote:
            _add_span(
                spans,
                start + blockquote.start(),
                start + blockquote.end(),
                "blockquote_marker",
            )

    inline_patterns = [
        ("inline_math", re.compile(r"(?<!\\)\$(?!\$)(?:\\.|[^$\r\n])+?(?<!\\)\$")),
        ("inline_math", re.compile(r"\\\((?:\\.|[^\r\n])*?\\\)")),
        ("markdown_link", re.compile(r"!?\[[^\]\r\n]+\]\([^)\r\n]+\)")),
        ("doi", re.compile(r"(?i)\b10\.\d{4,9}/[-._;()/:A-Z0-9]+")),
        ("url", re.compile(r"(?i)\bhttps?://[^\s<>\]\[)]+")),
        ("citation", re.compile(r"\[(?:\d+(?:\s*[-–—,，]\s*\d+)*)\]")),
        ("figure_table_ref", re.compile(r"(?:图|表|式)\s*[（(]?\d+(?:\s*[-–—]\s*\d+)?[）)]?")),
        (
            "claim_polarity",
            re.compile(
                r"(?:不显著|不可行|不超过|不少于|不高于|不低于|不得|不能|未发现|"
                r"至少|至多|最多|最少|高于|低于|大于|小于|增加|增大|升高|上升|"
                r"提高|提升|改善|恶化|减少|降低|下降|正相关|负相关|相关|因果|"
                r"导致|引起|造成|由于|因此|零碳|零购电|优于|劣于|相同|一致|不同|"
                r"收敛|发散|显著|必然|一定|确定|可能|大约|近似|之前|之后|先于|晚于|"
                r"仅|只计|未|无|非|不)"
            ),
        ),
        ("filename", re.compile(r"(?i)(?<![A-Za-z0-9_.-])[\w\u3400-\u9fff@()（）+.-]+\.(?:csv|tsv|xlsx|xls|json|py|m|png|jpg|jpeg|svg|pdf|docx|tex|bib)(?![A-Za-z0-9_.-])")),
        (
            "number",
            re.compile(
                r"(?<![A-Za-z0-9_.])[-+−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
                r"(?:[eE][-+]?\d+|\s*(?:×|x)\s*10(?:\^?[-−]?\d+|[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+))?"
                r"(?:\s*(?:%|‰|tCO2|kgCO2|MWh|kWh|MW|kW|ms(?:·GPU·h)?|GPU(?:·h)?|DPI|dpi|亿元|万元|元|小时|分钟|页|字|张|条|个|次|"
                r"(?:mm|cm|km|m|s|min|h|day|mg|kg|g|mL|L|mol|Pa|kPa|MPa|N|J|W|V|A|Hz|K|°C|ppm)"
                r"(?:[·*/^−-]?[A-Za-z0-9²³⁻]+)*))?"
                r"(?![0-9_.])"
            ),
        ),
        (
            "technical_identifier",
            re.compile(
                r"(?<![A-Za-z0-9_])(?:[A-Z](?:[A-Z0-9]*)(?:-[A-Z0-9]+)*|"
                r"[A-Za-z][A-Za-z_]*\d+|[a-z](?:_\{?\w+\}?)?)(?![A-Za-z0-9_])"
            ),
        ),
    ]

    for category, pattern in inline_patterns:
        for match in pattern.finditer(text):
            _add_span(spans, match.start(), match.end(), category)

    spans.sort(key=lambda item: (item[0], item[1]))
    return spans


def mask_text(text: str) -> tuple[str, list[dict[str, Any]]]:
    spans = extract_protected_spans(text)
    pieces: list[str] = []
    locks: list[dict[str, Any]] = []
    cursor = 0
    for index, (start, end, category) in enumerate(spans, start=1):
        token = f"@@HLOCK_{index:06d}@@"
        value = text[start:end]
        pieces.append(text[cursor:start])
        pieces.append(token)
        locks.append(
            {
                "id": index,
                "token": token,
                "category": category,
                "sha256": sha256_text(value),
                "text": value,
            }
        )
        cursor = end
    pieces.append(text[cursor:])
    return "".join(pieces), locks


def lock_signature(text: str) -> list[tuple[str, str]]:
    return [
        (category, sha256_text(text[start:end]))
        for start, end, category in extract_protected_spans(text)
    ]


def markdown_structure_signature(text: str) -> list[tuple[str, str]]:
    """Capture Markdown structures whose count and order must not change."""

    signature: list[tuple[str, str]] = []
    in_fence = False
    lines = list(_line_ranges(text))
    table_indexes = _table_line_indexes(lines)
    setext_indexes = _setext_line_indexes(lines)
    for index, (_, _, line) in enumerate(lines):
        fence = re.match(r"^[ \t]*(```|~~~)", line)
        if fence:
            signature.append(("fence", fence.group(1)))
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if index in table_indexes:
            kind = "table_separator" if TABLE_SEPARATOR_RE.match(line) else "table_row"
            signature.append((kind, str(line.count("|"))))
            continue
        if index in setext_indexes:
            if SETEXT_UNDERLINE_RE.match(line):
                signature.append(("setext_underline", line.strip()[0]))
            else:
                signature.append(("setext_heading", sha256_text(line.strip())))
            continue
        if INDENTED_CODE_RE.match(line):
            signature.append(("indented_code", "tab" if line.startswith("\t") else "spaces"))
            continue
        if THEMATIC_BREAK_RE.match(line):
            signature.append(("thematic_break", line.strip()[0]))
            continue
        heading = ATX_HEADING_RE.match(line)
        if heading:
            signature.append(
                ("heading", f"{len(heading.group(1))}:{sha256_text(heading.group(2))}")
            )
            continue
        unordered = re.match(r"^([ \t]*)([-+*])[ \t]+", line)
        if unordered:
            signature.append(("unordered_list", f"{len(unordered.group(1))}:{unordered.group(2)}"))
            continue
        ordered = re.match(r"^([ \t]*)(\d+)([.)])[ \t]+", line)
        if ordered:
            signature.append(("ordered_list", f"{len(ordered.group(1))}:{ordered.group(3)}"))
            continue
        circled = re.match(r"^([ \t]*)([①-⑳])[ \t]+", line)
        if circled:
            signature.append(("circled_list", f"{len(circled.group(1))}:{circled.group(2)}"))
            continue
        if line.lstrip().startswith("|") and line.count("|") >= 2:
            kind = "table_separator" if re.match(r"^[ \t]*\|?[ \t]*:?-{3,}", line) else "table_row"
            signature.append((kind, str(line.count("|"))))
            continue
        blockquote = re.match(r"^[ ]{0,3}(>+)[ \t]?", line)
        if blockquote:
            signature.append(("blockquote", str(len(blockquote.group(1)))))
            continue
        if re.match(r"^[ \t]*\$\$[ \t]*$", line):
            signature.append(("display_math_delimiter", "$$"))
        if re.search(r"!\[[^\]]*\]\([^)]+\)", line):
            signature.append(("image", sha256_text(line.strip())))
        if re.search(r"【[ \t]*(?:图|表)\s*\d+[^】]*】", line):
            signature.append(("figure_placeholder", sha256_text(line.strip())))
    return signature


MARKUP_EVENT_RE = re.compile(
    r"@@HLOCK_\d{6}@@|<!--|-->|<[^>\r\n]+>|<|>|`+|~~|"
    r"(?<!~)~(?!~)|\*\*|(?<!\*)\*(?!\*)|__|(?<!_)_(?!_)|"
    r"!\[|\[|\]\(|\\[A-Za-z@]+|\{[.#][^}\r\n]+\}|\^"
)


def markdown_markup_signature(text: str) -> list[str]:
    """Bind protected placeholders to Markdown/HTML delimiter context."""

    return [match.group(0) for match in MARKUP_EVENT_RE.finditer(text)]


def placeholder_layout_signature(text: str) -> list[tuple[bool, bool]]:
    """Track whether every lock stays inline or occupies its own structural line."""

    signature = []
    for match in LOCK_RE.finditer(text):
        line_start = max(text.rfind("\n", 0, match.start()), text.rfind("\r", 0, match.start())) + 1
        newline_positions = [
            position
            for position in (text.find("\n", match.end()), text.find("\r", match.end()))
            if position >= 0
        ]
        line_end = min(newline_positions) if newline_positions else len(text)
        before = text[line_start : match.start()]
        after = text[match.end() : line_end]
        signature.append((not before.strip(), not after.strip()))
    return signature


def unified_diff_text(original: str, candidate: str) -> str:
    return "".join(
        difflib.unified_diff(
            original.splitlines(keepends=True),
            candidate.splitlines(keepends=True),
            fromfile="checkpoint-v1.md",
            tofile="checkpoint-v2-candidate.md",
        )
    )


def _new_pattern_hits(base: str, edited: str, pattern: re.Pattern[str]) -> list[str]:
    base_counts = Counter(match.group(0) for match in pattern.finditer(base))
    edited_counts = Counter(match.group(0) for match in pattern.finditer(edited))
    hits: list[str] = []
    for value, count in edited_counts.items():
        if count > base_counts[value]:
            hits.extend([value] * (count - base_counts[value]))
    return hits


def reject_new_unsafe_prose(base: str, edited: str) -> None:
    personal = _new_pattern_hits(base, edited, PERSONAL_CLAIM_RE)
    if personal:
        raise GuardError(f"NEW_PERSONAL_CLAIM: {personal[:5]}")
    wrappers = _new_pattern_hits(base, edited, TOOL_WRAPPER_RE)
    if wrappers:
        raise GuardError(f"TOOL_WRAPPER_PRESENT: {wrappers[:5]}")


def _strip_lock_tokens(text: str) -> str:
    return LOCK_LIKE_RE.sub("", text)


def _validate_placeholders(edited: str, locks: list[dict[str, Any]]) -> None:
    expected = [item["token"] for item in locks]
    found = [match.group(0) for match in LOCK_RE.finditer(edited)]
    counts = Counter(found)
    missing = [token for token in expected if counts[token] == 0]
    duplicated = [token for token in expected if counts[token] > 1]
    unknown = [token for token in counts if token not in set(expected)]
    malformed = [token for token in LOCK_LIKE_RE.findall(edited) if token not in found]
    if missing or duplicated or unknown or malformed:
        raise GuardError(
            "占位符校验失败："
            f"missing={missing[:5]}, duplicated={duplicated[:5]}, "
            f"unknown={unknown[:5]}, malformed={malformed[:5]}"
        )
    if found != expected:
        raise GuardError("占位符顺序发生变化；不得移动事实、公式、引用或结构块")


def _manifest_locks(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    locks = manifest.get("locks")
    if not isinstance(locks, list) or not all(isinstance(item, dict) for item in locks):
        raise GuardError("锁文件缺少有效 locks 列表")
    expected_tokens = []
    for index, item in enumerate(locks, start=1):
        text = item.get("text")
        if not isinstance(text, str) or item.get("sha256") != sha256_text(text):
            raise GuardError(f"锁项损坏：{item.get('token', '<unknown>')}")
        expected_token = f"@@HLOCK_{index:06d}@@"
        if item.get("id") != index or item.get("token") != expected_token:
            raise GuardError(f"锁项编号或顺序损坏：{item.get('token', '<unknown>')}")
        if not isinstance(item.get("category"), str) or not item["category"]:
            raise GuardError(f"锁项类别无效：{expected_token}")
        expected_tokens.append(expected_token)
    if len(set(expected_tokens)) != len(expected_tokens):
        raise GuardError("锁占位符不唯一")
    if manifest.get("lock_count") != len(locks):
        raise GuardError("lock_count 与锁列表不一致")
    return locks


def cmd_prepare(args: argparse.Namespace) -> int:
    source = Path(args.source).resolve()
    w1 = Path(args.w1_evidence).resolve()
    out_dir = Path(args.output_dir).resolve()
    if args.w1_status != "PASS":
        raise GuardError("只有 W1=PASS 才能开始人文化")
    if not source.is_file() or source.suffix.lower() not in {".md", ".markdown"}:
        raise GuardError("source 必须是现有 Markdown 文件")
    if not w1.is_file():
        raise GuardError("W1 证据文件不存在")

    source_text, source_bom = read_utf8(source)
    w1_text, w1_bom, evidence_status = read_w1_status(w1)
    masked, locks = mask_text(source_text)
    if not locks:
        raise GuardError("未提取到任何锁定项；拒绝在无事实锁情况下继续")
    ensure_new_output_dir(out_dir)

    checkpoint = out_dir / "checkpoint-v1.md"
    masked_path = out_dir / "humanize-input.md"
    lock_path = out_dir / "humanization-lock.json"
    w1_snapshot = out_dir / f"w1-evidence{w1.suffix.lower() or '.txt'}"
    handoff = out_dir / "人文化交接单.md"
    write_utf8(checkpoint, source_text, bom=source_bom)
    write_utf8(w1_snapshot, w1_text, bom=w1_bom)
    write_utf8(masked_path, masked, bom=source_bom)

    categories = Counter(item["category"] for item in locks)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": now_utc(),
        "status": "PREPARED",
        "purpose": args.purpose,
        "editor_tool": args.editor_tool,
        "scope": args.scope,
        "source_name": source.name,
        "source_sha256": sha256_file(source),
        "checkpoint_v1": checkpoint.name,
        "checkpoint_v1_sha256": sha256_file(checkpoint),
        "source_utf8_bom": source_bom,
        "w1_status": evidence_status,
        "w1_snapshot": w1_snapshot.name,
        "w1_sha256": sha256_file(w1_snapshot),
        "masked_input": masked_path.name,
        "masked_input_sha256": sha256_file(masked_path),
        "lock_count": len(locks),
        "lock_categories": dict(sorted(categories.items())),
        "locks": locks,
        "policy": {
            "objective": "readability_only",
            "anti_detection_objective_forbidden": True,
            "human_approval_required": True,
            "semantic_review_required": True,
        },
    }
    write_json(lock_path, manifest)

    template = Path(__file__).resolve().parents[1] / "assets" / "论文人文化交接单.md"
    if not template.is_file():
        raise GuardError(f"缺少交接模板：{template}")
    template_text, _ = read_utf8(template)
    replacements = {
        "{{CREATED_AT_UTC}}": manifest["created_at_utc"],
        "{{SOURCE_NAME}}": checkpoint.name,
        "{{SOURCE_SHA256}}": manifest["checkpoint_v1_sha256"],
        "{{W1_NAME}}": w1_snapshot.name,
        "{{W1_SHA256}}": manifest["w1_sha256"],
        "{{LOCK_COUNT}}": str(manifest["lock_count"]),
        "{{EDITOR_TOOL}}": args.editor_tool,
    }
    for key, value in replacements.items():
        template_text = template_text.replace(key, value)
    write_utf8(handoff, template_text)

    print(
        json.dumps(
            {
                "status": "PREPARED",
                "run_dir": str(out_dir),
                "lock_count": len(locks),
                "checkpoint_v1_sha256": manifest["checkpoint_v1_sha256"],
            },
            ensure_ascii=False,
        )
    )
    return 0


def _load_and_check_run(run_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    run_dir = run_dir.resolve()
    if not run_dir.is_dir():
        raise GuardError(f"运行目录不存在：{run_dir}")
    manifest_path = run_artifact(run_dir, "humanization-lock.json", "lock manifest")
    manifest = load_json(manifest_path)
    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise GuardError("不支持的锁文件版本")
    if manifest.get("status") != "PREPARED" or manifest.get("w1_status") != "PASS":
        raise GuardError("锁文件状态不是 PREPARED/W1 PASS")
    locks = _manifest_locks(manifest)
    if manifest.get("checkpoint_v1") != "checkpoint-v1.md":
        raise GuardError("Checkpoint V1 文件名不符合固定运行目录契约")
    if manifest.get("masked_input") != "humanize-input.md":
        raise GuardError("humanize-input 文件名不符合固定契约")
    checkpoint = run_artifact(run_dir, manifest.get("checkpoint_v1"), "Checkpoint V1")
    masked = run_artifact(run_dir, manifest.get("masked_input"), "humanize-input")
    w1_name = manifest.get("w1_snapshot")
    if not isinstance(w1_name, str) or not w1_name.startswith("w1-evidence"):
        raise GuardError("W1 evidence 文件名不符合固定契约")
    w1 = run_artifact(run_dir, w1_name, "W1 evidence")
    checks = [
        (checkpoint, manifest.get("checkpoint_v1_sha256"), "Checkpoint V1"),
        (masked, manifest.get("masked_input_sha256"), "humanize-input"),
        (w1, manifest.get("w1_sha256"), "W1 evidence"),
    ]
    for path, expected, label in checks:
        if not path.is_file() or sha256_file(path) != expected:
            raise GuardError(f"{label} 缺失或哈希漂移：{path}")
    return manifest, locks


def cmd_restore(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest, locks = _load_and_check_run(run_dir)
    edited_path = Path(args.edited).resolve() if args.edited else run_dir / "humanize-output.md"
    if not edited_path.is_file():
        raise GuardError(f"编辑输出不存在：{edited_path}")

    candidate_path = run_artifact(run_dir, "checkpoint-v2-candidate.md", "V2 candidate")
    report_path = run_artifact(run_dir, "humanization-report.json", "report")
    diff_path = run_artifact(run_dir, "humanization.diff", "diff")
    edited_snapshot = run_artifact(
        run_dir, "humanize-output-snapshot.md", "editor output snapshot"
    )
    for path in (candidate_path, report_path, diff_path, edited_snapshot):
        ensure_new_file(path)

    edited, edited_bom = read_utf8(edited_path)
    masked_path = run_artifact(run_dir, manifest["masked_input"], "humanize-input")
    masked, _ = read_utf8(masked_path)
    _validate_placeholders(edited, locks)
    base_unlocked = _strip_lock_tokens(masked)
    edited_unlocked = _strip_lock_tokens(edited)
    reject_new_unsafe_prose(base_unlocked, edited_unlocked)
    if markdown_structure_signature(edited) != markdown_structure_signature(masked):
        raise GuardError("STRUCTURE_CHANGED: 编辑稿新增、删除或改变了 Markdown 结构")
    if placeholder_layout_signature(edited) != placeholder_layout_signature(masked):
        raise GuardError("STRUCTURE_CHANGED: 锁定项的行内/独立行位置发生变化")
    if markdown_markup_signature(edited) != markdown_markup_signature(masked):
        raise GuardError(
            "MARKUP_CONTEXT_CHANGED: 不得用注释、HTML、代码、删除线、强调或链接包裹锁定项"
        )
    base_residual = lock_signature(base_unlocked)
    edited_residual = lock_signature(edited_unlocked)
    if edited_residual != base_residual:
        raise GuardError(
            "PROTECTED_FACT_CHANGED: 编辑稿新增、删除或改变了数字、公式、引用或文件标识"
        )

    lock_by_token = {item["token"]: item["text"] for item in locks}
    restored = LOCK_RE.sub(lambda match: lock_by_token[match.group(0)], edited)
    if LOCK_LIKE_RE.search(restored):
        raise GuardError("恢复后仍残留锁定占位符")

    checkpoint_path = run_artifact(run_dir, manifest["checkpoint_v1"], "Checkpoint V1")
    original, original_bom = read_utf8(checkpoint_path)
    restored = normalize_eof_newlines(restored, original)
    if markdown_structure_signature(restored) != markdown_structure_signature(original):
        raise GuardError("STRUCTURE_CHANGED: 标题、列表、表格、公式块或图位结构发生变化")
    if markdown_markup_signature(restored) != markdown_markup_signature(original):
        raise GuardError("MARKUP_CONTEXT_CHANGED: 最终 Markdown/HTML 标记骨架与 V1 不一致")
    if lock_signature(restored) != lock_signature(original):
        raise GuardError("PROTECTED_FACT_CHANGED: 恢复稿的受保护事实签名与 V1 不一致")

    write_utf8(edited_snapshot, edited, bom=edited_bom)
    write_utf8(candidate_path, restored, bom=original_bom)
    diff_text = unified_diff_text(original, restored)
    write_utf8(diff_path, diff_text)
    changed_lines = sum(
        1
        for line in diff_text.splitlines()
        if (line.startswith("+") or line.startswith("-"))
        and not line.startswith(("+++", "---"))
    )
    report = {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": now_utc(),
        "status": "PASS",
        "automatic_check_scope": [
            "placeholder_presence_uniqueness_and_order",
            "placeholder_markup_context",
            "markdown_structure_signature",
            "protected_fact_signature",
            "new_protected_token_detection",
            "snapshot_hash_binding",
        ],
        "automatic_check_limit": "does_not_prove_semantic_equivalence",
        "semantic_review_required": True,
        "human_approval_required": True,
        "edited_input_name": edited_path.name,
        "edited_input_sha256": sha256_file(edited_snapshot),
        "edited_input_snapshot": edited_snapshot.name,
        "edited_input_snapshot_sha256": sha256_file(edited_snapshot),
        "lock_manifest_sha256": sha256_file(
            run_artifact(run_dir, "humanization-lock.json", "lock manifest")
        ),
        "checkpoint_v1_sha256": manifest["checkpoint_v1_sha256"],
        "candidate": candidate_path.name,
        "candidate_sha256": sha256_file(candidate_path),
        "diff": diff_path.name,
        "diff_sha256": sha256_file(diff_path),
        "changed_diff_lines": changed_lines,
        "lock_count": len(locks),
    }
    write_json(report_path, report)
    print(json.dumps(report, ensure_ascii=False))
    return 0


def _load_restore_evidence(
    run_dir: Path, manifest: dict[str, Any]
) -> tuple[dict[str, Any], Path, Path, Path, Path]:
    report_path = run_artifact(run_dir, "humanization-report.json", "report")
    report = load_json(report_path)
    if report.get("schema_version") != SCHEMA_VERSION or report.get("status") != "PASS":
        raise GuardError("humanization-report 未通过或版本不兼容")
    if report.get("checkpoint_v1_sha256") != manifest.get("checkpoint_v1_sha256"):
        raise GuardError("humanization-report 未绑定当前 V1")
    lock_manifest = run_artifact(run_dir, "humanization-lock.json", "lock manifest")
    if report.get("lock_manifest_sha256") != sha256_file(lock_manifest):
        raise GuardError("humanization-report 未绑定当前 lock manifest")
    expected_names = {
        "candidate": "checkpoint-v2-candidate.md",
        "diff": "humanization.diff",
        "edited_input_snapshot": "humanize-output-snapshot.md",
    }
    for field, expected in expected_names.items():
        if report.get(field) != expected:
            raise GuardError(f"report 中的 {field} 不符合固定运行目录契约")
    candidate = run_artifact(run_dir, report["candidate"], "V2 candidate")
    diff_path = run_artifact(run_dir, report["diff"], "diff")
    edited_snapshot = run_artifact(
        run_dir, report["edited_input_snapshot"], "editor output snapshot"
    )
    checks = (
        (candidate, report.get("candidate_sha256"), "V2 candidate"),
        (diff_path, report.get("diff_sha256"), "diff"),
        (
            edited_snapshot,
            report.get("edited_input_snapshot_sha256"),
            "editor output snapshot",
        ),
    )
    for path, expected_hash, label in checks:
        if not path.is_file() or sha256_file(path) != expected_hash:
            raise GuardError(f"{label} 缺失或哈希漂移：{path}")

    checkpoint = run_artifact(run_dir, manifest["checkpoint_v1"], "Checkpoint V1")
    original, _ = read_utf8(checkpoint)
    candidate_text, _ = read_utf8(candidate)
    diff_text, _ = read_utf8(diff_path)
    if unified_diff_text(original, candidate_text) != diff_text:
        raise GuardError("diff 内容与当前 V1/V2 candidate 不一致")
    if markdown_structure_signature(original) != markdown_structure_signature(candidate_text):
        raise GuardError("STRUCTURE_CHANGED: V2 candidate 的 Markdown 结构与 V1 不一致")
    if markdown_markup_signature(original) != markdown_markup_signature(candidate_text):
        raise GuardError("MARKUP_CONTEXT_CHANGED: V2 candidate 的标记骨架与 V1 不一致")
    if lock_signature(original) != lock_signature(candidate_text):
        raise GuardError("PROTECTED_FACT_CHANGED: V2 candidate 的事实签名与 V1 不一致")
    reject_new_unsafe_prose(original, candidate_text)
    return report, report_path, candidate, diff_path, edited_snapshot


def cmd_approve(args: argparse.Namespace) -> int:
    if not args.confirm_human_reviewed:
        raise GuardError("必须由实际参赛者审阅后显式提供 --confirm-human-reviewed")
    if not args.reviewer.strip() or not args.review_note.strip():
        raise GuardError("reviewer 和 review-note 不能为空")
    run_dir = Path(args.run_dir).resolve()
    manifest, _ = _load_and_check_run(run_dir)
    report, report_path, candidate, diff_path, edited_snapshot = _load_restore_evidence(
        run_dir, manifest
    )

    approved = run_artifact(run_dir, "checkpoint-v2.md", "Checkpoint V2")
    approval_path = run_artifact(run_dir, "humanization-approval.json", "approval")
    ensure_new_file(approved)
    ensure_new_file(approval_path)
    shutil.copy2(candidate, approved)
    if sha256_file(approved) != report["candidate_sha256"]:
        raise GuardError("Checkpoint V2 复制后未与 candidate 保持逐字节一致")
    approval = {
        "schema_version": SCHEMA_VERSION,
        "created_at_utc": now_utc(),
        "status": "HUMAN_APPROVED",
        "reviewer": args.reviewer.strip(),
        "review_note": args.review_note.strip(),
        "confirmed_human_reviewed": True,
        "attestation_kind": "self_attested_human_confirmation_not_identity_proof",
        "checkpoint_v1_sha256": manifest["checkpoint_v1_sha256"],
        "lock_manifest_sha256": report["lock_manifest_sha256"],
        "report_sha256": sha256_file(report_path),
        "candidate_sha256": report["candidate_sha256"],
        "diff_sha256": report["diff_sha256"],
        "edited_input_snapshot_sha256": sha256_file(edited_snapshot),
        "checkpoint_v2": approved.name,
        "checkpoint_v2_sha256": sha256_file(approved),
    }
    write_json(approval_path, approval)
    print(json.dumps(approval, ensure_ascii=False))
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir).resolve()
    manifest, _ = _load_and_check_run(run_dir)
    report, report_path, candidate, diff_path, edited_snapshot = _load_restore_evidence(
        run_dir, manifest
    )
    approval_path = run_artifact(run_dir, "humanization-approval.json", "approval")
    approval = load_json(approval_path)
    if approval.get("schema_version") != SCHEMA_VERSION:
        raise GuardError("humanization-approval 版本不兼容")
    if approval.get("status") != "HUMAN_APPROVED" or not approval.get(
        "confirmed_human_reviewed"
    ):
        raise GuardError("缺少有效的人工批准")
    if approval.get("checkpoint_v2") != "checkpoint-v2.md":
        raise GuardError("批准记录不得重定向 Checkpoint V2")
    approved = run_artifact(run_dir, approval.get("checkpoint_v2"), "Checkpoint V2")
    if not approved.is_file() or sha256_file(approved) != approval.get(
        "checkpoint_v2_sha256"
    ):
        raise GuardError("Checkpoint V2 缺失或哈希漂移")
    if approval.get("checkpoint_v2_sha256") != report.get("candidate_sha256"):
        raise GuardError("Checkpoint V2 与获批 candidate 不是同一文件内容")
    if sha256_file(candidate) != approval.get("candidate_sha256"):
        raise GuardError("批准记录未绑定当前 V2 candidate 文件")
    if sha256_file(diff_path) != approval.get("diff_sha256"):
        raise GuardError("批准记录未绑定当前 diff 文件")
    if sha256_file(edited_snapshot) != approval.get("edited_input_snapshot_sha256"):
        raise GuardError("批准记录未绑定当前编辑输出快照")
    if sha256_file(report_path) != approval.get("report_sha256"):
        raise GuardError("批准记录未绑定当前 humanization-report")
    if approval.get("candidate_sha256") != report.get("candidate_sha256"):
        raise GuardError("批准记录未绑定当前 V2 候选")
    if approval.get("diff_sha256") != report.get("diff_sha256"):
        raise GuardError("批准记录未绑定当前 diff")
    if approval.get("checkpoint_v1_sha256") != manifest.get("checkpoint_v1_sha256"):
        raise GuardError("批准记录未绑定当前 V1")
    if approval.get("lock_manifest_sha256") != report.get("lock_manifest_sha256"):
        raise GuardError("批准记录未绑定当前 lock manifest")
    if not isinstance(approval.get("reviewer"), str) or not approval["reviewer"].strip():
        raise GuardError("批准记录缺少审阅人声明")
    if not isinstance(approval.get("review_note"), str) or not approval[
        "review_note"
    ].strip():
        raise GuardError("批准记录缺少审阅说明")

    original, _ = read_utf8(
        run_artifact(run_dir, manifest["checkpoint_v1"], "Checkpoint V1")
    )
    final, _ = read_utf8(approved)
    if markdown_structure_signature(original) != markdown_structure_signature(final):
        raise GuardError("STRUCTURE_CHANGED: 最终 V2 的 Markdown 结构与 V1 不一致")
    if lock_signature(original) != lock_signature(final):
        raise GuardError("PROTECTED_FACT_CHANGED: 最终 V2 的事实签名与 V1 不一致")
    if markdown_markup_signature(original) != markdown_markup_signature(final):
        raise GuardError("MARKUP_CONTEXT_CHANGED: 最终 V2 的标记骨架与 V1 不一致")
    reject_new_unsafe_prose(original, final)
    result = {
        "status": "PASS",
        "checkpoint_v1_sha256": manifest["checkpoint_v1_sha256"],
        "checkpoint_v2_sha256": approval["checkpoint_v2_sha256"],
        "human_reviewer": approval["reviewer"],
        "semantic_review": "recorded_by_human_approval",
        "next": "paper_self_check_layout_and_W2",
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    """Audit an untrusted legacy rewrite without creating workflow artifacts."""

    source_path = Path(args.source).resolve()
    candidate_path = Path(args.candidate).resolve()
    if not source_path.is_file() or not candidate_path.is_file():
        raise GuardError("audit 输入文件不存在")
    source, _ = read_utf8(source_path)
    candidate, _ = read_utf8(candidate_path)
    findings: list[dict[str, Any]] = []
    if markdown_structure_signature(source) != markdown_structure_signature(candidate):
        findings.append({"code": "STRUCTURE_CHANGED", "severity": "P0"})
    if markdown_markup_signature(source) != markdown_markup_signature(candidate):
        findings.append({"code": "MARKUP_CONTEXT_CHANGED", "severity": "P0"})
    if lock_signature(source) != lock_signature(candidate):
        findings.append({"code": "PROTECTED_FACT_CHANGED", "severity": "P0"})
    personal = _new_pattern_hits(source, candidate, PERSONAL_CLAIM_RE)
    if personal:
        findings.append(
            {"code": "NEW_PERSONAL_CLAIM", "severity": "P0", "samples": personal[:5]}
        )
    wrappers = _new_pattern_hits(source, candidate, TOOL_WRAPPER_RE)
    if wrappers:
        findings.append(
            {"code": "TOOL_WRAPPER_PRESENT", "severity": "P1", "samples": wrappers[:5]}
        )
    payload = {
        "status": "FAIL" if findings else "PASS",
        "source_sha256": sha256_file(source_path),
        "candidate_sha256": sha256_file(candidate_path),
        "findings": findings,
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 2 if findings else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Freeze, mask, restore, approve, and verify a humanized Markdown paper."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    prepare = sub.add_parser("prepare", help="freeze V1 and create masked editor input")
    prepare.add_argument("--source", required=True)
    prepare.add_argument("--w1-evidence", required=True)
    prepare.add_argument("--w1-status", required=True, choices=["PASS", "FAIL", "BLOCKED"])
    prepare.add_argument("--output-dir", required=True)
    prepare.add_argument("--editor-tool", default="humanizer-zh")
    prepare.add_argument(
        "--purpose", default="改善学术表达的自然度、直接性、节奏和衔接"
    )
    prepare.add_argument(
        "--scope", default="仅编辑未锁定的散文文字；公式、数值、引用和证据关系只读"
    )
    prepare.set_defaults(func=cmd_prepare)

    restore = sub.add_parser("restore", help="restore locks and create a V2 candidate")
    restore.add_argument("--run-dir", required=True)
    restore.add_argument("--edited")
    restore.set_defaults(func=cmd_restore)

    approve = sub.add_parser("approve", help="bind an actual human review to V2")
    approve.add_argument("--run-dir", required=True)
    approve.add_argument("--reviewer", required=True)
    approve.add_argument("--review-note", required=True)
    approve.add_argument("--confirm-human-reviewed", action="store_true")
    approve.set_defaults(func=cmd_approve)

    verify = sub.add_parser("verify", help="verify the full approved chain")
    verify.add_argument("--run-dir", required=True)
    verify.set_defaults(func=cmd_verify)

    audit = sub.add_parser("audit", help="audit a legacy or untrusted rewrite")
    audit.add_argument("--source", required=True)
    audit.add_argument("--candidate", required=True)
    audit.set_defaults(func=cmd_audit)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except GuardError as exc:
        print(f"HUMANIZATION_GUARD_FAIL: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
