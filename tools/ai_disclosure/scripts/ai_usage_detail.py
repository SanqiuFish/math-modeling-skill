#!/usr/bin/env python3
"""初始化、生成、构建并审计独立的 AI 工具使用详情。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
ADOPTION_STATUSES = {
    "adopted",
    "partially_adopted",
    "not_adopted",
    "language_polishing",
}
DETAIL_FILENAME = "AI工具使用详情.pdf"
STATEMENT_FILENAME = "AI工具使用声明.txt"
PLACEHOLDER_RE = re.compile(r"【[^】]*】|\{\{[^{}]+\}\}|待填写|TBD", re.IGNORECASE)
RECORD_ID_RE = re.compile(r"^R[1-9]\d*$")
TOOL_ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOT = TOOL_ROOT.parents[1]
TEX_TEMPLATE = TOOL_ROOT / "assets" / "ai_usage_detail_template.tex"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _nonempty(value: Any) -> bool:
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def _contains_placeholder(value: Any) -> bool:
    return isinstance(value, str) and bool(PLACEHOLDER_RE.search(value))


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _safe_output(path: Path) -> Path:
    resolved = path.expanduser().resolve()
    if _is_within(resolved, SKILL_ROOT):
        raise ValueError("产物必须写入 PROJECT_ROOT，不能写入 SKILL_ROOT")
    return resolved


def empty_log(*, used_ai: bool, problem_id: str = "", paper_title: str = "") -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "contest": "cumcm",
        "edition": "2026",
        "problem_id": problem_id,
        "paper_title": paper_title,
        "used_ai": used_ai,
        "declaration_purposes": [],
        "overview": "",
        "prompting_approach": "",
        "output_handling_principles": "",
        "human_led_core": [],
        "team_responsibility_statement": "",
        "records": [],
        "notes": [],
        "updated_at": _utc_now(),
    }


def official_declaration(data: dict[str, Any]) -> str:
    if not data.get("used_ai"):
        return "本参赛队在竞赛过程中未使用任何AI工具。"
    purposes = [str(item).strip() for item in data.get("declaration_purposes", []) if str(item).strip()]
    return (
        "本参赛队在竞赛过程中使用了AI工具，主要用于"
        + "、".join(purposes)
        + "，详细使用情况见支撑材料。"
    )


def load_log(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _check_paper_declaration(data: dict[str, Any], paper_text: str, issues: list[str]) -> None:
    expected = official_declaration(data)
    declaration_index = paper_text.find(expected)
    if declaration_index < 0:
        issues.append("论文中缺少与日志一致的官方 AI 工具使用声明")
        return
    reference_positions = [
        position
        for pattern in (r"(?m)^#{1,6}\s*参考文献\s*$", r"\\section\*?\{参考文献\}", r"\\begin\{thebibliography\}")
        for match in re.finditer(pattern, paper_text)
        for position in [match.start()]
    ]
    if reference_positions and declaration_index > min(reference_positions):
        issues.append("AI 工具使用声明必须位于参考文献之前")


def validate_log(data: Any, *, paper_text: str | None = None) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return {"ok": False, "blocking_issues": ["日志根节点必须是 JSON 对象"], "warnings": []}

    if data.get("schema_version") != SCHEMA_VERSION:
        issues.append(f"schema_version 必须是 {SCHEMA_VERSION}")
    if data.get("contest") != "cumcm":
        issues.append("当前工具只实现 contest=cumcm 的规则")
    if str(data.get("edition", "")) != "2026":
        issues.append("当前工具只实现 edition=2026；其他届次必须先重新核验规则")
    for field in ("problem_id", "paper_title"):
        value = data.get(field)
        if not _nonempty(value) or _contains_placeholder(value):
            issues.append(f"{field} 缺失或仍含占位符")
    if not isinstance(data.get("used_ai"), bool):
        issues.append("used_ai 必须是 true 或 false")

    records = data.get("records")
    purposes = data.get("declaration_purposes")
    if not isinstance(records, list):
        issues.append("records 必须是数组")
        records = []
    if not isinstance(purposes, list):
        issues.append("declaration_purposes 必须是数组")
        purposes = []

    if data.get("used_ai"):
        for field in ("overview", "prompting_approach", "output_handling_principles", "team_responsibility_statement"):
            value = data.get(field)
            if not _nonempty(value) or _contains_placeholder(value):
                issues.append(f"使用 AI 时 {field} 必填且不能含占位符")
        human_led_core = data.get("human_led_core")
        if not isinstance(human_led_core, list) or not human_led_core:
            issues.append("使用 AI 时 human_led_core 必须是非空数组")
        elif any(not _nonempty(item) or _contains_placeholder(item) for item in human_led_core):
            issues.append("human_led_core 含空项或占位符")
        if not purposes:
            issues.append("使用 AI 时 declaration_purposes 不能为空")
        elif any(not _nonempty(item) or _contains_placeholder(item) for item in purposes):
            issues.append("declaration_purposes 含空项或占位符")
        if not records:
            issues.append("使用 AI 时至少需要一条真实 records 记录")
    else:
        if records:
            issues.append("used_ai=false 时 records 必须为空")
        if purposes:
            issues.append("used_ai=false 时 declaration_purposes 必须为空")

    seen_ids: set[str] = set()
    required_fields = (
        "record_id",
        "date_or_stage",
        "tool_name",
        "model_version",
        "provider",
        "purpose",
        "stage",
        "prompt_summary",
        "response_summary",
        "adoption",
        "manual_changes",
        "verification_method",
        "verification_result",
    )
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            issues.append(f"records[{index}] 必须是对象")
            continue
        record_id = str(record.get("record_id", ""))
        if not RECORD_ID_RE.fullmatch(record_id):
            issues.append(f"records[{index}] 的 record_id 必须是 R1/R2/... 格式")
        elif record_id in seen_ids:
            issues.append(f"record_id 重复: {record_id}")
        seen_ids.add(record_id)
        for field in required_fields:
            value = record.get(field)
            if not _nonempty(value) or _contains_placeholder(value):
                issues.append(f"record {record_id or index} 缺少 {field} 或仍含占位符")
        adoption = record.get("adoption")
        if adoption not in ADOPTION_STATUSES:
            issues.append(f"record {record_id or index} 的 adoption 无效: {adoption}")
        if adoption in {"adopted", "partially_adopted", "language_polishing"}:
            location = record.get("artifact_location")
            if not _nonempty(location) or _contains_placeholder(location):
                issues.append(f"record {record_id or index} 被采用时必须填写 artifact_location")
        if record.get("human_confirmed") is not True:
            issues.append(f"record {record_id or index} 尚未由参赛者确认 human_confirmed=true")

    if paper_text is not None:
        _check_paper_declaration(data, paper_text, issues)

    return {
        "ok": not issues,
        "detail_required": bool(data.get("used_ai")),
        "expected_declaration": official_declaration(data),
        "blocking_issues": issues,
        "warnings": warnings,
        "record_count": len(records),
    }


def _markdown_cell(value: Any) -> str:
    return str(value or "").replace("|", "\\|").replace("\r\n", "<br>").replace("\n", "<br>")


def _latex_escape(value: Any) -> str:
    mapping = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
    }
    return "".join(r"\newline " if char == "\n" else mapping.get(char, char) for char in str(value or ""))


def _adoption_zh(status: str) -> str:
    return {
        "adopted": "采纳",
        "partially_adopted": "部分采纳",
        "not_adopted": "未采纳",
        "language_polishing": "语言润色",
    }.get(status, status)


def _unique_tools(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    tools: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for record in records:
        key = (str(record["tool_name"]), str(record["model_version"]), str(record["provider"]))
        if key in seen:
            continue
        seen.add(key)
        purposes = sorted({
            str(item["purpose"])
            for item in records
            if (str(item["tool_name"]), str(item["model_version"]), str(item["provider"])) == key
        })
        tools.append({"tool_name": key[0], "model_version": key[1], "provider": key[2], "purposes": "；".join(purposes)})
    return tools


def render_markdown(data: dict[str, Any]) -> str:
    records = data["records"]
    tools = _unique_tools(records)
    lines = [
        "# 全国大学生数学建模竞赛 AI 工具使用详情",
        "",
        f"- 赛题编号：{data['problem_id']}",
        f"- 论文题目：{data['paper_title']}",
        "",
        "## 目录",
        "",
        "1. AI 工具使用概述",
        "2. AI 工具基本信息",
        "3. 具体使用目的与环节",
        "4. 主要提示方式与使用过程",
        "5. AI 输出的采纳、人工修改与核验",
        "6. 人工主导与责任说明",
        "7. 典型交互示例",
        "",
        "## 一、AI 工具使用概述",
        "",
        data["overview"],
        "",
        "论文中的 AI 工具使用声明：",
        "",
        f"> {official_declaration(data)}",
        "",
        "## 二、AI 工具基本信息",
        "",
        "| 序号 | 工具名称 | 版本或型号 | 服务提供方 | 主要用途 |",
        "|---:|---|---|---|---|",
    ]
    for index, tool in enumerate(tools, start=1):
        lines.append(
            f"| {index} | {_markdown_cell(tool['tool_name'])} | {_markdown_cell(tool['model_version'])} | "
            f"{_markdown_cell(tool['provider'])} | {_markdown_cell(tool['purposes'])} |"
        )
    lines.extend([
        "",
        "## 三、具体使用目的与环节",
        "",
        "### 3.1 使用目的",
        "",
    ])
    lines.extend(f"- {item}" for item in data["declaration_purposes"])
    lines.extend(["", "### 3.2 使用环节", ""])
    lines.extend(f"- {record['record_id']}：{record['stage']}——{record['purpose']}" for record in records)
    lines.extend(["", "### 3.3 未使用 AI 的核心环节", ""])
    lines.extend(f"- {item}" for item in data["human_led_core"])
    lines.extend([
        "",
        "## 四、主要提示方式与使用过程",
        "",
        "### 4.1 提示方式",
        "",
        data["prompting_approach"],
        "",
        "### 4.2 使用过程",
        "",
    ])
    lines.extend(
        f"- {record['record_id']}：输入与提示——{record['prompt_summary']}；AI 输出——{record['response_summary']}；"
        f"人工动作——{record['manual_changes']}；核验结果——{record['verification_result']}。"
        for record in records
    )
    lines.extend([
        "",
        "### 4.3 输出处理原则",
        "",
        data["output_handling_principles"],
        "",
        "## 五、AI 输出的采纳、人工修改与核验",
        "",
        "| 编号 | AI 输出摘要 | 采纳情况 | 人工修改 | 核验方法与结果 | 对应位置 |",
        "|---|---|---|---|---|---|",
    ])
    for record in records:
        verification = f"{record['verification_method']}；{record['verification_result']}"
        lines.append(
            f"| {record['record_id']} | {_markdown_cell(record['response_summary'])} | {_adoption_zh(record['adoption'])} | "
            f"{_markdown_cell(record['manual_changes'])} | {_markdown_cell(verification)} | "
            f"{_markdown_cell(record.get('artifact_location', '未进入成果'))} |"
        )
    lines.extend([
        "",
        "## 六、人工主导与责任说明",
        "",
        data["team_responsibility_statement"],
        "",
        "## 七、典型交互示例",
        "",
    ])
    for record in records:
        lines.extend([
            f"### {record['record_id']} {record['purpose']}",
            "",
            f"- 基本信息：{record['date_or_stage']}；{record['tool_name']}；{record['model_version']}；{record['stage']}。",
            f"- 主要提示词：{record.get('prompt_excerpt') or record['prompt_summary']}",
            f"- AI 回复摘要：{record['response_summary']}",
            f"- 人工处理与核验：{record['manual_changes']}；{record['verification_method']}；{record['verification_result']}；"
            f"对应位置：{record.get('artifact_location') or '未进入成果'}。",
            "",
        ])
    return "\n".join(lines).rstrip() + "\n"


def _latex_itemize(items: list[Any]) -> str:
    return "\\begin{itemize}\n" + "\n".join(f"\\item {_latex_escape(item)}" for item in items) + "\n\\end{itemize}"


def render_latex(data: dict[str, Any]) -> str:
    records = data["records"]
    tools = _unique_tools(records)
    tool_rows = "\n".join(
        f"{index} & {_latex_escape(tool['tool_name'])} & {_latex_escape(tool['model_version'])} & "
        f"{_latex_escape(tool['provider'])} & {_latex_escape(tool['purposes'])} \\\\"
        for index, tool in enumerate(tools, start=1)
    )
    record_rows = "\n".join(
        f"{_latex_escape(record['record_id'])} & {_latex_escape(record['response_summary'])} & "
        f"{_latex_escape(_adoption_zh(record['adoption']))} & {_latex_escape(record['manual_changes'])} & "
        f"{_latex_escape(record['verification_method'] + '；' + record['verification_result'])} & "
        f"{_latex_escape(record.get('artifact_location') or '未进入成果')} \\\\"
        for record in records
    )
    interactions = []
    for record in records:
        interactions.extend([
            f"\\subsection{{交互记录 {_latex_escape(record['record_id'])}：{_latex_escape(record['purpose'])}}}",
            "\\subsubsection{基本信息}",
            _latex_escape(f"{record['date_or_stage']}；{record['tool_name']}；{record['model_version']}；{record['stage']}。"),
            "\\subsubsection{主要提示词}",
            _latex_escape(record.get("prompt_excerpt") or record["prompt_summary"]),
            "\\subsubsection{AI 回复摘要}",
            _latex_escape(record["response_summary"]),
            "\\subsubsection{人工处理与核验}",
            _latex_escape(
                f"{record['manual_changes']}；{record['verification_method']}；{record['verification_result']}；"
                f"对应位置：{record.get('artifact_location') or '未进入成果'}。"
            ),
        ])
    process_summary = _latex_itemize([
        f"{record['record_id']}：输入与提示——{record['prompt_summary']}；AI 输出——{record['response_summary']}；"
        f"人工动作——{record['manual_changes']}；核验结果——{record['verification_result']}。"
        for record in records
    ])
    replacements = {
        "PROBLEM_ID": _latex_escape(data["problem_id"]),
        "PAPER_TITLE": _latex_escape(data["paper_title"]),
        "EDITION": _latex_escape(data["edition"]),
        "OVERVIEW": _latex_escape(data["overview"]),
        "DECLARATION": _latex_escape(official_declaration(data)),
        "TOOL_ROWS": tool_rows,
        "PURPOSES": _latex_itemize(data["declaration_purposes"]),
        "STAGES": _latex_itemize([f"{record['record_id']}：{record['stage']}——{record['purpose']}" for record in records]),
        "HUMAN_LED_CORE": _latex_itemize(data["human_led_core"]),
        "PROMPTING_APPROACH": _latex_escape(data["prompting_approach"]),
        "PROCESS_SUMMARY": process_summary,
        "OUTPUT_HANDLING": _latex_escape(data["output_handling_principles"]),
        "RECORD_ROWS": record_rows,
        "RESPONSIBILITY": _latex_escape(data["team_responsibility_statement"]),
        "INTERACTIONS": "\n\n".join(interactions),
    }
    rendered = TEX_TEMPLATE.read_text(encoding="utf-8")
    for key, value in replacements.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    if re.search(r"\{\{[^{}]+\}\}", rendered):
        raise ValueError("LaTeX 模板仍有未替换占位符")
    return rendered


def _write_text(path: Path, content: str, *, force: bool) -> None:
    if path.exists() and not force:
        raise FileExistsError(f"已存在，未覆盖: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(content, encoding="utf-8", newline="\n")
    os.replace(temporary, path)


def render_files(data: dict[str, Any], output_dir: Path, *, force: bool) -> dict[str, Path]:
    output_dir = _safe_output(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    statement = output_dir / STATEMENT_FILENAME
    _write_text(statement, official_declaration(data) + "\n", force=force)
    outputs = {"statement": statement}
    if not data["used_ai"]:
        return outputs
    markdown = output_dir / "AI工具使用详情.md"
    latex = output_dir / "AI工具使用详情.tex"
    _write_text(markdown, render_markdown(data), force=force)
    _write_text(latex, render_latex(data), force=force)
    outputs.update({"markdown": markdown, "latex": latex})
    return outputs


def _extract_pdf_text(pdf_path: Path) -> tuple[str, int]:
    pages = 0
    text = ""
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(pdf_path))
        pages = len(reader.pages)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except (ImportError, OSError, ValueError):
        pass
    if len(text.strip()) < 20 and shutil.which("pdftotext"):
        result = subprocess.run(
            ["pdftotext", str(pdf_path), "-"],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode == 0:
            text = result.stdout
    return text, pages


def audit_pdf(
    data: dict[str, Any],
    pdf_path: Path,
    *,
    paper_text: str | None = None,
    log_path: Path | None = None,
    require_manifest: bool = True,
) -> dict[str, Any]:
    report = validate_log(data, paper_text=paper_text)
    issues = list(report["blocking_issues"])
    if not data.get("used_ai"):
        issues.append("used_ai=false 时不应存在 AI工具使用详情.pdf")
    if pdf_path.name != DETAIL_FILENAME:
        issues.append(f"PDF 文件名必须精确为 {DETAIL_FILENAME}")
    if not pdf_path.is_file():
        issues.append(f"PDF 不存在: {pdf_path}")
        return {**report, "ok": False, "blocking_issues": issues, "pdf_pages": 0}
    text, pages = _extract_pdf_text(pdf_path)
    if pages < 1:
        issues.append("PDF 页数无效或无法读取")
    compact_text = re.sub(r"\s+", "", text)
    required_text = [
        "AI工具使用详情",
        str(data.get("problem_id", "")),
        str(data.get("paper_title", "")),
        "AI工具使用概述",
        "AI工具基本信息",
        "具体使用目的与环节",
        "主要提示方式与使用过程",
        "AI输出的采纳、人工修改与核验",
        "人工主导与责任说明",
        "典型交互示例",
    ] + [str(record.get("record_id", "")) for record in data.get("records", [])]
    for item in required_text:
        if item and re.sub(r"\s+", "", item) not in compact_text:
            issues.append(f"PDF 文本中缺少: {item}")
    if PLACEHOLDER_RE.search(text):
        issues.append("PDF 中仍有占位符")

    manifest_path = pdf_path.with_suffix(".build.json")
    if require_manifest and not manifest_path.is_file():
        issues.append("缺少 AI工具使用详情.build.json")
    elif require_manifest:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("pdf_sha256") != _sha256(pdf_path):
                issues.append("PDF 与构建清单哈希不一致")
            if log_path is not None and manifest.get("log_sha256") != _sha256(log_path):
                issues.append("AI 使用日志在构建后发生漂移")
        except (OSError, json.JSONDecodeError):
            issues.append("构建清单无法读取")
    return {
        **report,
        "ok": not issues,
        "blocking_issues": issues,
        "pdf_pages": pages,
        "pdf_path": str(pdf_path),
    }


def command_init(args: argparse.Namespace) -> int:
    output = _safe_output(Path(args.output))
    if output.exists() and not args.force:
        print(f"已存在，未覆盖: {output}")
        return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    data = empty_log(used_ai=args.used_ai == "yes", problem_id=args.problem_id, paper_title=args.paper_title)
    _write_text(output, json.dumps(data, ensure_ascii=False, indent=2) + "\n", force=args.force)
    print(output)
    return 0


def command_validate(args: argparse.Namespace) -> int:
    try:
        data = load_log(Path(args.log).expanduser().resolve())
        paper_text = Path(args.paper).read_text(encoding="utf-8") if args.paper else None
        report = validate_log(data, paper_text=paper_text)
    except (OSError, json.JSONDecodeError) as error:
        report = {"ok": False, "blocking_issues": [str(error)], "warnings": []}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def command_render(args: argparse.Namespace) -> int:
    try:
        data = load_log(Path(args.log).expanduser().resolve())
        report = validate_log(data)
        if not report["ok"]:
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 1
        outputs = render_files(data, Path(args.output_dir), force=args.force)
        print(json.dumps({key: str(value) for key, value in outputs.items()}, ensure_ascii=False, indent=2))
        if not data["used_ai"]:
            print("未使用 AI：已生成论文声明，不应生成 AI工具使用详情.pdf")
        return 0
    except (OSError, ValueError, FileExistsError, json.JSONDecodeError) as error:
        print(str(error))
        return 1


def command_build(args: argparse.Namespace) -> int:
    log_path = Path(args.log).expanduser().resolve()
    output = _safe_output(Path(args.output))
    if output.name != DETAIL_FILENAME:
        print(f"PDF 文件名必须精确为 {DETAIL_FILENAME}")
        return 1
    try:
        data = load_log(log_path)
        paper_text = Path(args.paper).read_text(encoding="utf-8") if args.paper else None
        report = validate_log(data, paper_text=paper_text)
        if not report["ok"]:
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 1
        if not data["used_ai"]:
            print("未使用 AI，不应构建 AI工具使用详情.pdf")
            return 1
        if shutil.which(args.engine) is None:
            print(f"未找到 LaTeX 引擎: {args.engine}")
            return 1
        source_dir = Path(args.source_dir).expanduser().resolve() if args.source_dir else log_path.parent / "ai_disclosure"
        sources = render_files(data, source_dir, force=args.force)
        source_tex = sources["latex"]
        if output.exists() and not args.force:
            print(f"已存在，未覆盖: {output}")
            return 2
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="ai-usage-detail-") as tmp:
            tmp_dir = Path(tmp)
            tmp_tex = tmp_dir / "AI工具使用详情.tex"
            shutil.copy2(source_tex, tmp_tex)
            final_engine_output = ""
            for _ in range(2):
                command = [args.engine, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", tmp_tex.name]
                result = subprocess.run(
                    command,
                    cwd=tmp_dir,
                    check=False,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=args.timeout,
                )
                if result.returncode != 0:
                    print(result.stdout[-4000:])
                    print(result.stderr[-4000:])
                    return 1
                final_engine_output = result.stdout + "\n" + result.stderr
            blocking_warnings = ("Missing character:", "Overfull \\hbox", "undefined references")
            warning_hits = [token for token in blocking_warnings if token in final_engine_output]
            if warning_hits:
                print("LaTeX 构建包含阻断预警: " + ", ".join(warning_hits))
                print(final_engine_output[-4000:])
                return 1
            built_pdf = tmp_tex.with_suffix(".pdf")
            if not built_pdf.is_file():
                print("XeLaTeX 未生成 PDF")
                return 1
            preflight = audit_pdf(
                data,
                built_pdf,
                paper_text=paper_text,
                log_path=log_path,
                require_manifest=False,
            )
            if not preflight["ok"]:
                print(json.dumps(preflight, ensure_ascii=False, indent=2))
                return 1
            temporary_pdf = output.with_name("." + output.name + ".tmp")
            shutil.copy2(built_pdf, temporary_pdf)
            os.replace(temporary_pdf, output)
        manifest_path = output.with_suffix(".build.json")
        manifest = {
            "schema_version": "1.0",
            "created_at": _utc_now(),
            "log_path": str(log_path),
            "log_sha256": _sha256(log_path),
            "source_tex_path": str(source_tex),
            "source_tex_sha256": _sha256(source_tex),
            "source_markdown_path": str(sources["markdown"]),
            "source_markdown_sha256": _sha256(sources["markdown"]),
            "statement_path": str(sources["statement"]),
            "statement_sha256": _sha256(sources["statement"]),
            "pdf_path": str(output),
            "pdf_sha256": _sha256(output),
            "engine": args.engine,
            "no_shell_escape": True,
        }
        _write_text(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", force=True)
        audit = audit_pdf(data, output, paper_text=paper_text, log_path=log_path)
        print(json.dumps(audit, ensure_ascii=False, indent=2))
        return 0 if audit["ok"] else 1
    except (OSError, ValueError, FileExistsError, json.JSONDecodeError, subprocess.TimeoutExpired) as error:
        print(str(error))
        return 1


def command_audit(args: argparse.Namespace) -> int:
    try:
        log_path = Path(args.log).expanduser().resolve()
        data = load_log(log_path)
        paper_text = Path(args.paper).read_text(encoding="utf-8") if args.paper else None
        report = audit_pdf(
            data,
            Path(args.pdf).expanduser().resolve(),
            paper_text=paper_text,
            log_path=log_path,
        )
    except (OSError, json.JSONDecodeError) as error:
        report = {"ok": False, "blocking_issues": [str(error)], "warnings": []}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CUMCM 2026 独立 AI 工具使用详情")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="初始化 AI 使用日志")
    init_parser.add_argument("--output", default="state/ai_usage_log.json")
    init_parser.add_argument("--used-ai", choices=("yes", "no"), required=True)
    init_parser.add_argument("--problem-id", default="")
    init_parser.add_argument("--paper-title", default="")
    init_parser.add_argument("--force", action="store_true")
    init_parser.set_defaults(handler=command_init)

    validate_parser = subparsers.add_parser("validate", help="校验日志及可选论文声明")
    validate_parser.add_argument("log")
    validate_parser.add_argument("--paper")
    validate_parser.set_defaults(handler=command_validate)

    render_parser = subparsers.add_parser("render", help="生成声明、Markdown 与 LaTeX")
    render_parser.add_argument("log")
    render_parser.add_argument("--output-dir", required=True)
    render_parser.add_argument("--force", action="store_true")
    render_parser.set_defaults(handler=command_render)

    build_pdf_parser = subparsers.add_parser("build", help="构建并初审独立 PDF")
    build_pdf_parser.add_argument("log")
    build_pdf_parser.add_argument("--output", required=True)
    build_pdf_parser.add_argument("--source-dir")
    build_pdf_parser.add_argument("--paper")
    build_pdf_parser.add_argument("--engine", default="xelatex")
    build_pdf_parser.add_argument("--timeout", type=int, default=120)
    build_pdf_parser.add_argument("--force", action="store_true")
    build_pdf_parser.set_defaults(handler=command_build)

    audit_parser = subparsers.add_parser("audit", help="审计 PDF、日志、声明和构建哈希")
    audit_parser.add_argument("log")
    audit_parser.add_argument("pdf")
    audit_parser.add_argument("--paper")
    audit_parser.set_defaults(handler=command_audit)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
