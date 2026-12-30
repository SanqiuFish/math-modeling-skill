---
name: AI工具使用详情工具
description: 当用户需要记录、生成、校验或交付 CUMCM 2026 的 AI 工具使用声明与独立 AI工具使用详情.pdf，或要求把 AI 使用详情从论文中拆成独立支撑材料时使用。
---

# AI 工具使用详情工具

本工具是数学建模 Skill 内可独立调用的条件型交付模块。它不属于论文正文，不是论文手中的一个普通章节；实际使用过 AI 时，最终 PDF 单列于支撑材料根目录。未使用 AI 时只生成论文声明，不生成详情 PDF。

## 路径与权威文件

- `AI_TOOL_ROOT`：`<SKILL_ROOT>/tools/ai_disclosure`，只读。
- `PROJECT_ROOT`：赛题项目目录，所有日志、源文件和 PDF 写入这里。
- 内部权威日志：`<PROJECT_ROOT>/state/ai_usage_log.json`。
- 生成源文件：`<PROJECT_ROOT>/state/ai_disclosure/AI工具使用详情.md` 与 `.tex`。
- 论文声明：`<PROJECT_ROOT>/state/ai_disclosure/AI工具使用声明.txt`。
- 条件型最终交付物：`<PROJECT_ROOT>/支撑材料/AI工具使用详情.pdf`。

只有真实过程记录可以写入日志。不得让 AI 根据论文内容反推、补造或美化不存在的交互，也不得记录账号、Cookie、API 密钥或与披露无关的个人信息。

## 官方边界

使用前重新核验目标届次官方规则。CUMCM 2026 官方要求论文在参考文献之前设置简短声明；实际使用 AI 的参赛作品，还要在支撑材料中包含文件名为 `AI工具使用详情.pdf` 的独立说明，至少涵盖工具和版本/型号、目的与环节、主要提示方式与过程、采纳/人工修改/核验情况。

官方入口：<https://www.mcm.edu.cn/html_cn/node/fef94648f2836ab6cc81586f4c38512b.html>

本工具采用七节结构只是为了减少遗漏，不是官方强制目录、页数或交互数量。若当届发布正式模板，以官方模板为准。

## 独立工作流

### 1. 开赛时初始化

必须明确是否使用 AI，不默认替用户判断：

```powershell
python "<AI_TOOL_ROOT>/scripts/ai_usage_detail.py" init `
  --output "<PROJECT_ROOT>/state/ai_usage_log.json" `
  --used-ai yes `
  --problem-id "A题" `
  --paper-title "论文题目"
```

未使用 AI 时把 `yes` 改成 `no`。初始化只创建日志骨架；使用 AI 的空日志不会通过最终校验。

### 2. 全流程持续记录

每次对 AI 输出作出实质采用决定后更新一个 `R1/R2/...` 记录。字段和状态见 `references/log_schema.md`。记录必须包含：

- 当时界面或 API 可证明的工具名、版本/型号与服务方；无法确认时如实写“界面未显示”；
- 实际目的、所在阶段、提示与回复摘要；
- `adopted / partially_adopted / not_adopted / language_polishing`；
- 人工修改、具体核验方法、核验结果和成果位置；
- `human_confirmed: true`，只能由参赛者确认真实过程后填写。

建模手、编程手、论文手和图片生成支线都只更新这一个日志，不分别维护第二份 AI 清单。

### 3. 校验日志与论文声明

```powershell
python "<AI_TOOL_ROOT>/scripts/ai_usage_detail.py" validate `
  "<PROJECT_ROOT>/state/ai_usage_log.json" `
  --paper "<PROJECT_ROOT>/完整论文.md"
```

传入论文时，脚本同时检查官方声明是否存在且位于参考文献之前。验证失败时先修真实记录或论文声明，不能通过降低校验规避。

### 4. 生成独立源文件

```powershell
python "<AI_TOOL_ROOT>/scripts/ai_usage_detail.py" render `
  "<PROJECT_ROOT>/state/ai_usage_log.json" `
  --output-dir "<PROJECT_ROOT>/state/ai_disclosure"
```

使用 AI 时生成声明、Markdown 和 LaTeX；未使用 AI 时只生成声明，并明确报告“不应生成详情 PDF”。生成后仍须人工阅读，尤其核对型号、日期、成果位置和“未使用 AI 的核心环节”是否真实。

### 5. 构建独立 PDF

```powershell
python "<AI_TOOL_ROOT>/scripts/ai_usage_detail.py" build `
  "<PROJECT_ROOT>/state/ai_usage_log.json" `
  --output "<PROJECT_ROOT>/支撑材料/AI工具使用详情.pdf" `
  --source-dir "<PROJECT_ROOT>/state/ai_disclosure" `
  --engine xelatex `
  --paper "<PROJECT_ROOT>/完整论文.md"
```

构建使用无 shell escape 的 XeLaTeX，在临时目录编译后原子发布，同时生成 `AI工具使用详情.build.json`，绑定日志、LaTeX 源与 PDF 哈希。文件名不精确匹配时拒绝构建。

### 6. 独立终检

```powershell
python "<AI_TOOL_ROOT>/scripts/ai_usage_detail.py" audit `
  "<PROJECT_ROOT>/state/ai_usage_log.json" `
  "<PROJECT_ROOT>/支撑材料/AI工具使用详情.pdf" `
  --paper "<PROJECT_ROOT>/完整论文.md"
```

脚本检查 PDF 可读、页数、必要章节、赛题与论文题目、记录编号、占位符、声明位置及构建哈希。随后必须把 PDF 渲染成图片并人工抽检封面、目录、表格跨页、中文字体和匿名性。

## 完成判定

- `validate` 与 `audit` 均返回 0；没有预警或占位符。
- 论文声明与日志的 `declaration_purposes` 一致，并位于参考文献之前。
- 每条被采用记录都含人工修改、核验方法、核验结果、成果位置与参赛者确认。
- PDF 文件名精确为 `AI工具使用详情.pdf`，位于支撑材料根目录；日志、Markdown、TeX 和构建清单保留在内部状态目录，不混入论文正文。
- 最终 PDF 已实际渲染并人工检查；自动文本抽取不能替代版面验收。
- 未使用 AI 时没有详情 PDF，也没有为了形式完整而伪造记录。

## 何时加载

| 情形 | 读取 |
|---|---|
| 初始化、记录、生成或校验 | 本文件 |
| 不确定字段与状态 | `references/log_schema.md` |
| 人工填写 Markdown 模板 | `assets/AI工具使用详情模板.md` |
| 人工填写并编译国赛风格 LaTeX | `assets/AI工具使用详情-LaTeX手工模板.tex`；搜索“请填写”逐项替换，使用 XeLaTeX 编译两次 |
| PDF 渲染与视觉检查 | `../pdf/SKILL.md` |
| 与论文 W2 联动 | `../../references/roles/论文手/SKILL.md` |
