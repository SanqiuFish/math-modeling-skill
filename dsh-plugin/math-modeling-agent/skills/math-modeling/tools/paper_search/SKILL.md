---
name: 论文发现与元数据核验
description: 使用 OpenAlex 与 AnySearch 并行发现论文，以 Crossref、DOI 或出版机构页面核验书目元数据，并按需补检中文来源。
---

# 论文发现与元数据核验

## 数据源

- OpenAlex：结构化学术元数据。
- AnySearch Academic：学术垂直搜索，支持当前 MCP Markdown 响应解析。
- Crossref：按 DOI 核验题名、作者、年份、刊名、卷期页等书目元数据。
- CNKI：仅在中文期刊、学位论文、会议论文、国内政策或本土案例需要时，使用机构授权 API 或用户已登录浏览器人工补检。

默认并行调用两个发现引擎。DOI 相同的记录标记为双源匹配；无 DOI 时仅在标题高度相似且年份相容时合并。同一引擎中标题规范化后相同的预印本与正式出版记录也会折叠，并优先保留引用信息和元数据更完整的记录。双源匹配、OpenAlex 独有结果和 AnySearch 独有结果分开输出。双源匹配不是事实核验，也不能替代原始论文阅读。

融合时按查询词覆盖率过滤和重排，相关性优先于引用量，避免高被引但主题无关的论文挤占结果。包含多个专业术语时，候选文献至少命中两个有效查询词；这一阈值兼顾缺少摘要的元数据，不能代替人工核验。物理、材料和光学主题应组合使用材料名、机理名与模型名，例如 `Sellmeier 4H-SiC Fabry-Perot`；结果过少时逐步放宽查询，不直接接受无关结果。

## 使用

```powershell
python scripts/hybrid_scholar.py --query "robust optimization vehicle routing" --limit 10 --json
```

正式使用 OpenAlex 时配置免费 API Key：

```powershell
$env:OPENALEX_API_KEY = "<密钥>"
python scripts/hybrid_scholar.py --query "robust optimization vehicle routing" --limit 10
```

如 AnySearch 需要鉴权：

```powershell
$env:ANYSEARCH_API_KEY = "<密钥>"
python scripts/hybrid_scholar.py --query "analytic hierarchy process" --limit 8
```

诊断单个引擎时可用 `--openalex-only` 或 `--anysearch-only`；正式文献检索默认不得只运行一个引擎。

得到 DOI 后，用 Crossref 核验书目元数据：

```powershell
python scripts/crossref_verify.py --doi "10.1000/example" --json
```

Crossref 只能核验登记元数据，不能证明论文结论正确。没有 DOI 的中文文献应人工核对题名、作者、刊名、年卷期页，并在决策日志记录核验入口和日期。

## 中文来源边界

- 不编写或运行 CNKI 爬虫，不批量下载，不绕过登录、访问控制或机构权限。
- 不在 Skill、项目文件或日志中保存账号、Cookie、学校 Token 或 API 密钥。
- 无授权 API 时，只生成检索式并由用户在已登录浏览器中检索、导出和确认。
- 不把“巨人学术”等来源、运营主体或接口不稳定的镜像纳入自动化主链，也不向其输入学校或个人凭据。

## 核验规则

1. 搜索结果只用于发现候选文献。
2. 有 DOI 时先运行 Crossref 核验，再打开 DOI 或出版机构页面核对作者、题名、年份、期刊/会议、卷期页；冲突时以原始出版页面为准并记录差异。
3. 不把引用量当作正确性的证明。
4. 不根据标题或摘要编造不存在的结论。
5. 为兼容旧数据，输出仍保留 `sources` 和 `cross_validated` 字段；`cross_validated=true` 只解释为“双源匹配”，不得写成“内容已验证”。
