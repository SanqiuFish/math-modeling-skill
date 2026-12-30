# 参考资料导航

本目录采用渐进式加载。先确定当前阶段，只读取对应角色入口；遇到具体任务再读取一份或少量参考文件。

## 根目录

- `SKILL_ROOT`：本仓库根目录，只读。
- `PROJECT_ROOT`：用户项目目录，所有产物写入这里。

任何参考文档中的相对路径均以其所属 `SKILL.md` 目录为基准。角色文档通过 `../../..` 回到 `SKILL_ROOT`。

## 三角色

| 阶段 | 入口 | 固定交付物 |
|---|---|---|
| 建模分析 | `roles/建模手/SKILL.md` | `题目分析报告.md`、`术语表格.md` |
| 代码实现 | `roles/编程手/SKILL.md` | Python/MATLAB 代码、结果表格、三类各至少 3 张且覆盖全部子问题的候选图、复现清单 |
| 论文撰写 | `roles/论文手/SKILL.md` | 先选 `latex-only`、`word-only` 或 `both`；未指定时默认 `latex-only` |

## 按任务加载

| 任务 | 读取 |
|---|---|
| 选模型 | `roles/建模手/references/建模设计理论.md` |
| 查具体算法 | `算法索引.md`，再读取一个匹配的 `../assets/*.md` |
| Python/MATLAB 实现 | `roles/编程手/references/工作流程.md` |
| MATLAB 工具箱与出图 | `roles/编程手/references/MATLAB规范.md` |
| 可视化 | `../tools/figure/SKILL.md` |
| 图型选择与科研绘图避坑 | `../tools/figure/references/chart-types/chart_selection.md` |
| 绘图模板、风格选择与真实数据映射 | `../tools/figure/references/api-templates/template_selection.md` |
| Nature/NMI/用户候选色板与调用名 | `../tools/figure/references/api-templates/palette_catalog.md` |
| Subagent 调度与阶段质检 | `Subagent调度.md` |
| 人工确认、执行深度、检查点与恢复 | `全局编排协议.md` |
| 题面锁定、结果冻结、主张证据和一致性登记 | `按需能力与证据登记协议.md` |
| 论文人文化、V1/V2、事实锁与跨客户端交接 | `论文人文化协议.md` |
| 截止时间、内容冻结、最终导出与人工提交 | `交付与截止时间协议.md` |
| 论文结构 | `roles/论文手/references/章节模板.md` |
| Word 格式 | `roles/论文手/references/论文格式规范.md` |
| LaTeX 格式 | `roles/论文手/references/LaTeX格式规范.md` |
| 排版前 AI 合规自检 | `论文自检与审查表.md` |
| CUMCM 2026 AI 使用日志、论文声明与独立详情 PDF | `../tools/ai_disclosure/SKILL.md`；旧入口 `AI工具使用披露协议.md` 只保留兼容跳转 |
| 外部项目来源、许可与更新 | `上游来源与更新指南.md` |

## 工具

| 工具 | 入口 |
|---|---|
| 科研可视化 | `../tools/figure/SKILL.md` |
| 论文发现与元数据核验 | `../tools/paper_search/SKILL.md` |
| PDF | `../tools/pdf/SKILL.md` |
| Excel | `../tools/xlsx/SKILL.md` |
| DOCX | `../tools/docx/SKILL.md` |
| LaTeX | `../tools/latex/SKILL.md` |
| AI 工具使用详情 | `../tools/ai_disclosure/SKILL.md` |

外部论文只在确有需要时搜索和读取，并保留来源。
