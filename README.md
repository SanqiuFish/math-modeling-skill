# 🎯 Math Modeling Skill

<div align="center">

**面向数学建模竞赛与建模项目的三阶段工作流**

[![Version](https://img.shields.io/badge/version-1.2.0--cumcm.11-blue.svg)](VERSION)
[![Agent Skill](https://img.shields.io/badge/Agent-Skill-4B8BBE.svg)](SKILL.md)

**关注我**

[![CSDN](https://img.shields.io/badge/CSDN-博客-FC5531?logo=csdn&logoColor=white)](https://blog.csdn.net/SJbeITenginner?spm=1010.2135.3001.5343)
[![知乎](https://img.shields.io/badge/知乎-主页-0084FF?logo=zhihu&logoColor=white)](https://www.zhihu.com/people/27-85-7-72-95/posts)
[![小红书](https://img.shields.io/badge/小红书-主页-FF2442)](https://www.xiaohongshu.com/user/profile/6497dd69000000001c02ab98)

</div>

---

## 🌱 本 Fork 的增强

本仓库 Fork 自 [XiaoMaColtAI/math-modeling-skill](https://github.com/XiaoMaColtAI/math-modeling-skill)，保留上游三阶段建模工作流，并在此基础上增加以下公开增强（已脱敏，移除个人路径与校内私有配置）：

- **截止时间与交付保护**：核验当届官方截止时间、时区与提交约束，按 Checkpoint V1 / V2、内容冻结和最终导出推进，V1 形成后不再原地覆盖。
- **本地冻结校验**：提供 `scripts/submission_freeze.py`，对最终 PDF 与支撑材料 ZIP 生成并复核 MD5 / SHA-256 清单及安全性检查。
- **DOCX Markdown 残留门禁**：DOCX 完成门禁自动拦截 `**`、标题 `#`、列表、表格竖线、代码标记和公式定界符残留。
- **受控论文人文化与事实锁**：提供 `scripts/humanization_guard.py`，在 W1 通过后锁定结构、公式、数值、引用与方向词，经 diff 审阅与人工批准才形成 V2。
- **独立 AI 使用详情模块**：`tools/ai_disclosure` 维护唯一过程日志，支持 `init/validate/render/build/audit`，论文只放简短声明，使用 AI 时另行构建 `AI工具使用详情.pdf`。
- **按需证据登记**：提供 `scripts/evidence_registry.py`，在结果进入论文时登记 result/claim/figure/consistency、冻结数字与追踪替代历史。
- **双入口模型检索与 B 题按需核验**：补充问题/解法双入口检索、分段讨论与二次编辑约定及机理模型核验清单。
- **科研绘图与扩展色板**：增加模板语义匹配、基础图型与地图契约及扩展科研色板目录。
- **LaTeX 默认交付与可选模板配置**：未指定时默认 `latex-only`（亦支持 `word-only` / `both`）；无官方模板时可通过 `--profile school` 启用可选的 Word 风格中文 LaTeX 排版基线。

详细规则见 [交付与截止时间协议](references/交付与截止时间协议.md) 和 [上游来源与更新指南](references/上游来源与更新指南.md)。早期提交保护 PR 见 [Pull Request #9](https://github.com/XiaoMaColtAI/math-modeling-skill/pull/9)。

## 📖 简介

本 Skill 将数学建模任务拆分为 **建模分析 → 代码实现 → 论文撰写** 三个阶段。既可以按顺序完成整道题，也可以只执行其中一个阶段。

当前版本：[`1.2.0-cumcm.11`](VERSION)，基于 XiaoMaColtAI/math-modeling-skill 并选择性吸收多个开源/源码可见项目机制。来源、许可边界、核验提交和更新方法见 [上游来源与更新指南](references/上游来源与更新指南.md)。

> 生成的论文仅供参考。论文结构与格式必须以目标竞赛当届官方规则和官方模板为准。

## ✨ 核心能力

- 🧠 **建模分析**：读题、检查附件、拆分子问题、选择模型、设计求解与验证方案。
- 🧭 **双入口模型检索**：分别从问题特征（领域、数据、约束）和解法需求（目标输出、证据、验证方式）检索候选模型，比较交集与冲突后再交给 M1 独立审查。
- 💻 **双语言实现**：支持 Python 和 MATLAB，按选中的模型与功能动态检查依赖。
- 📊 **完整结果输出**：生成结果表格、原始数据图、模型运行过程图和最终结果图。
- 🎨 **出版级科学可视化**：先剖析数据和论证目标再选图，提供 Python/MATLAB 统一样式、色觉友好编码、SVG + 300 DPI PNG 导出与成图自检闭环。
- 🌈 **可调用色板目录**：提供 Okabe-Ito、Nature/NMI 参考色板和扩展冷暖候选色板；按数据语义选择并强制冗余编码、灰度预览，不把 Nature 风格误写成固定官方配色。
- 🧱 **模板语义匹配**：可从 SHAP、云雨图、ROC 置信区间、Taylor 图、相关组合图、预测边缘分布、超参数曲面、环形热图和和弦图等候选原型中选择，但必须先验证数据前提并映射真实字段，不能把模板模拟数据当结果。
- 🗺️ **数模基础图型与地图契约**：把散点拟合、误差棒、时间序列、构成、雷达、分布、联合密度、响应面和行政区分级设色图映射为数据契约；主动拦截无关双纵轴、默认环形图、未标准化雷达和稀疏数据伪 3D 曲面。
- 🔁 **可复现运行**：记录随机种子、输入文件 SHA-256、运行时与依赖版本、关键参数和唯一复现命令。
- 🧾 **按需证据登记**：主流程仍是三角色和五个门禁；结果进入论文时才启用 result/claim/figure/consistency 登记、数字冻结与 supersession，避免探索阶段被 14 套固定流程拖慢。
- 🔎 **双引擎论文发现**：并行调用 OpenAlex 与 AnySearch，按 DOI 或题名做双源匹配与去重。
- ✅ **书目元数据核验**：双源命中只视为候选匹配；使用 Crossref、DOI 或出版机构页面核对，中文题材按需走 CNKI 授权/人工补检。
- 🧭 **人审与断点续接**：开工前逐段确认建模思路摘要，阶段门禁写入检查点和决策日志，失败后只重跑受影响步骤。
- ✍️ **受控论文人文化**：W1 后保留 Checkpoint V1，只让 `humanizer-zh` 编辑锁定副本；结构/事实锁、完整 diff 和参赛者批准通过后才形成 V2，失败直接回退 V1。
- 🧩 **证据导向写作闭环**：先写判断再写必要边界；正式图表采用“前置论证目标—图表证据—后续解释”，每个子问题以模型、核心结果、验证和必要的下游交接完成闭环。
- ⏱️ **截止时间与可提交版本保护**：尽早用最小真实样例走通导出、支撑材料和打包链路；V1 永不原地覆盖，DOCX 自动拦截 Markdown 格式残留，并为异常、重导出和人工上传留出缓冲。
- 🤖 **独立 AI 使用详情模块**：`tools/ai_disclosure` 从开赛起维护唯一日志，独立执行 `init/validate/render/build/audit`；论文只放官方简短声明，实际使用过 AI 时另行交付 `AI工具使用详情.pdf`，不把详情混进论文正文。
- 🖥️ **答辩演示路由**：用户明确要求 PPT 时调用全局 `ppt-master`，以冻结结果和证据大纲为输入。
- 📄 **LaTeX / Word 论文生成**：支持 `latex-only`、`word-only`、`both` 三种交付模式，以及官方模板、嵌套主入口、真实 PDF 编译、整篇 LaTeX→DOCX、Word 原生 OMML 公式、权威资源—源码—产物哈希绑定和完整质量门禁。未指定时默认 `latex-only`；需要可编辑 Word 时再选择 `word-only` 或 `both`。
- 🛡️ **阶段内独立质检**：默认只在建模终检、最小可运行结果、编程终检、论文证据大纲和论文终检节点派发只读 Subagent，发现问题立即返工复验。
- 🤝 **可选 Subagent 协作**：用户可按需启用规则核验、附件盘点、文献与模型调研、算法原型、独立实验、双语言对照或术语核验；默认全部关闭。
- 🧩 **渐进式加载**：只读取当前阶段需要的角色规范、算法资料和工具说明。

## 🔄 三阶段工作流

完整流程在建模手之前增加“建模思路摘要 → 人工逐段确认”，并在每个阶段门禁后保存检查点。执行深度分为 `Fast`、默认 `Standard` 和 `Championship`；档位只影响研究深度，不降低官方规则、真实性或质量门禁。详见 [全局编排协议](references/全局编排协议.md)。

<div align="center">
  <img src="imgs/三角色流程图-含Subagent.png" alt="三角色协作、阶段内 Subagent 质检与反馈闭环" width="100%">
</div>

| 阶段 | 角色 | 核心任务 | 独立门禁 | 固定交付物 |
|:---:|---|---|---|---|
| ① | [建模手](references/roles/建模手/SKILL.md) | 理解题目、设计模型、定义算法和验证方案 | `M1` 建模终检 | `题目分析报告.md`、`术语表格.md` |
| ② | [编程手](references/roles/编程手/SKILL.md) | 编写并运行 Python/MATLAB，生成结果与图 | `P1` 最小可运行结果、`P2` 编程终检 | 代码、结果表格、三类各至少 3 张且覆盖全部子问题的候选图、`results/复现清单.json` |
| ③ | [论文手](references/roles/论文手/SKILL.md) | 基于真实结果构建论证并按所选模式排版论文 | `W1` 证据大纲、`W2` 论文终检 | 至少 8 幅且覆盖全部子问题的正式图；交付模式为 `word-only`、`latex-only` 或 `both` |

质检 Subagent 是阶段内只读验收者，不是第四个固定角色。默认只启用固定质检；其他协作仅在用户明确选择后运行。`P1` 在全量计算和正式出图前执行，`W1` 在长篇正文和排版前执行；禁止等全流程结束后才首次质检。完整协议见 [Subagent 调度与阶段门禁](references/Subagent调度.md)。

### 阶段反馈

- 编程手发现公式、约束或参数无法实现时，携带实际报错返回建模手修正。
- 论文手发现关键结论缺少真实结果、图表或文献支撑时，返回对应阶段补齐。
- 任一独立门禁返回 `FAIL` 时，由原阶段执行者按证据修正并重新派发复验；主 Agent 不得自行覆盖失败结论。
- 修正后从被阻断阶段继续，不重复已经通过的阶段。

## 🚀 快速开始

### 推荐 Agent

本 Skill 可用于支持本地 Skills 或 Agent 工作流的工具，例如 Claude Code、Codex、Cursor、Trae 和 Qoder。具体加载方式以对应工具的当前文档为准。

### DeepSeek Harness 插件

本仓库同时提供 [DeepSeek Harness](https://deepseek-harness.github.io/deepseek-harness/)（dsh）的 **Agent 预设**：`dsh-plugin/math-modeling-agent/`，把三阶段工作流、五门禁质检、任务看板与完成判定封装为 `mm_*` 工具，供 dsh 桌面端使用。

**安装**：把整个 `dsh-plugin/math-modeling-agent/` 目录复制到本机 dsh 预设根目录（`<dsh-home>\.agent-presets\`，Windows 默认 `C:\Users\<用户名>\AppData\Roaming\dsh-desktop\dsh-home\.agent-presets`），目录名即预设 id（如 `math-modeling`）。也可直接复制 `dsh-plugin/README.md` 中附带的安装提示词给 dsh Agent 自动完成安装。

**使用**：新建 dsh 会话 → 选择预设「数学建模 Workbench」，即可使用 `mm_project_init` / `mm_phase_enter` / `mm_todo` / `mm_gate` / `mm_check_deliverables` / `mm_complete` / `mm_state` 等工具，并通过 `skill` 工具加载内置 math-modeling 知识库。

> 插件为**自包含**设计：知识库随预设持久化，不依赖外部仓库路径，可整体复制到任意机器使用。

### 安装

#### Git 克隆

```bash
git clone https://github.com/SanqiuFish/math-modeling-skill.git
```

克隆后，将仓库放入所用 Agent 的 Skills 目录或按其方式加载本目录。

#### npx 安装

```bash
npx skills add https://github.com/SanqiuFish/math-modeling-skill --skill math-modeling
```

也可以下载仓库 ZIP，解压后放入对应 Skills 目录。

### 使用示例

完整流程：

```text
使用数学建模 Skill 完成这道题，默认生成 LaTeX 源码项目和 PDF。
使用数学建模 Skill 完成这道题，同时生成 Word 和 LaTeX 论文。
使用官方 LaTeX 模板完成这道题，只交付完整 LaTeX 源码项目和编译 PDF。
我不懂 Word 和 LaTeX 的区别，请在每个阶段结束时根据官方要求、工具链和截止时间推荐下一步；P2 后让我确认最终交付模式。
使用数学建模 Skill 完成这道题，额外启用附件盘点、文献调研和算法原型 Subagent。
使用数学建模 Skill 完成这道题，除固定质检外不使用其他 Subagent。
```

单阶段执行：

```text
只做建模分析，输出题目分析报告和术语表格。
只实现现有模型，使用 MATLAB 运行并生成全部结果和图。
根据现有代码结果生成完整论文.docx。
根据现有代码结果和官方模板生成 LaTeX 论文并实际编译（默认路径）。
```

主入口见 [SKILL.md](SKILL.md)。

## 📁 工作目录约定

- `SKILL_ROOT`：本仓库根目录，只读；角色规范、算法资料、脚本和模板从这里读取。
- `PROJECT_ROOT`：用户题目所在目录；所有运行产物只写入这里。
- 题目与附件保持只读；需要修改模板时，先复制到 `PROJECT_ROOT`。

典型产物结构：

```text
PROJECT_ROOT/
├── data/                         # 题目附件，只读
├── 题目分析报告.md
├── 术语表格.md
├── state/                         # 内部运行状态，不进入论文正文
│   ├── 建模思路摘要.md
│   ├── workflow_state.json
│   ├── decision_log.json
│   ├── evidence_registry.json       # 正式结果、主张、图和一致性状态（按需创建）
│   └── humanization/<RUN_ID>/      # 可选：V1、锁文件、diff、人工批准与 V2
├── 问题1_求解.py 或 问题1_求解.m
├── results/
│   ├── 问题1_结果.csv
│   └── 复现清单.json
├── figures/
│   ├── raw_q1_*.svg / raw_q1_*.png
│   ├── process_q1_*.svg / process_q1_*.png
│   ├── result_q1_*.svg / result_q1_*.png
│   ├── raw_q2_* / process_q2_* / result_q2_*  # 其余问题依次覆盖
│   └── _qa/                       # 自动生成的灰度质检预览
├── 完整论文.docx                 # 选择 word-only 或 both 时交付
├── 完整论文.conversion.json      # LaTeX→DOCX 输入/输出/模板哈希与警告记录（LaTeX 可选时）
├── 完整论文-LaTeX/               # 默认交付的 LaTeX 源码项目
│   ├── main.tex
│   ├── latex-project.json         # 模板来源、主入口及代码/图表资源绑定
│   ├── references.bib
│   └── 官方模板附带的 cls/sty/bst 等资源
├── 完整论文.pdf                  # 由 LaTeX 源码实际编译
└── 完整论文.build.json           # 源码/PDF 哈希、工具版本、命令与门禁结果
```

## 🛠️ 集成工具

| 工具 | 用途 |
|---|---|
| [科研可视化](tools/figure/SKILL.md) | 数据剖析、选图决策、Nature/SCI 出版级绘制、自检闭环、多格式导出 |
| [论文发现与元数据核验](tools/paper_search/SKILL.md) | OpenAlex + AnySearch 发现与双源匹配；Crossref/DOI/出版机构核验；中文来源按需补检 |
| [DOCX 工具](tools/docx/SKILL.md) | 官方模板、递归 LaTeX→DOCX、警告发布门禁、OMML 公式、三线表、修订、批注和校验 |
| [LaTeX 工具](tools/latex/SKILL.md) | 环境诊断、官方模板溯源、真实编译、哈希绑定、引用与 PDF 质量校验 |
| [Excel 工具](tools/xlsx/SKILL.md) | XLSX 模板处理、公式重算和错误检查 |
| [PDF 工具](tools/pdf/SKILL.md) | 读取题目 PDF，提取文本、表格和图片 |
| [AI 工具使用详情](tools/ai_disclosure/SKILL.md) | CUMCM 2026 唯一过程日志、国赛风格 LaTeX 手工/自动模板、论文声明、独立 PDF 构建、哈希与声明位置审计 |

### 论文发现与元数据核验

```bash
python tools/paper_search/scripts/hybrid_scholar.py \
  --query "robust optimization vehicle routing" \
  --limit 10 \
  --json
```

- 正式使用 OpenAlex 时设置 `OPENALEX_API_KEY` 或传入 `--openalex-api-key`；`--email` 仅作为联系信息。
- AnySearch 需要密钥时设置环境变量 `ANYSEARCH_API_KEY`。
- 正式发现默认同时运行两个引擎；单引擎参数只用于诊断。双源命中不代表事实已经验证。
- 得到 DOI 后运行 `python tools/paper_search/scripts/crossref_verify.py --doi "<DOI>" --json`，再打开 DOI 或出版机构页面确认。
- 中文文献只通过机构授权 API 或用户已登录浏览器人工补检；不接入 CNKI 爬虫，也不把不稳定学术镜像纳入自动化主链。

### 动态依赖检查

Python 只检查实际需要的功能：

```bash
python references/roles/编程手/scripts/check_env.py \
  --features data visualization optimization
```

MATLAB 使用：

```matlab
addpath("references/roles/编程手/scripts");
report = check_matlab_env(["data", "visualization", "optimization"]);
```

## 🧮 算法资料

算法资料覆盖七类问题：

| 类别 | 代表方向 |
|---|---|
| 优化 | 线性、整数、非线性、多目标和启发式优化 |
| 预测 | 灰色预测、时间序列、回归和机器学习预测 |
| 评价 | AHP、TOPSIS、熵权、灰色关联和 DEA |
| 图论 | 最短路、网络流、生成树和匹配 |
| 统计 | 检验、聚类、降维和多元统计 |
| 综合 | 蒙特卡洛、排队、博弈、马尔科夫和微分方程 |
| 机器学习 | 随机森林、集成学习和异常检测 |

先读取 [算法索引](references/算法索引.md)，再按问题类型加载对应资料。每道子问题最多使用两个独立模型体系；物理题中同一机理的基础近似与高精度展开按一个模型族计数。

## 📄 论文生成

支持 `latex-only`、`word-only` 和 `both`；用户未指定时默认 `latex-only`。`latex-only` 不生成 DOCX，`both` 才执行跨格式一致性检查。当届官方提交要求、Word 协作需求或截止时间使其他模式更合适时，阶段反馈会给出理由并请用户确认。

对不熟悉排版工具的用户，Skill 不要求其一开始盲选。`M1/P1` 给初步建议，`P2` 后结合官方提交格式、团队是否需要 Word、截止时间和实际环境诊断推荐一个首选模式并请求确认；条件不变时不重复追问。

### 受控论文人文化（按需）

用户明确要求自然化或润色时，流程是：`W1 PASS → 完整 Markdown 初稿 → Checkpoint V1 → 锁定副本 → humanizer-zh → restore/事实锁 → diff 语义审阅 → 参赛者批准 → Checkpoint V2 → 排版与 W2`。Humanizer 不得直接覆盖正文，也不得加入第一人称经历、幽默、新事实或改变数值、公式、引用、增减方向和结论强度。详细协议见 [论文人文化协议](references/论文人文化协议.md)。

```powershell
python scripts/humanization_guard.py prepare --source "<论文.md>" --w1-evidence "<W1证据.md>" --w1-status PASS --output-dir "<PROJECT_ROOT>/state/humanization/<RUN_ID>"
python scripts/humanization_guard.py restore --run-dir "<PROJECT_ROOT>/state/humanization/<RUN_ID>" --edited "<PROJECT_ROOT>/state/humanization/<RUN_ID>/humanize-output.md"
# 参赛者逐段审阅 diff 并明确批准后，才运行 approve 与 verify。
```

Word：

```text
当届官方模板
  → python-docx 填充正文、表格和图片
  → LaTeX 严格转换为 Word 原生 OMML
  → 篇幅、公式、图表、编号引用和参考文献校验
  → DOCX 结构校验与渲染页数抽检
```

官方模板包含固定摘要页、编号页或占位符时，在原位置填充；只借用模板样式时，清除示例正文后再生成论文。

已有完整 LaTeX 主稿时，可使用 Pandoc 将整篇 `.tex` 及其 `\input`/`\include` 子文件转为 DOCX，公式保留为原生 OMML，并通过 `--template` 套用官方 Word 参考模板。Pandoc 警告默认阻断 DOCX 发布；转换成功会生成输入、输出、模板哈希和复现命令清单，交付前用 `verify-conversion` 重新计算全部哈希，随后仍须完成 DOCX 结构与渲染检查。

LaTeX（默认路径）：

```text
当届官方 LaTeX 模板项目
  → doctor 检查引擎、文献、PDF 审计与 Pandoc 工具链
  → 完整复制 tex/cls/sty/bst/bib 与模板资源并记录模板哈希
  → 填充正文、原生 LaTeX 公式、真实图表和已核验文献
  → bind 将项目权威代码/图表与 LaTeX 内资源副本建立哈希绑定
  → 在隔离项目副本中使用 latexmk + 官方指定引擎真实编译
  → 副本/原始源码哈希不变且无未批准警告时，成对发布 PDF 与清单
  → 检查非空图表、全部子问题覆盖、引用、资源漂移、源码—PDF 哈希和实际页数
  → 检查空白页、页面尺寸、字体嵌入与位图 DPI
  → 打开 PDF 进行版面抽检
```

没有官方 LaTeX 模板时才使用内置中英文构建基线。LaTeX 分支交付完整源码项目、实际编译 PDF 和哈希绑定构建清单，不只交一个缺少模板依赖的 `.tex` 文件。安全编译链不启用 shell escape，因此论文直接引用同源导出的 PDF、PNG 或 JPG，不在编译期转换 SVG/EPS。同时生成两种格式时必须使用相同的数据、图表、公式、参考文献和结论，并分别通过质量校验。

CUMCM 默认以约 15000 字词单位、约 20 页作为完整度质量目标，但这不是官方最低要求。以 2026 年官方规范为例，摘要原则上不超过一页、正文不超过 30 页，附录不计入正文上限；校验器会按正文起始页和附录起始页单独计算正文页数，不再用 PDF 总页数代替。实际交付必须重新核对目标届次的官方文件。所有竞赛采用相同的至少 8 幅正式图质量基线，并要求每个子问题至少有一幅正式结果图；校验器还会检查公式、非空图表、题注与正文引用、参考文献双向对应和 PDF 完整性。降低默认目标必须记录官方条款或用户要求。

## 🎨 科学可视化

编程手不再从“喜欢哪种图”或现成模板出发，也不把 Nature/SCI 简化为配色和 DPI。它先核对数据结构、样本量、缺失、分布、异常值和单位，再为每张候选图写出一句话核心结论，选择叙事原型、主次面板、图例策略、统计口径与最终尺寸。默认采用克制、清晰、可编辑的 Nature/SCI 风格基线，但目标竞赛、学校或期刊的当届官方规范优先。

- Python 与 MATLAB 均提供统一字体、色觉友好调色板、线宽、面板和最终尺寸工具。
- 多面板图先声明主面板和辅助证据；信息量或证据权重不同时使用非对称布局，不机械等分成仪表盘。
- 面板内只保留短标题，优先直接标注或共享图外图例；限制密集逐点标记、装饰性纹理和冗余色条。
- 原始数据图、模型运行过程图和最终结果图每类至少生成 3 张逻辑候选图，合计至少 9 张，并覆盖题目全部子问题：每个子问题在三类中各至少 1 张，使用 `raw_q1_*`、`process_q1_*`、`result_q1_*` 等命名。共享数据也按不同子问题的分析目标生成不同视角，不复制同图凑数；同一图的 SVG、PNG 和灰度预览只计 1 张。
- 数据图按最终物理尺寸同时导出带可编辑文本的 SVG 与至少 300 DPI PNG，不用紧边界裁切破坏尺寸契约。
- 导出前除缺字、文字裁切和刻度重叠外，还会拦截长标题、超量图例、密集逐点标记、非零基线柱状图和冗余的 2×2 小矩阵 colorbar。
- 导出后自动生成灰度预览，并审计三类图每类至少 3 张、全部子问题覆盖、格式配对、PNG DPI、物理尺寸和 SVG 文本；Agent 必须在论文预计尺寸下复述第一视觉结论，检查遮挡、尺度、颜色区分和跨面板一致性，发现问题后回到代码重绘。
- “Nature/SCI 风格”是设计与质检基线，不是对任何期刊规范的替代或官方认证。
- 用户要求“换一种风格”或“从模板中选择”时，读取 [模板与风格选择](tools/figure/references/api-templates/template_selection.md)：先比较论证目标、数据前提和统计口径，再选布局原型与期刊预设；模板只提供结构起点，不决定结论。
- 定量图、地图坐标、曲线、表格和模型证据必须由真实数据与可复现代码生成。生成式图片工具仅可用于非定量概念插图；当前若使用 OpenAI 图像模型，可优先核验 `gpt-image-2` 的官方文档，但不得把模型名写成永远有效的固定依赖。

## 🔄 来源与更新

本 Skill 不是把外部仓库整包拼接，而是以本地三阶段证据链为主体，按许可和可验证性选择性吸收机制：

| 来源 | 本地采用的精华 | 集成方式 |
|---|---|---|
| [XiaoMaColtAI/math-modeling-skill](https://github.com/XiaoMaColtAI/math-modeling-skill) | 三角色、算法资料、论文与工具基线 | 主体上游；审查差异后更新 |
| [jihe520/MathModelAgent](https://github.com/jihe520/MathModelAgent) | Web/桌面交互、人机审批、多角色/多模型、工作流容错思想 | 仅参考机制；仓库许可限制个人非商业使用，禁止闭源分发和商业服务 |
| [jihe520/sci-box](https://github.com/jihe520/sci-box) | 图表模板画廊、模板 ID、复刻脚本与多格式输出思想 | 仅参考模板语义；未确认仓库级许可前不复制脚本或素材 |
| [usail-hkust/LLM-MM-Agent](https://github.com/usail-hkust/LLM-MM-Agent) | HMML 分层模型库、问题/解法双入口检索、Actor–Critic 迭代 | 仅参考工作流并独立实现；仓库标注 GPL-3.0，demo 文档另有限制性表述，不复制其代码或数据 |
| [haoxilin/cumcm-live-workflow-skill](https://github.com/haoxilin/cumcm-live-workflow-skill) | result 模板另存、独立复算、图文对齐、终审打包 | MIT；选择性改写进现有门禁，不照搬固定阈值和规避检测内容 |
| [capwitf/My-MathModeling-skills](https://github.com/capwitf/My-MathModeling-skills) | 14 个按事件模块、题面锁定、结果冻结、证据登记和一致性审查 | MIT；映射进现有三角色与工具，不再安装 14 个冲突入口 |
| [Yuan1z0825/nature-skills](https://github.com/Yuan1z0825/nature-skills) | Nature Figure 图表契约、后端路由和语义配色参考 | Apache-2.0；优先上游，独立实现本地色板调用与 QA 边界 |
| [OpenAI GPT Image 2](https://developers.openai.com/api/docs/models/gpt-image-2) | 非定量概念插图的可选生成模型 | 运行时重新核验；不得替代数据图和可编辑流程图 |

以后刷新时先运行指南中的只读版本检查，记录新旧提交与许可变化，再在临时分支/目录中比较。只有主体上游可考虑 Git 合并；其他项目历史互不相干，应按文件和机制选择性移植并重新通过本仓库门禁。

## 📸 示例展示

以下图表展示本项目可视化规范生成的候选图效果。

### 2025 年国赛 A 题：烟幕干扰弹的投放策略

<div align="center">
  <img src="imgs/2025-国赛-A题示例1.svg" alt="国赛A题示例1" width="90%">
  <br>
  <em>投放方案对比与关键参数分析</em>
  <br><br>
  <img src="imgs/2025-国赛-A题示例2.svg" alt="国赛A题示例2" width="90%">
  <br>
  <em>Pareto 前沿与策略效果对比</em>
</div>

### 2025 年国赛 B 题：碳化硅外延层厚度的确定

<div align="center">
  <img src="imgs/2025-国赛-B题示例1.svg" alt="国赛B题示例1" width="90%">
  <br>
  <em>厚度拟合结果与方法对比</em>
  <br><br>
  <img src="imgs/2025-国赛-B题示例2.svg" alt="国赛B题示例2" width="90%">
  <br>
  <em>误差分布与预测一致性分析</em>
</div>

## 🏆 适用场景

工作流可用于 CUMCM、MCM/ICM、APMCM、MathorCup、认证杯、数维杯等数学建模竞赛和一般建模项目。不同竞赛的页面、摘要、编号、页数和提交格式必须按当届官方要求配置。

## 📂 仓库结构

```text
math-modeling-skill/
├── VERSION
├── SKILL.md
├── README.md
├── CHANGELOG.md
├── assets/                         # 算法资料
├── imgs/                           # README 示例图
├── references/
│   ├── README.md                   # 渐进式导航
│   ├── 算法索引.md
│   └── roles/
│       ├── 建模手/
│       ├── 编程手/
│       └── 论文手/
├── tools/                          # DOCX、LaTeX、PDF、XLSX、论文搜索、AI 使用详情
└── tests/                          # 回归测试
```

## ✅ 验证

```bash
python -m unittest discover -s tests -v
python tools/docx/scripts/self_check.py
python -m compileall -q tools references/roles/编程手/scripts
```

回归测试覆盖双引擎搜索、公式转换、DOCX、LaTeX 模板与校验、Excel 重算、论文结构、动态依赖、复现清单、轻量证据登记、色板目录、独立 AI 使用详情和科学绘图工具。

## 📋 版本与更新日志

当前版本：[`1.2.0-cumcm.11`](VERSION)

`1.2.0-cumcm.11` 选择性整合七个来源，补充分段讨论、短图题与局部编辑、B题核验，并修复畸形证据字段的校验异常。详细内容见 [CHANGELOG.md](CHANGELOG.md)。

采用语义化版本 `MAJOR.MINOR.PATCH`：

- `MAJOR`：固定交付物、目录契约、命令参数或数据结构发生不兼容变化。
- `MINOR`：增加向后兼容的新能力。
- `PATCH`：向后兼容的错误修复、文档校正或测试补充。

完整记录见 [CHANGELOG.md](CHANGELOG.md)。

## ⭐ GitHub Star 历史

<div align="center">

[![GitHub Star 历史](imgs/star-history.svg)](https://github.com/SanqiuFish/math-modeling-skill/stargazers)

该图每日读取 GitHub 官方累计 Star 数自动更新；画布为 16:9，纵轴每 50 Star 一格，并在当前数值上方保留一个完整刻度。

</div>

## 🙏 致谢

- [AnySearch Skill](https://github.com/anysearch-ai/anysearch-skill)：为学术垂直搜索提供参考。
- [Nature Skills](https://github.com/Yuan1z0825/nature-skills)：为科学可视化与写作方法提供参考。
- [SciPilot Figure Skill](https://github.com/Haojae/scipilot-figure-skill)：为数据剖析、图型决策、色觉可达性和成图自检闭环提供参考。
- [Beacon](https://github.com/123-qw-as/Beacon)：为检查点恢复、阻塞重跑、Human Review 与 Evidence Gate 提供编排参考；未作为 Skill 直接安装。
- [math-modeling-skills](https://github.com/xuec699-sudo/math-modeling-skills)：为执行深度、编号选项和决策日志提供参考。
- [K-Dense Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills)：为按题路由的专业统计、优化、仿真和科研绘图能力提供参考。
- [PPT Master](https://github.com/hugohe3/ppt-master)：用于用户明确要求的答辩与演示文稿支线。
- [MathModelAgent](https://github.com/jihe520/MathModelAgent) 与 [sci-box](https://github.com/jihe520/sci-box)：为交互界面、人机审批、模板画廊和图表复刻工作流提供参考；受各自许可约束，未整仓并入。
- [LLM-MM-Agent](https://github.com/usail-hkust/LLM-MM-Agent)：为分层模型知识、问题/解法双入口检索和 Actor–Critic 复核提供参考；未复制其 GPL/限制性 demo 代码与数据。
- [CUMCM Live Workflow Skill](https://github.com/haoxilin/cumcm-live-workflow-skill)：为模板保护、独立复算、图文一致性和终审打包提供参考；未采用规避检测导向内容或未经官方核验的固定阈值。
- [My-MathModeling-skills](https://github.com/capwitf/My-MathModeling-skills)：为题面锁定、结果冻结、主张证据登记和跨材料一致性提供参考；本地保留三角色主流程。

---

<div align="center">

**[算法索引](references/算法索引.md) · [使用文档](SKILL.md) · [角色说明](references/roles/) · [更新日志](CHANGELOG.md)**

</div>
