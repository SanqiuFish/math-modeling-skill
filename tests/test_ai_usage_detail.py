import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "ai_disclosure" / "scripts" / "ai_usage_detail.py"
SPEC = importlib.util.spec_from_file_location("ai_usage_detail", SCRIPT)
ai_usage_detail = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ai_usage_detail)


def valid_log():
    data = ai_usage_detail.empty_log(used_ai=True, problem_id="A题", paper_title="测试论文")
    data.update({
        "declaration_purposes": ["代码调试", "结果核验思路整理"],
        "overview": "本队使用 AI 辅助定位代码错误和整理核验思路，核心模型由参赛者确定，并通过复算和测试核验。",
        "prompting_approach": "提供最小代码片段、完整报错和不改变模型结构的约束。",
        "output_handling_principles": "代码建议需自行修改并用手工算例和回归测试核验。",
        "human_led_core": ["题意解释", "模型假设与最终结论"],
        "team_responsibility_statement": "参赛队对模型、代码、结果和披露内容承担最终责任。",
        "records": [{
            "record_id": "R1",
            "date_or_stage": "求解阶段",
            "tool_name": "Codex",
            "model_version": "界面未显示",
            "provider": "OpenAI",
            "purpose": "定位数组维度错误",
            "stage": "代码调试",
            "prompt_summary": "提供数组形状、报错和模型不可改动约束。",
            "prompt_excerpt": "请定位维度错误，不要修改模型结构。",
            "response_summary": "建议检查转置和矩阵内维度。",
            "adoption": "partially_adopted",
            "manual_changes": "参赛者自行修改读取后的转置步骤。",
            "verification_method": "打印维度并使用手工算例对照。",
            "verification_result": "维度匹配且手工结果一致。",
            "artifact_location": "求解程序第 86 行",
            "human_confirmed": True,
        }],
    })
    return data


class AIUsageDetailTests(unittest.TestCase):
    def test_valid_log_and_declaration(self):
        data = valid_log()
        report = ai_usage_detail.validate_log(data)
        self.assertTrue(report["ok"], report)
        self.assertEqual(
            report["expected_declaration"],
            "本参赛队在竞赛过程中使用了AI工具，主要用于代码调试、结果核验思路整理，详细使用情况见支撑材料。",
        )

    def test_paper_declaration_must_precede_references(self):
        data = valid_log()
        declaration = ai_usage_detail.official_declaration(data)
        good = ai_usage_detail.validate_log(data, paper_text=f"正文\n{declaration}\n# 参考文献\n")
        bad = ai_usage_detail.validate_log(data, paper_text=f"# 参考文献\n{declaration}\n")
        self.assertTrue(good["ok"], good)
        self.assertFalse(bad["ok"])

    def test_adopted_record_requires_verification_and_human_confirmation(self):
        data = valid_log()
        data["records"][0]["verification_result"] = ""
        data["records"][0]["human_confirmed"] = False
        report = ai_usage_detail.validate_log(data)
        self.assertFalse(report["ok"])
        self.assertTrue(any("verification_result" in item for item in report["blocking_issues"]))
        self.assertTrue(any("human_confirmed" in item for item in report["blocking_issues"]))

    def test_render_produces_seven_sections_without_placeholders(self):
        data = valid_log()
        markdown = ai_usage_detail.render_markdown(data)
        latex = ai_usage_detail.render_latex(data)
        for heading in ("AI 工具使用概述", "AI 工具基本信息", "典型交互示例"):
            self.assertIn(heading, markdown)
        self.assertIn("\\section{典型交互示例}", latex)
        self.assertIn("top=2.5cm,bottom=2.5cm,left=2.5cm,right=2.5cm", latex)
        self.assertIn("全国大学生数学建模竞赛 AI 工具使用详情", latex)
        self.assertIn("\\caption{AI 输出处理与核验记录}", latex)
        self.assertNotRegex(latex, r"\{\{[^{}]+\}\}")

    def test_manual_latex_template_is_standalone(self):
        template = (
            ROOT
            / "tools"
            / "ai_disclosure"
            / "assets"
            / "AI工具使用详情-LaTeX手工模板.tex"
        ).read_text(encoding="utf-8")
        self.assertIn("\\documentclass[UTF8,zihao=-4,fontset=none,a4paper]{ctexart}", template)
        self.assertIn("\\tableofcontents", template)
        self.assertIn("\\section{典型交互示例}", template)
        self.assertNotRegex(template, r"\{\{[^{}]+\}\}")

    def test_no_ai_only_renders_statement(self):
        data = ai_usage_detail.empty_log(used_ai=False, problem_id="B题", paper_title="测试论文")
        self.assertTrue(ai_usage_detail.validate_log(data)["ok"])
        with tempfile.TemporaryDirectory() as tmp:
            outputs = ai_usage_detail.render_files(data, Path(tmp), force=False)
            self.assertEqual(set(outputs), {"statement"})
            self.assertIn("未使用任何AI工具", outputs["statement"].read_text(encoding="utf-8"))

    def test_init_creates_json_scaffold(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state" / "ai_usage_log.json"
            args = type("Args", (), {
                "output": str(path),
                "used_ai": "yes",
                "problem_id": "A题",
                "paper_title": "测试论文",
                "force": False,
            })()
            self.assertEqual(ai_usage_detail.command_init(args), 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(data["used_ai"])


if __name__ == "__main__":
    unittest.main()
