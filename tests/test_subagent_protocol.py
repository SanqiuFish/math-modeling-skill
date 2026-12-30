import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(relative_path: str) -> str:
    return (ROOT / relative_path).read_text(encoding="utf-8")


class SubagentProtocolTests(unittest.TestCase):
    def test_root_requires_stage_gates(self):
        text = read("SKILL.md")
        self.assertIn("禁止等全流程结束后才首次派发", text)
        self.assertIn("references/Subagent调度.md", text)
        self.assertIn("P2` 通过后进入论文规划", text)
        self.assertIn("W1` 通过后才开始长篇正文", text)
        for gate in ("M1", "P1", "P2", "W1", "W2"):
            self.assertIn(gate, text)

    def test_role_entries_require_independent_review(self):
        roles = {
            "references/roles/建模手/SKILL.md": ("M1",),
            "references/roles/编程手/SKILL.md": ("P1", "P2"),
            "references/roles/论文手/SKILL.md": ("W1", "W2"),
        }
        for path, gates in roles.items():
            text = read(path)
            self.assertIn("独立", text, path)
            self.assertIn("Subagent", text, path)
            for gate in gates:
                self.assertIn(gate, text, path)

    def test_midstage_gates_precede_expensive_work(self):
        programming = read("references/roles/编程手/SKILL.md")
        writing = read("references/roles/论文手/SKILL.md")
        self.assertLess(programming.index("执行 `P1`"), programming.index("绘图前加载"))
        self.assertLess(writing.index("执行 `W1`"), writing.index("按官方结构写完整 Markdown 正文"))

    def test_reviewers_are_read_only_and_evidence_based(self):
        text = read("references/Subagent调度.md")
        for token in ("默认只读", "输入快照", "PASS", "FAIL", "BLOCKED", "实质变化时"):
            self.assertIn(token, text)
        self.assertIn("不要按搜索引擎拆分", text)

    def test_optional_subagents_are_opt_in(self):
        root = read("SKILL.md")
        protocol = read("references/Subagent调度.md")
        writing = read("references/roles/论文手/SKILL.md")
        self.assertIn("默认模式只派发", root)
        self.assertIn("可选协作默认关闭", protocol)
        self.assertIn("只有用户明确启用", protocol)
        self.assertIn("用户已明确启用", writing)
        for task in ("文献与模型族调研", "隔离算法原型", "独立实验批次", "Python/MATLAB 对照实现"):
            self.assertIn(task, protocol)

    def test_single_format_and_missing_subagent_have_explicit_states(self):
        root = read("SKILL.md")
        protocol = read("references/Subagent调度.md")
        writing = read("references/roles/论文手/SKILL.md")
        self.assertIn("受限交付", root)
        self.assertIn("受限交付", protocol)
        self.assertIn("`both` 模式再检查跨格式一致性", protocol)
        self.assertIn("同时生成两种格式时再检查 Word/LaTeX 一致性", writing)

    def test_humanization_is_optional_guarded_and_precedes_w2(self):
        root = read("SKILL.md")
        orchestration = read("references/全局编排协议.md")
        writing = read("references/roles/论文手/SKILL.md")
        workflow = read("references/roles/论文手/references/工作流程.md")
        protocol = read("references/论文人文化协议.md")
        for text in (root, orchestration, writing, workflow, protocol):
            self.assertIn("humanizer-zh", text)
        self.assertIn("只在用户明确要求时", orchestration)
        self.assertIn("不得以规避 AI 检测", protocol)
        self.assertLess(root.index("Checkpoint V1"), root.index("humanizer-zh"))
        self.assertLess(root.index("humanizer-zh"), root.index("Checkpoint V2"))
        self.assertLess(root.index("Checkpoint V2"), root.index('W2{"W2 论文终检"}'))
        for command in ("prepare", "restore", "approve", "verify", "audit"):
            self.assertIn(command, protocol)

    def test_humanizer_generic_personality_advice_is_overridden(self):
        writing_style = read("references/roles/论文手/references/写作规范.md")
        protocol = read("references/论文人文化协议.md")
        for token in ("第一人称", "幽默", "允许混乱"):
            self.assertIn(token, writing_style)
        self.assertIn("不添加第一人称观点", protocol)
        self.assertIn("真实参赛者批准", read("SKILL.md"))

    def test_paper_delivery_modes_are_explicit_and_latex_only_skips_pandoc(self):
        root = read("SKILL.md")
        writing = read("references/roles/论文手/SKILL.md")
        workflow = read("references/roles/论文手/references/工作流程.md")
        for text in (root, writing, workflow):
            for mode in ("word-only", "latex-only", "both"):
                self.assertIn(mode, text)
        self.assertIn("不生成 DOCX，也不要求 Pandoc", writing)
        self.assertIn("只有 `both` 模式通过 Pandoc 生成 Word 时才追加 `--need-pandoc`", workflow)

    def test_novice_gets_stage_recommendations_and_one_final_mode_choice(self):
        root = read("SKILL.md")
        protocol = read("references/全局编排协议.md")
        writing = read("references/roles/论文手/SKILL.md")
        for token in ("刚完成", "还缺什么", "推荐下一步", "论文格式建议"):
            self.assertIn(token, protocol)
        self.assertIn("`M1` 和 `P1` 的格式建议标为“初步建议”", protocol)
        self.assertIn("`P2`", protocol)
        self.assertIn("不得把 `both` 描述为天然更保险", protocol)
        self.assertIn("给出一个首选模式", writing)
        # 文档冒烟检查接受现有等价表述；实际交接行为另用独立场景验证。
        self.assertTrue(any(token in root for token in (
            "约束未变化时不重复追问", "用户已批准的同一思路不逐段重复确认",
        )))

    def test_latex_is_default_delivery_mode(self):
        root = read("SKILL.md")
        writing = read("references/roles/论文手/SKILL.md")
        workflow = read("references/roles/论文手/references/工作流程.md")
        readme = read("README.md")
        protocol = read("references/全局编排协议.md")
        self.assertIn("用户未指定时默认 `latex-only`", root)
        self.assertIn("用户未指定时使用 `latex-only`", writing)
        self.assertIn("未指定时默认 `latex-only`", workflow)
        self.assertIn("未指定时默认 `latex-only`", readme)
        self.assertIn("默认首选 `latex-only`", protocol)
        self.assertNotIn("未指定时默认 `word-only`", root + writing + workflow + readme)


if __name__ == "__main__":
    unittest.main()
