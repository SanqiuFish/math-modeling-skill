import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "humanization_guard.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(SCRIPT), *args],
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=False,
    )


class HumanizationGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.source = self.base / "paper.md"
        self.w1 = self.base / "w1.md"
        self.source.write_text(
            "# 面向调度的研究\n\n"
            "## 摘要\n\n"
            "- **H1** 任务须在第 2406 小时前完成。\n"
            "- **H2** 碳排放只计电网购电[1]。\n\n"
            "此外，模型在 538 个任务上把峰值降至 47.4%，结果见图 2[1]。"
            "目标函数为 $J=2x+1$，数据来自 `results.csv`。\n\n"
            "| 方案 | 成本 |\n|---|---:|\n| A | 4.528 亿元 |\n\n"
            "## 参考文献\n\n[1] Example. DOI:10.1000/test.\n",
            encoding="utf-8",
        )
        self.w1.write_text("W1 PASS：摘要数值绑定 results.csv。\n", encoding="utf-8")
        self.run_dir = self.base / "run-001"

    def tearDown(self):
        self.temp.cleanup()

    def prepare(self):
        result = run_cli(
            "prepare",
            "--source",
            str(self.source),
            "--w1-evidence",
            str(self.w1),
            "--w1-status",
            "PASS",
            "--output-dir",
            str(self.run_dir),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def restore_unchanged_and_approve(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        (self.run_dir / "humanize-output.md").write_text(masked, encoding="utf-8")
        restored = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(restored.returncode, 0, restored.stderr)
        approved = run_cli(
            "approve",
            "--run-dir",
            str(self.run_dir),
            "--reviewer",
            "测试参赛者",
            "--review-note",
            "仅用于自动化测试的人工确认声明",
            "--confirm-human-reviewed",
        )
        self.assertEqual(approved.returncode, 0, approved.stderr)

    def test_round_trip_and_human_approval_chain(self):
        self.prepare()
        manifest = json.loads(
            (self.run_dir / "humanization-lock.json").read_text(encoding="utf-8")
        )
        for category in (
            "heading",
            "list_marker",
            "claim_polarity",
            "number",
            "inline_math",
            "citation",
            "table_row",
            "reference_section",
        ):
            self.assertIn(category, manifest["lock_categories"])
        handoff = (self.run_dir / "人文化交接单.md").read_text(encoding="utf-8")
        self.assertNotIn("{{", handoff)
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked.replace("此外，模型在", "模型在").replace("结果见", "对应结果见")
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")

        restored = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(restored.returncode, 0, restored.stderr)
        candidate = (self.run_dir / "checkpoint-v2-candidate.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("538 个任务", candidate)
        self.assertIn("47.4%", candidate)
        self.assertIn("$J=2x+1$", candidate)
        self.assertIn("4.528 亿元", candidate)

        approval = run_cli(
            "approve",
            "--run-dir",
            str(self.run_dir),
            "--reviewer",
            "测试参赛者",
            "--review-note",
            "逐段核对语义与证据关系",
            "--confirm-human-reviewed",
        )
        self.assertEqual(approval.returncode, 0, approval.stderr)
        verified = run_cli("verify", "--run-dir", str(self.run_dir))
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertEqual(json.loads(verified.stdout)["status"], "PASS")

    def test_missing_placeholder_is_rejected(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked.replace("@@HLOCK_000001@@", "", 1)
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertIn("占位符校验失败", result.stderr)

    def test_reordered_placeholder_is_rejected(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        tokens = list(dict.fromkeys(__import__("re").findall(r"@@HLOCK_\d{6}@@", masked)))
        self.assertGreaterEqual(len(tokens), 2)
        edited = masked.replace(tokens[0], "@@TEMP@@", 1)
        edited = edited.replace(tokens[1], tokens[0], 1).replace("@@TEMP@@", tokens[1], 1)
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertIn("顺序发生变化", result.stderr)

    def test_new_number_is_rejected(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked + "\n新增实验有 99 个样本。\n"
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertIn("新增、删除或改变", result.stderr)

    def test_structure_change_is_rejected(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked.replace("\n@@HLOCK_", " @@HLOCK_", 1)
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertRegex(result.stderr, r"(?:STRUCTURE_CHANGED|PROTECTED_FACT_CHANGED)")

    def test_new_personal_claim_is_rejected(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked + "\n从笔者的研究经验来看，该方法更可靠。\n"
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertIn("NEW_PERSONAL_CLAIM", result.stderr)

    def test_tool_wrapper_is_rejected(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked + "\n## 改写后\n\n修改摘要\n"
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertIn("TOOL_WRAPPER_PRESENT", result.stderr)

    def test_approve_requires_explicit_human_confirmation(self):
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        (self.run_dir / "humanize-output.md").write_text(masked, encoding="utf-8")
        restored = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(restored.returncode, 0, restored.stderr)
        result = run_cli(
            "approve",
            "--run-dir",
            str(self.run_dir),
            "--reviewer",
            "测试参赛者",
            "--review-note",
            "已检查",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("--confirm-human-reviewed", result.stderr)

    def test_legacy_audit_reports_structure_personal_claim_and_wrapper(self):
        candidate = self.base / "legacy.txt"
        candidate.write_text(
            "# 面向调度的研究\n\n## 改写后\n\n"
            "从笔者的研究经验来看，模型有 99 个样本。\n\n修改摘要\n",
            encoding="utf-8",
        )
        result = run_cli(
            "audit", "--source", str(self.source), "--candidate", str(candidate)
        )
        self.assertEqual(result.returncode, 2)
        payload = json.loads(result.stdout)
        codes = {item["code"] for item in payload["findings"]}
        self.assertIn("STRUCTURE_CHANGED", codes)
        self.assertIn("NEW_PERSONAL_CLAIM", codes)
        self.assertIn("TOOL_WRAPPER_PRESENT", codes)

    def test_snapshot_drift_and_overwrite_are_rejected(self):
        self.prepare()
        second = run_cli(
            "prepare",
            "--source",
            str(self.source),
            "--w1-evidence",
            str(self.w1),
            "--w1-status",
            "PASS",
            "--output-dir",
            str(self.run_dir),
        )
        self.assertEqual(second.returncode, 2)
        checkpoint = self.run_dir / "checkpoint-v1.md"
        checkpoint.write_text(checkpoint.read_text(encoding="utf-8") + "漂移", encoding="utf-8")
        result = run_cli("verify", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 2)
        self.assertIn("哈希漂移", result.stderr)

    def test_w1_must_pass(self):
        result = run_cli(
            "prepare",
            "--source",
            str(self.source),
            "--w1-evidence",
            str(self.w1),
            "--w1-status",
            "FAIL",
            "--output-dir",
            str(self.run_dir),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("W1=PASS", result.stderr)

    def test_w1_evidence_cannot_claim_fail_while_argument_claims_pass(self):
        self.w1.write_text("STATUS: FAIL\n尚未完成独立验收。\n", encoding="utf-8")
        result = run_cli(
            "prepare",
            "--source",
            str(self.source),
            "--w1-evidence",
            str(self.w1),
            "--w1-status",
            "PASS",
            "--output-dir",
            str(self.run_dir),
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("W1 证据", result.stderr)

    def test_chinese_adjacent_numbers_are_fully_locked_and_audited(self):
        self.source.write_text(
            "# 结果\n\n模型x1的RMSE基于样本共538个，准确率为47.4%，年份为2026年，速度为2.5m/s。\n",
            encoding="utf-8",
        )
        self.prepare()
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        self.assertNotIn("538", masked)
        self.assertNotIn("47.4", masked)
        self.assertNotIn("2026", masked)
        self.assertNotIn("x1", masked)
        self.assertNotIn("RMSE", masked)
        self.assertNotIn("2.5m/s", masked)
        edited = masked.replace("样本共", "样本共999个，并另有88.4%的记录；")
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        restored = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(restored.returncode, 2)
        self.assertIn("PROTECTED_FACT_CHANGED", restored.stderr)

        candidate = self.base / "candidate.md"
        candidate.write_text(
            "# 结果\n\n样本共999个，准确率为88.4%，年份为2025年。\n",
            encoding="utf-8",
        )
        audited = run_cli(
            "audit", "--source", str(self.source), "--candidate", str(candidate)
        )
        self.assertEqual(audited.returncode, 2)
        codes = {item["code"] for item in json.loads(audited.stdout)["findings"]}
        self.assertIn("PROTECTED_FACT_CHANGED", codes)

    def test_placeholder_cannot_be_hidden_or_reinterpreted_by_markup(self):
        wrappers = (
            ("<!-- ", " -->"),
            ("~~", "~~"),
            ("`", "`"),
            ("[", "](https://example.com)"),
            ("<span hidden>", "</span>"),
            ("<? ", " ?>"),
            ("<?\n", "\n?>"),
            ("\\phantom{", "}"),
            ("^", "^"),
            ("~", "~"),
        )
        for index, (prefix, suffix) in enumerate(wrappers, start=1):
            with self.subTest(prefix=prefix):
                self.run_dir = self.base / f"markup-{index}"
                self.prepare()
                manifest = json.loads(
                    (self.run_dir / "humanization-lock.json").read_text(encoding="utf-8")
                )
                numeric = next(
                    item["token"]
                    for item in manifest["locks"]
                    if item["category"] == "number"
                )
                masked = (self.run_dir / "humanize-input.md").read_text(
                    encoding="utf-8"
                )
                edited = masked.replace(numeric, f"{prefix}{numeric}{suffix}", 1)
                (self.run_dir / "humanize-output.md").write_text(
                    edited, encoding="utf-8"
                )
                result = run_cli("restore", "--run-dir", str(self.run_dir))
                self.assertEqual(result.returncode, 2)
                if "\n" in prefix or "\n" in suffix:
                    self.assertRegex(
                        result.stderr, r"(?:MARKUP_CONTEXT_CHANGED|STRUCTURE_CHANGED)"
                    )
                else:
                    self.assertIn("MARKUP_CONTEXT_CHANGED", result.stderr)

    def test_commonmark_heading_and_pipe_table_changes_are_rejected(self):
        self.source.write_text(
            "# 结果\n\n方案 | 说明\n---|---\n甲 | 稳健\n乙 | 快速\n\n结论如下。\n",
            encoding="utf-8",
        )
        self.prepare()
        manifest = json.loads(
            (self.run_dir / "humanization-lock.json").read_text(encoding="utf-8")
        )
        table_token = next(
            item["token"] for item in manifest["locks"] if item["text"] == "乙 | 快速"
        )
        masked = (self.run_dir / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked.replace(table_token, "", 1)
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        removed_row = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(removed_row.returncode, 2)

        second = self.base / "heading-run"
        prepared = run_cli(
            "prepare",
            "--source",
            str(self.source),
            "--w1-evidence",
            str(self.w1),
            "--w1-status",
            "PASS",
            "--output-dir",
            str(second),
        )
        self.assertEqual(prepared.returncode, 0, prepared.stderr)
        masked = (second / "humanize-input.md").read_text(encoding="utf-8")
        edited = masked.replace("结论如下。", "   ## 结论如下。")
        (second / "humanize-output.md").write_text(edited, encoding="utf-8")
        heading = run_cli("restore", "--run-dir", str(second))
        self.assertEqual(heading.returncode, 2)
        self.assertIn("STRUCTURE_CHANGED", heading.stderr)

        for index, replacement in enumerate(
            (
                "结论如下。\n---",
                "> 结论如下。",
                "    结论如下。",
                "     结论如下。",
                "        结论如下。",
                "\t 结论如下。",
                "结论如下。\n\n---",
            ),
            start=1,
        ):
            with self.subTest(replacement=replacement):
                run_dir = self.base / f"extra-structure-{index}"
                prepared = run_cli(
                    "prepare",
                    "--source",
                    str(self.source),
                    "--w1-evidence",
                    str(self.w1),
                    "--w1-status",
                    "PASS",
                    "--output-dir",
                    str(run_dir),
                )
                self.assertEqual(prepared.returncode, 0, prepared.stderr)
                masked = (run_dir / "humanize-input.md").read_text(encoding="utf-8")
                (run_dir / "humanize-output.md").write_text(
                    masked.replace("结论如下。", replacement), encoding="utf-8"
                )
                changed = run_cli("restore", "--run-dir", str(run_dir))
                self.assertEqual(changed.returncode, 2)
                self.assertIn("STRUCTURE_CHANGED", changed.stderr)

        audit_candidate = self.base / "table-candidate.md"
        audit_candidate.write_text(
            self.source.read_text(encoding="utf-8").replace("乙 | 快速\n", ""),
            encoding="utf-8",
        )
        audited = run_cli(
            "audit",
            "--source",
            str(self.source),
            "--candidate",
            str(audit_candidate),
        )
        self.assertEqual(audited.returncode, 2)
        self.assertIn("STRUCTURE_CHANGED", audited.stdout)

    def test_reference_section_accepts_normal_editor_eof_newline(self):
        self.assertTrue(self.source.read_bytes().endswith(b"\n"))
        self.prepare()
        masked_path = self.run_dir / "humanize-input.md"
        masked = masked_path.read_text(encoding="utf-8")
        self.assertTrue(masked.endswith("\n"))
        edited = masked.replace("此外，模型在", "模型在").rstrip("\r\n") + "\n"
        (self.run_dir / "humanize-output.md").write_text(edited, encoding="utf-8")
        result = run_cli("restore", "--run-dir", str(self.run_dir))
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_verify_requires_candidate_diff_and_untampered_report(self):
        for index, artifact in enumerate(
            ("checkpoint-v2-candidate.md", "humanization.diff", "humanization-report.json"),
            start=1,
        ):
            with self.subTest(artifact=artifact):
                self.run_dir = self.base / f"verify-evidence-{index}"
                self.restore_unchanged_and_approve()
                target = self.run_dir / artifact
                if artifact.endswith(".json"):
                    payload = json.loads(target.read_text(encoding="utf-8"))
                    payload["changed_diff_lines"] = 999
                    target.write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8",
                    )
                else:
                    target.unlink()
                verified = run_cli("verify", "--run-dir", str(self.run_dir))
                self.assertEqual(verified.returncode, 2)

    def test_verify_binds_w1_snapshot_through_the_lock_manifest(self):
        self.restore_unchanged_and_approve()
        w1_snapshot = next(self.run_dir.glob("w1-evidence*"))
        w1_snapshot.write_text("STATUS: PASS\n另一份未审证据。\n", encoding="utf-8")
        import hashlib

        manifest_path = self.run_dir / "humanization-lock.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["w1_sha256"] = hashlib.sha256(w1_snapshot.read_bytes()).hexdigest().upper()
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        verified = run_cli("verify", "--run-dir", str(self.run_dir))
        self.assertEqual(verified.returncode, 2)
        self.assertIn("lock manifest", verified.stderr)

    def test_approval_cannot_redirect_v2_or_escape_run_directory(self):
        self.restore_unchanged_and_approve()
        approval_path = self.run_dir / "humanization-approval.json"
        approval = json.loads(approval_path.read_text(encoding="utf-8"))
        forged = self.run_dir / "forged.md"
        candidate = (self.run_dir / "checkpoint-v2-candidate.md").read_text(
            encoding="utf-8"
        )
        forged.write_text(
            candidate.replace("此外，模型在", "模型表现糟糕；此外，模型在"),
            encoding="utf-8",
        )
        import hashlib

        approval["checkpoint_v2"] = forged.name
        approval["checkpoint_v2_sha256"] = hashlib.sha256(forged.read_bytes()).hexdigest().upper()
        approval_path.write_text(
            json.dumps(approval, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        redirected = run_cli("verify", "--run-dir", str(self.run_dir))
        self.assertEqual(redirected.returncode, 2)

        manifest_path = self.run_dir / "humanization-lock.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["checkpoint_v1"] = "../paper.md"
        manifest["checkpoint_v1_sha256"] = hashlib.sha256(
            self.source.read_bytes()
        ).hexdigest().upper()
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        escaped = run_cli("verify", "--run-dir", str(self.run_dir))
        self.assertEqual(escaped.returncode, 2)
        self.assertIn("运行目录", escaped.stderr)


if __name__ == "__main__":
    unittest.main()
