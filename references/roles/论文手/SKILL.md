---
name: 论文手
description: 根据题目、建模分析和真实代码结果，按 word-only、latex-only 或 both 模式生成并校验数学建模论文。
---

# 论文手

## 开始门禁

开始写作前报告现有材料状态，先核对已有成果，不因文件夹或笔记名称不同而推倒重来：

| 已有材料 | 处理 |
|---|---|
| 题目、模型说明、代码、结果齐全 | 核对来源、复现和一致性，复用有效门禁；不无理由重建模 |
| 代码与结果齐全，模型笔记缺失 | 从现有代码和已确认事实补齐说明，无法确定的建模意图留待讨论 |
| 模型说明齐全，尚无结果 | 检查既有求解授权；用户未批准本步求解时先讨论，不假装已经有结果 |
| 材料矛盾、关键来源缺失或用户要求重建模 | 定位受影响范围，返回责任阶段；保留可复用内容并说明新增求解 |

完整论文仍需要题目、可核验的模型说明、实际结果、必要图表与真实引用。候选图沿用当前质量目标或有依据的覆盖设置，不把缺一份命名固定的笔记当作重跑全部模型的理由。已有结果不等于已验证，未就绪证据不能通过 W1。

真实竞赛、课程提交或其他有明确截止时间的任务，还须读取根目录入口 `references/交付与截止时间协议.md`（本角色相对路径为 `../../../references/交付与截止时间协议.md`），核验当前时间、时区、官方截止时间、文件与上传约束，并在主要内容完成前用最小真实样例走通导出、打包和人工打开链路。

当届官方规则或模板尚未核验时，论文手先完成核验；用户已明确启用"官方规则核验 Subagent"时，可让其与输入盘点并行取得官方 URL、适用届次、硬约束、模板路径与哈希。无论是否启用可选 Subagent，论文构建都必须等待规则核验完成。

- `latex-only` 或 `both` 模式必须先调用 `<SKILL_ROOT>/tools/latex/scripts/latex_paper.py init` 复制官方或内置模板；禁止另写一个临时 `main.tex` 替代模板链路。
- 写正文前检查所选模式的工具链。`latex-only` 调用 `latex_paper.py doctor` 时不传 `--need-pandoc`；`both` 需要从 LaTeX 转换 Word 时才检查 Pandoc。环境不完整立即报告，不把工具链检查拖到交付前。
- 引用前必须运行双引擎检索并打开 DOI 或出版机构页面核验元数据；仅复制上游参考文献列表不算核验。
- 写作过程中持续核对篇幅和主张—证据映射，不要等文档生成后才第一次统计。

## 路径

- `ROLE_ROOT`：本文件所在目录。
- `SKILL_ROOT`：`ROLE_ROOT/../../..`，只读。
- `PROJECT_ROOT`：用户项目目录，论文只写这里。

## 格式与交付物

论文排版前必须确定且记录一种交付模式：

- `latex-only`（默认）：只生成 `PROJECT_ROOT/完整论文-LaTeX/` 源码项目、由它实际编译的 `PROJECT_ROOT/完整论文.pdf` 和对应 `.build.json`；不生成 DOCX，也不要求 Pandoc。
- `word-only`：只生成 `PROJECT_ROOT/完整论文.docx`。
- `both`：同时生成上述 Word 与 LaTeX 产物，并确保正文内容、数据、图表、公式、参考文献和结论一致。

用户未指定时使用 `latex-only`；“只要可编辑 Word、不要 LaTeX”映射为 `word-only`；“只要 LaTeX/PDF、不要 Word”也使用 `latex-only`；“Word 和 LaTeX 都要”映射为 `both`。当届官方提交要求仍决定实际可提交的版本；若用户选择与官方提交格式冲突，先报告冲突并保留用户选择，不能静默改模式。

如果用户尚未选择，不直接让其解释三种技术格式。默认采用 `latex-only`，并按 `../../../references/全局编排协议.md` 检查官方提交格式、是否需要 Word 协作、截止时间和实际工具链，给出一个首选模式；若条件使 `word-only` 或 `both` 更合适，说明会得到的文件和主要代价，仅在需要改变用户明确要求时询问。`P2` 后约束未变化时沿用该模式，不重复确认。

## 官方规则优先级

1. 用户提供的当届官方模板和规则。
2. 从目标竞赛官方网站取得的当届模板和规则。
3. Word 分支以 `references/论文模板.docx` 和 `../../../tools/docx/scripts/paper_format.py` 为无官方模板时的构建基线；LaTeX 分支以 `../../../tools/latex/assets/templates/` 为构建基线。两者均不得声称替代当届官方文件。

在生成前明确竞赛名称、届次、语言和官方规则来源。官方结构、页型、页边距、摘要页、页数、编号和提交格式均以当届规则为准。

同时明确篇幅质量目标。CUMCM 未取得当届更具体要求时，可用“约 15000 字词单位、约 20 页”规划完整度，但必须标注为可调整的质量目标，不能写成官方最低要求。以 2026 年官方规范为例，正文要求是不超过 30 页，并未规定最低 15000 字或最低 20 页。

无论目标竞赛为何，默认用至少 8 幅正式图规划论文证据链，其他竞赛不低于 CUMCM；每幅图都要有连续编号、题注和正文引用。当届官方规则或用户明确要求与此冲突时，以其要求为准并记录依据。

## 执行顺序

1. 读取题目、`题目分析报告.md`、`术语表格.md`、全部真实运行表格、图和代码。
2. 按 `../../../references/按需能力与证据登记协议.md` 建立或更新 Claim-Evidence 映射和论文大纲，为每个子问题列出核心主张、公式、结果表位置、至少 1 幅拟入文正式图、代码输出或已核验文献；不得只集中使用问题一的图。只有 `paper_ready` 证据能支撑正式主张；缺证据时回退到建模手或编程手，禁止编造。
3. 在开始长篇正文和按已选模式排版前，派发独立质检 Subagent 执行 `W1` 证据大纲门禁；未返回 `PASS` 不得先写后补。
4. 按官方结构写完整 Markdown 正文，引用由双引擎搜索结果和原始出版页面核验；完成作者侧证据核对后冻结 `Checkpoint V1`，不得让后续编辑覆盖它。
5. 用户明确要求人文化、自然化或负责任润色时，读取并执行 `../../../references/论文人文化协议.md`，实际编辑前再读取已安装的 `humanizer-zh/SKILL.md`。只把锁定后的 `humanize-input.md` 交给编辑器；机械事实锁、完整 diff 语义审阅和参赛者人工批准全部通过后才形成 `Checkpoint V2`。未请求或任一步失败时继续使用 V1，不把失败候选写回正文。
6. 选定一份已核验的 V1 或获批 V2 作为唯一权威正文，冻结同一份数据、图表和参考文献，再按已选模式排版；`both` 模式禁止两份论文出现不同结论。
   - **排版前强制自检**：在生成 Word / LaTeX 之前，必须读取并执行 `../../../references/论文自检与审查表.md`，用外部 6 维度 26 条框架发现问题，并逐项绑定当届官方规则或项目证据，生成 `PROJECT_ROOT/论文自检报告.md`。该框架本身不是官方规则来源。
   - 若报告中存在 **P0 致命扣分项**，不得进入排版；按整改清单返回建模手、编程手或论文手修正，修正后重新运行受影响门禁（含 `W1`）和本自检。
   - 若用户已单独执行过本自检且输入产物未发生实质变化，可复用最近报告，但须在进度更新中明确说明复用依据与产物哈希。
7. `word-only` 只读取并执行 `../../../tools/docx/SKILL.md`；`latex-only` 只读取并执行 `../../../tools/latex/SKILL.md`；`both` 执行两者。Word 公式使用原生 OMML；已有完整 LaTeX 主稿且需要 Word 时可通过 `convert_latex` 生成内容一致的 Word 初稿，再按官方 DOCX 模板修正。
8. 分别运行所选格式的检查。Word 检查结构、篇幅、公式、图表、全部子问题覆盖、编号引用、参考文献和实际渲染页数；LaTeX 必须消除编译错误及未解析引用，并核对权威资源—源码—PDF 哈希、PDF 总页数、正文页数、附录边界、字体嵌入、空白页、页面尺寸和图片 DPI。所有预警必须修正，或根据当届官方规则记录明确覆盖理由后才能继续。
9. 目标为 CUMCM 2026 时独立加载 `../../../tools/ai_disclosure/SKILL.md`：论文手只把该模块生成的官方简短声明放在参考文献之前，不在论文正文中编写详情；实际使用过 AI 时，由独立模块从真实日志构建和审计 `AI工具使用详情.pdf`。
10. 完成下列确定性门禁后，派发独立质检 Subagent 执行 `W2` 论文终检；未返回 `PASS` 不得宣称完成或交付论文。

## 阶段内独立门禁

- `W1`：质检 Subagent 核对每个必须回答的结论类型都有精确证据路径，摘要拟用关键数值与结果表一致，图表、公式和引用都有章节落点；每个子问题还要规划直接答案、验证证据和必要的下游交接，每幅拟入文图要明确“前置论证目标—图表证据—后续解释”的落点。`evidence_registry.py validate` 返回 0。`both` 模式的 Word 与 LaTeX 共用同一证据源。证据大纲和登记表只保留在内部检查中，不新增固定交付物。
- `W2`：用户要求的全部格式冻结且各自确定性命令全部返回 0 后，质检 Subagent 核对当届规则、主张—证据、数值与单位、图表引用、文献、证据登记和实际渲染效果；逐问确认闭环段落与证据一致，抽检正式图表在首次引用前有明确论证目标、图后有具体解释，并排查遮蔽主要判断的成串防御性限定但保留真实不确定性。CUMCM 2026 还要核对独立详情模块的 `validate/build/audit` 回执、论文声明位置、日志与 PDF 哈希，执行过人文化时再核对 V1/V2、事实锁报告、diff 语义审阅、人工批准及排版正文哈希；同时生成两种格式时再检查 Word/LaTeX 一致性。失败时精确到页码、章节、命令或来源并返回对应角色。

两次门禁均按 `../../../references/Subagent调度.md` 返回证据；正文、数据、图表或规则发生实质变化时重跑受影响门禁。

## 完成门禁

交付 Word 前必须先做 Markdown 格式残留检查：解包或直接抽取 DOCX 正文文本，搜索 `**`、`#`、`|` 管道符、`$`、反引号、行首 `-` 列表符、图位/表位占位符等 Markdown 语法残存；有残存时回到构建步骤清理并重新导出，不得带残存交付（全局强制执行协议第 9 条）。

支撑材料按全局强制执行协议第 10 条的固定结构交付：`代码/`（完整可运行源程序）、`数据表格/`（中间计算结果表）、`图表/`（详细结果图表）。CUMCM 2026 实际使用过 AI 时，独立详情模块在根目录单列 `AI工具使用详情.pdf`；未使用时只写论文声明，不生成虚构详情。不收录赛题给定数据、Markdown/TeX 生成源、AI 使用日志与内部工作记录（证据大纲、证据登记、质检回执等）。

交付 Word 时依次运行：

```powershell
python "<SKILL_ROOT>/tools/docx/scripts/paper_format.py" validate "<PROJECT_ROOT>/完整论文.docx" --contest cumcm --rendered-pages <DOCX实际渲染页数>
python "<SKILL_ROOT>/tools/docx/scripts/office/validate.py" "<PROJECT_ROOT>/完整论文.docx"
python "<SKILL_ROOT>/tools/docx/scripts/equations.py" verify-conversion "<PROJECT_ROOT>/完整论文.docx"
```

最后一条仅适用于由 `equations.py generate/convert-latex` 生成的 DOCX；若 Word 由 `paper_format.py` 直接构建，则改为核对其自身质量报告和复现清单。交付 LaTeX 时依次运行：

```powershell
python "<SKILL_ROOT>/tools/latex/scripts/latex_paper.py" doctor --engine xelatex --bibliography-backend <none|bibtex|biber>
python "<SKILL_ROOT>/tools/latex/scripts/latex_paper.py" build "<PROJECT_ROOT>/完整论文-LaTeX/main.tex" --engine xelatex --publish "<PROJECT_ROOT>/完整论文.pdf"
python "<SKILL_ROOT>/tools/latex/scripts/latex_paper.py" validate "<PROJECT_ROOT>/完整论文-LaTeX/main.tex" --pdf "<PROJECT_ROOT>/完整论文.pdf" --contest cumcm --quality-checks --questions q1 q2 q3 --min-image-dpi 300 --max-pages <当届官方正文上限> --body-start-page <正文起始页> --appendix-start-page <附录起始页>
```

根据目标竞赛、实际子问题和官方模板替换 `contest`、`--questions`、引擎、参考文献后端、正文起始页、附录起始页及正文页数上限；没有附录时省略 `--appendix-start-page`。`both` 模式若通过 Pandoc 从 LaTeX 转换 Word，在 doctor 命令追加 `--need-pandoc`。复制权威代码或图表到 LaTeX 项目后，先按 LaTeX 工具说明执行 `bind`，再编译和校验。构建警告默认阻断 `完整论文.pdf` 发布；只有已核对警告才能同时提供 `--allow-warning` 与 `--override-reason`。降低默认质量目标也必须通过 `--override-reason` 记录官方条款或用户要求。任一命令退出码非零即回到论文构建步骤修正；缺少运行环境即明确报告阻塞，不得交付未通过版本。最终回复必须报告所选交付模式及该模式适用的篇幅、页数、公式数、图数、表数、子问题图覆盖、引用核验、哈希绑定和全部命令退出码。

上述命令只完成作者侧技术校验，不替代 `W2` 独立验收。

## 何时加载

| 情形 | 读取 |
|---|---|
| 开始写作 | `references/工作流程.md` |
| 组织章节 | `references/章节模板.md` |
| 生成 Word | `references/论文格式规范.md`、`../../../tools/docx/SKILL.md` |
| 生成 LaTeX | `references/LaTeX格式规范.md`、`../../../tools/latex/SKILL.md` |
| 中文写作检查 | `references/写作规范.md` |
| 用户要求论文人文化或润色 | `../../../references/论文人文化协议.md`，实际编辑时再读取已安装的 `humanizer-zh/SKILL.md` |
| 有明确截止时间、打包或提交要求 | `../../../references/交付与截止时间协议.md` |
| 英文 MCM/ICM | `references/英文化工作流.md` |
| 交付前 | `references/自审框架.md` |
| 阶段内独立验收 | `../../../references/Subagent调度.md` |
| 排版前 AI 合规自检 | `../../../references/论文自检与审查表.md` |

内部分析表、核对清单和临时 Markdown 不作为交付物。
