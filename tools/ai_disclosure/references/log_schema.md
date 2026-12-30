# AI 使用日志格式

`state/ai_usage_log.json` 是 AI 使用披露的唯一内部权威状态。详情 PDF、论文声明和典型交互都从它生成，不在多份文档中分别手改事实。

## 根字段

| 字段 | 类型 | 说明 |
|---|---|---|
| `schema_version` | string | 当前固定为 `1.0` |
| `contest` | string | CUMCM 使用 `cumcm` |
| `edition` | string | 届次，例如 `2026` |
| `problem_id` | string | 赛题编号，例如 `A题` |
| `paper_title` | string | 与论文完全一致 |
| `used_ai` | boolean | 是否在竞赛过程中实际使用 AI |
| `declaration_purposes` | string[] | 论文简短声明中“主要用于”的真实用途 |
| `overview` | string | 使用了什么、用于哪里、人工完成什么、怎样核验 |
| `prompting_approach` | string | 主要提示结构、输入材料、约束和追问方式 |
| `output_handling_principles` | string | 代码、公式、事实、数值和语言输出的处理原则 |
| `human_led_core` | string[] | 可由真实记录证明、确未使用 AI 的核心决策 |
| `team_responsibility_statement` | string | 人工主导、审查状态和最终责任 |
| `records` | object[] | `R1/R2/...` 交互记录 |
| `notes` | string[] | 可选内部说明，不自动写入 PDF |

`used_ai=false` 时 `records` 和 `declaration_purposes` 必须为空，工具只生成官方“未使用”声明，不生成详情 PDF。

## 记录字段

| 字段 | 必填 | 说明 |
|---|---:|---|
| `record_id` | 是 | 唯一编号 `R1/R2/...` |
| `date_or_stage` | 是 | 日期或可核对的竞赛阶段 |
| `tool_name` | 是 | 实际工具名称 |
| `model_version` | 是 | 界面/API 显示的型号；确实不可见时写“界面未显示” |
| `provider` | 是 | 服务提供方 |
| `purpose` | 是 | 本次交互要解决的实际问题 |
| `stage` | 是 | 读题、建模、求解、核验、写作、绘图等 |
| `prompt_summary` | 是 | 提供了什么材料、提出什么约束、希望什么输出 |
| `prompt_excerpt` | 否 | 有代表性的原提示节选；删节时注明 |
| `response_summary` | 是 | AI 实际输出的相关摘要 |
| `adoption` | 是 | 四种状态之一 |
| `manual_changes` | 是 | 具体人工修改；未采纳时写拒绝原因 |
| `verification_method` | 是 | 复算、测试、对照、原始来源复核等具体动作 |
| `verification_result` | 是 | 核验结果，不能只写“已核验” |
| `artifact_location` | 条件 | 采用/部分采用/语言润色时必填论文、代码或图表位置 |
| `human_confirmed` | 是 | 参赛者确认记录真实后为 `true`；AI 不得代填 |

## 采纳状态

- `adopted`：实质采用；必须说明修改与核验。
- `partially_adopted`：只采用一部分；必须说明保留、删除和重做的内容。
- `not_adopted`：未进入成果；记录拒绝原因及确认过程。
- `language_polishing`：仅语言润色。官方对“采纳、人工修改和核验主要情况”给予例外，但仍须记录用途并逐句人工审阅，防止数学含义漂移。

## 一致性规则

1. 论文声明由 `declaration_purposes` 自动生成，不在三处分别措辞。
2. `paper_title`、赛题编号、记录编号和成果位置必须与最终论文/代码一致。
3. 记录被删除或状态变化时重新运行 `validate/build/audit`；旧 PDF 和构建清单失效。
4. 不把完整私密对话、密钥、登录信息或非必要个人信息写入日志。
