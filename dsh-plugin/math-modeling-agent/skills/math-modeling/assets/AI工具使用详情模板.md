# AI 工具使用详情模板（兼容入口）

模板已迁移到独立模块：`../tools/ai_disclosure/assets/AI工具使用详情模板.md`。

推荐从 `state/ai_usage_log.json` 生成，不在本兼容文件中维护第二份模板：

```powershell
python "<SKILL_ROOT>/tools/ai_disclosure/scripts/ai_usage_detail.py" render `
  "<PROJECT_ROOT>/state/ai_usage_log.json" `
  --output-dir "<PROJECT_ROOT>/state/ai_disclosure"
```
