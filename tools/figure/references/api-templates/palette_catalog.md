# 科研配色目录

配色服务于语义，不是给图“换皮”。先确定图型、数据角色、主次关系和是否需要顺序/发散色阶，再选色板。所有正式图仍须通过灰度预览、最终尺寸和色觉冗余检查。

## 可调用色板

从 `tools/figure/scripts/style_constants.py` 导入：

```python
from style_constants import get_palette

colors = get_palette("nature_semantic_6", 4)
```

| 名称 | 色值 | 适用场景 |
|---|---|---|
| `okabe_ito_7` | `#0072B2 #E69F00 #009E73 #D55E00 #CC79A7 #56B4E9 #6B7280` | 默认分类比较；色觉可达性优先 |
| `nature_semantic_6` | `#0F4D92 #8BCF8B #B64342 #42949E #9A4D8E #CFCECE` | 一主色、一信号色和少量辅助类别 |
| `nmi_pastel_6` | `#484878 #7884B4 #B4C0E4 #E4E4F0 #E4CCD8 #F0C0CC` | 同族方法或基线/本方法尺寸变体 |
| `user_coolwarm_7` | `#497AB7 #7EB6D5 #BDE2ED #F0FAD9 #FEEAA1 #FCB567 #F27144` | 有序冷暖过渡、热图或时间/强度梯度 |
| `user_earthwater_8` | `#004B87 #0B7C91 #74BCC3 #D3E7E1 #9C5D1A #C99255 #E8E3C5 #A51C16` | 地理、环境、水文或空间类别；按语义重排 |
| `user_spectrum_8` | `#2C6E7E #1FAE9D #7BC48F #F2C14E #F28E2B #E4572E #E63946 #4D4D4D` | 多状态顺序、温度或处理条件；红色保留给高值/风险 |
| `user_soft_10` | `#F7C183 #F98180 #C3F0E7 #81C4F1 #94CDC4 #D98EA2 #FFDFAC #9ED896 #3363AF #329286` | 多类别柔和配色；类别多时必须加 marker/线型 |

前三组是本 Skill 基于 Okabe-Ito 与 Nature Skills 参考登记的本地预设；后四组为内置扩展候选色板。所有这些调用名都属于本地目录，不是 Nature 官方色板，也没有经过特定期刊认证。

## 选择规则

- 分类变量优先 `okabe_ito_7`；需要统一方法族时用 `nmi_pastel_6`。
- 连续量不直接把分类颜色等间隔硬拼；用 `LinearSegmentedColormap.from_list` 构造连续色阶，并给 colorbar 写清单位。
- 发散数据必须有有意义的中心值；没有中心值不要使用冷暖对称外观。
- 多类别超过色板长度时拆图或增加分面，不循环复用颜色。
- 红/绿、蓝/紫等易混组合必须增加线型、marker、填充纹理或直接标签。
- 用户候选色板先做灰度与色觉检查；不通过时保留风格方向，改用可达性更好的邻近颜色。

## Nature 风格边界

“Nature 风格”主要是证据层级、克制配色、最终尺寸、可编辑文字和非冗余面板结构，不等于固定一组 HEX。宽泛 Nature 风格读取 `guides/nature_2026_observations.md`；NMI 密集方法对比页再使用低饱和 `nmi_pastel_6`。
