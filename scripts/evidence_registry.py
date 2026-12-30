#!/usr/bin/env python3
"""初始化并校验数学建模项目的轻量证据登记表。"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
RESULT_STATUSES = {"raw", "computed", "checked", "paper_ready", "blocked", "superseded"}
CLAIM_STATUSES = {"candidate", "paper_ready", "blocked", "superseded"}
FIGURE_STATUSES = {"candidate", "checked", "paper_ready", "blocked", "superseded"}
FINDING_STATUSES = {"open", "resolved", "accepted"}


def empty_registry() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "results": [],
        "claims": [],
        "figures": [],
        "consistency_findings": [],
    }


def _nonempty(value: Any) -> bool:
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def _index(records: Any, id_field: str, collection: str, issues: list[str]) -> dict[str, dict]:
    if not isinstance(records, list):
        issues.append(f"{collection} 必须是数组")
        return {}
    indexed: dict[str, dict] = {}
    for position, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            issues.append(f"{collection}[{position}] 必须是对象")
            continue
        record_id = record.get(id_field)
        if not _nonempty(record_id):
            issues.append(f"{collection}[{position}] 缺少 {id_field}")
            continue
        record_id = str(record_id)
        if record_id in indexed:
            issues.append(f"{collection} 中 {id_field}={record_id} 重复")
            continue
        indexed[record_id] = record
    return indexed


def validate_registry(data: Any) -> dict[str, Any]:
    issues: list[str] = []
    warnings: list[str] = []
    if not isinstance(data, dict):
        return {"ok": False, "blocking_issues": ["根节点必须是 JSON 对象"], "warnings": []}
    if data.get("schema_version") != SCHEMA_VERSION:
        issues.append(f"schema_version 必须是 {SCHEMA_VERSION}")

    results = _index(data.get("results"), "result_id", "results", issues)
    claims = _index(data.get("claims"), "claim_id", "claims", issues)
    figures = _index(data.get("figures"), "figure_id", "figures", issues)
    findings = _index(
        data.get("consistency_findings"),
        "finding_id",
        "consistency_findings",
        issues,
    )

    for result_id, result in results.items():
        status = result.get("validation_status")
        if status not in RESULT_STATUSES:
            issues.append(f"result {result_id} 的 validation_status 无效: {status}")
        if status == "paper_ready":
            for field in ("metric", "value", "unit", "scenario", "source_path"):
                if not _nonempty(result.get(field)):
                    issues.append(f"paper_ready result {result_id} 缺少 {field}")
            if result.get("source_type", "computed") == "computed" and not _nonempty(result.get("run_id")):
                issues.append(f"计算型 paper_ready result {result_id} 缺少 run_id")
        frozen_at = result.get("frozen_at")
        superseded_by = result.get("superseded_by")
        if superseded_by:
            if not frozen_at:
                issues.append(f"result {result_id} 设置 superseded_by 前必须先冻结")
            if superseded_by == result_id or superseded_by not in results:
                issues.append(f"result {result_id} 的 superseded_by 不存在或指向自身")

    evidence_status = {
        **{key: value.get("validation_status") for key, value in results.items()},
        **{key: value.get("validation_status") for key, value in figures.items()},
    }
    normalized_evidence: dict[str, list[str]] = {}
    for claim_id, claim in claims.items():
        status = claim.get("status")
        if status not in CLAIM_STATUSES:
            issues.append(f"claim {claim_id} 的 status 无效: {status}")
        evidence_ids = claim.get("evidence_ids", [])
        if not isinstance(evidence_ids, list):
            issues.append(f"claim {claim_id} 的 evidence_ids 必须是数组")
            evidence_ids = []
        elif any(not isinstance(item, str) or not item.strip() for item in evidence_ids):
            issues.append(f"claim {claim_id} 的 evidence_ids 必须包含非空字符串 ID")
            evidence_ids = [item for item in evidence_ids if isinstance(item, str) and item.strip()]
        normalized_evidence[claim_id] = evidence_ids
        if status == "paper_ready" and not evidence_ids:
            issues.append(f"paper_ready claim {claim_id} 没有 evidence_ids")
        for evidence_id in evidence_ids:
            if evidence_id not in evidence_status:
                issues.append(f"claim {claim_id} 引用了不存在的证据 {evidence_id}")
            elif status == "paper_ready" and evidence_status[evidence_id] != "paper_ready":
                issues.append(f"paper_ready claim {claim_id} 引用了未就绪证据 {evidence_id}")

    for figure_id, figure in figures.items():
        status = figure.get("validation_status")
        if status not in FIGURE_STATUSES:
            issues.append(f"figure {figure_id} 的 validation_status 无效: {status}")
        claim_id = figure.get("claim_id")
        if claim_id and claim_id not in claims:
            issues.append(f"figure {figure_id} 引用了不存在的 claim {claim_id}")
        if status == "paper_ready":
            for field in ("path", "claim_id", "source_table", "source_script"):
                if not _nonempty(figure.get(field)):
                    issues.append(f"paper_ready figure {figure_id} 缺少 {field}")

    open_high_findings: list[str] = []
    for finding_id, finding in findings.items():
        status = finding.get("status")
        severity = finding.get("severity")
        if status not in FINDING_STATUSES:
            issues.append(f"finding {finding_id} 的 status 无效: {status}")
        if severity not in {"P0", "P1", "P2", "P3"}:
            issues.append(f"finding {finding_id} 的 severity 无效: {severity}")
        if severity in {"P0", "P1"} and status == "open":
            open_high_findings.append(finding_id)
    if open_high_findings:
        issues.append("存在未关闭的 P0/P1 一致性问题: " + ", ".join(open_high_findings))

    cited_results = {
        evidence_id
        for evidence_ids in normalized_evidence.values()
        for evidence_id in evidence_ids
        if evidence_id in results
    }
    for result_id in sorted(cited_results):
        result = results[result_id]
        if result.get("validation_status") == "paper_ready" and not result.get("frozen_at"):
            issues.append(f"paper_ready result {result_id} 已被主张引用但尚未填写 frozen_at")

    return {
        "ok": not issues,
        "blocking_issues": issues,
        "warnings": warnings,
        "counts": {
            "results": len(results),
            "claims": len(claims),
            "figures": len(figures),
            "consistency_findings": len(findings),
        },
    }


def load_registry(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def command_init(args: argparse.Namespace) -> int:
    output = Path(args.output).expanduser().resolve()
    if output.exists() and not args.force:
        print(f"已存在，未覆盖: {output}")
        return 2
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(empty_registry(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(output)
    return 0


def command_validate(args: argparse.Namespace) -> int:
    path = Path(args.registry).expanduser().resolve()
    try:
        report = validate_registry(load_registry(path))
    except (OSError, json.JSONDecodeError) as error:
        report = {"ok": False, "blocking_issues": [str(error)], "warnings": []}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="数学建模轻量证据登记表")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="创建空登记表")
    init_parser.add_argument("--output", default="state/evidence_registry.json")
    init_parser.add_argument("--force", action="store_true")
    init_parser.set_defaults(handler=command_init)

    validate_parser = subparsers.add_parser("validate", help="校验登记表")
    validate_parser.add_argument("registry")
    validate_parser.set_defaults(handler=command_validate)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
