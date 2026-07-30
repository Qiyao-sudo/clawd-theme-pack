# 各状态指南：姿势 / 道具颜色 / 动画类型

## 角色 prompt 统一前缀（保证画风一致，每张图都用）

```
Q-version chibi [角色名/特征] - super deformed big head small body, [发型发色],
[发饰], [眼睛], [服装]. THIS pose: [该状态姿势].
[道具颜色说明]. Solid PURE GREEN chroma key background (#00B140), the ONLY green in
the entire image is the background, NO green on the character [or props] at all.
Both arms and hands fully visible and complete. Character centered, full body in frame.
[画风描述].
```

## 13 个状态

| 状态 | 姿势 | 道具 | 道具颜色(避绿) | SVG动画类型 |
|---|---|---|---|---|
| idle | 飘浮微笑、双手自然垂下 | 金色星星闪烁 | 金黄 | 缓慢上下漂浮 3s |
| thinking | 托腮思考、头顶问号 | 黄色问号符号 | 黄 | 左右轻晃+倾斜 |
| working | 端坐敲键盘 | 笔记本电脑 | 灰白色 | 高频小幅抖动 |
| happy(完成) | 双手高举欢呼、大笑 | 周围星星迸发 | 金黄 | 弹跳+缩放 |
| error | 手忙脚乱、汗滴、慌张 | 蓝色汗滴 | 蓝 | 剧烈左右晃 |
| notification | 举铃铛、认真 | 小铃铛 | 金黄 | 上下点头 |
| juggling | 抛接多颗星星 | 多颗星星 | 金黄 | 上下+倾斜 |
| building | 建积木、拿小锤 | 积木+锤子 | **红蓝黄积木+棕锤** | 上下起伏 |
| conducting | 指挥家挥杖 | 星形指挥杖 | 金黄 | 左右挥动 |
| sleeping | 趴云朵睡、Zzz | 云朵+Zzz字母 | 白云+蓝Zzz | 缓慢呼吸缩放 |
| waking | 揉眼伸懒腰、刚醒 | 无 | — | 轻晃+上抬 |
| react-drag | 被拽飘起、四肢张开 | 无 | — | 飘动+抖动 |
| react-poke | 鼓腮嘟嘴、双手交叉 | 无 | — | 快速抖动 |

## ⚠ 道具颜色避绿清单

以下道具在 prompt 里**必须显式指定非绿色**：
- **积木** → RED, BLUE, YELLOW（绝对不能绿，色键会抠掉）
- **电脑/笔记本** → grey and white
- **云朵** → white
- **星星/问号/铃铛/指挥杖/汗滴** → golden yellow / blue（天然不冲突，但仍建议显式说明）

prompt 模板句：`The [道具] are [颜色] colored (NOT green).`

## SVG 动画 keyframes 参考（build-svgs.js 的 ANIMS）

每个状态用不同 CSS keyframes，作用在 `.paimon` 元素上（`transform-box:fill-box; transform-origin:center`）：

```css
/* idle 漂浮 */
.paimon{animation:pm-float 3s ease-in-out infinite}
@keyframes pm-float{0%,100%{transform:translateY(0)}50%{transform:translateY(-28px)}}

/* happy 弹跳+缩放 */
.paimon{animation:pm-bounce 0.6s ease-in-out infinite}
@keyframes pm-bounce{0%,100%{transform:translateY(0) scale(1)}50%{transform:translateY(-46px) scale(1.06)}}

/* error 剧烈晃 */
.paimon{animation:pm-panic 0.3s ease-in-out infinite}
@keyframes pm-panic{0%,100%{transform:translateX(0) rotate(0)}20%{transform:translateX(-14px) rotate(-4deg)}...}

/* sleeping 呼吸 */
.paimon{animation:pm-breathe 4s ease-in-out infinite}
@keyframes pm-breathe{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}
```

完整 keyframes 见 `scripts/build-svgs.js` 的 `ANIMS` 对象。

## 画布尺寸

PNG 抠图后统一居中到 **1161×1246** 画布（含 12% padding 给动画留空间）。SVG viewBox 同步设为 `0 0 1161 1246`。如改尺寸，同步改 cutout-greenscreen.py 的 `CANVAS_W/CANVAS_H` 和 build-svgs.js 的 `VBW/VBH`。
