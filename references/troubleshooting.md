# 常见问题排查

这一路踩过的坑，每条都有根因和解法。

---

## 图像问题

### Q: 抠图后角色有"绿线"
**根因**：色键没覆盖背景绿在角色边缘的颜色过渡像素（绿色溢出/spill）。
**解法**：cutout-greenscreen.py 已内置 despill（去溢色）。若仍残留：
- 检查残留绿色像素的 RGB，确认是背景绿（R/B 低、G 高）
- desepill 必须独立于色键判断（颜色判定和 alpha 解耦），否则会漏网
- 增大色键阈值范围（`R<140` 放宽）或加大 alpha 收缩（`MaxFilter(5)`）

### Q: 角色的手/手指/细长道具被抠掉
**根因**：用了 rembg（AI 模型），对细长分离部位识别差。
**解法**：**用绿幕色键，不要用 rembg**。绿幕色键精确匹配背景色，不受模型局限。这是本 skill 默认方案。

### Q: 抠图把绿色道具也抠掉了
**根因**：道具是绿色，被色键当成背景。
**解法**：生图时 prompt 明确指定道具用非绿色（红/蓝/黄/白/金），强调 "the ONLY green is the background"。抠图前用脚本检测角色内容绿色像素数，>800 说明有绿色道具需重生成。

### Q: PNG 没有透明背景（白色/灰色方块）
**根因**：gptimage 等生图模型输出的 PNG 是 RGB 模式、实色背景，没有 alpha 通道（即使 prompt 写了"透明背景"也不会真透明）。
**解法**：必须用绿幕+色键抠图生成 RGBA。不要相信 prompt 的"透明背景"。

### Q: 派蒙太大/太小
**根因**：大小由 `clawd-prefs.json` 的 `size` 档位控制（屏幕长边百分比），不是 theme.json 的 objectScale。
**解法**：改 `size:"P:N"`（N 越小越小，P:6≈96px）。**改前必须杀掉 App 进程**，否则被覆盖。也可用 App 内尺寸滑块。

---

## 定位/裁切问题

### Q: 头部被裁掉一块 / 基本全被裁掉
**根因**：theme.json 定位错误。常见毒值：
- `objectScale.offsetX: -0.45`（Clawd 模板默认值）→ 把角色推出窗口左侧
- `viewBox.x/y` 为负值 → 渲染框算错
**解法**：
- viewBox 原点必须 `0,0`
- objectScale 用居中值：竖图 `{widthRatio:0.745, heightRatio:0.8, offsetX:0.1275, offsetY:0.1}`
- 用 renderer 数学公式验证：`图顶距窗口顶 = 100 - bottom - height` 必须 ≥ 0

### Q: 有 layout.contentBox 时头部被裁
**根因**：layout.contentBox 存在时走 normalized layout 路径，用 bottom 锚定 + visibleHeightRatio(默认0.58)，对飘浮竖图会把高度算成窗口130%，顶到外面。
**解法**：**删除 layout.contentBox**，改走 objectScale 路径。

### Q: 拖不动角色
**根因**：`hitBoxes` 坐标是 viewBox 单位，若用 Clawd 模板小值（`{w:17,h:12}`）相对大 viewBox 只占针眼大，点不中。
**解法**：hitBox 覆盖角色身体区域，如 `{x:150,y:120,w:887,h:1000}`（基于实际 bbox）。

---

## 校验/打包问题

### Q: 校验警告 "N unreferenced files in assets/"
**根因**：SVG 内部 `<image href="xxx.png">` 引用的 PNG，校验器静态扫描看不到，但运行时 sanitizer 会正确解析复制。
**解法**：**可忽略**，这些 PNG 是 SVG 动画的必要依赖，不能删。

### Q: zip 解压后路径双层嵌套（themes/paimon/paimon/theme.json）
**根因**：PowerShell `Compress-Archive -Path 'paimon\*'` 把内容平铺，丢失顶层文件夹。
**解法**：用 `-Path 'paimon'`（不带 `\*`），保留 `paimon\` 顶层目录。

---

## 运行时缓存问题

### Q: 改了配置但没变化
**根因**：clawd-on-desk 缓存了 sanitize 后的 SVG，且 App 没干净重启。
**解法**（三步全做）：
1. 删缓存：`rm -rf %APPDATA%/clawd-on-desk/theme-cache/<theme-id>`
2. 杀进程：`Get-Process *clawd* | Stop-Process -Force`（旧渲染进程会持有旧配置）
3. 重新打开 App，设置→主题重新选一次

---

## 动画问题

### Q: 角色不会动
**根因**：PNG 直接用 `<img>` 渲染是静止的。
**解法**：用 SVG wrapper（`<image href>` + `<style>@keyframes>`）+ `theme.json` 设 `rendering.svgChannel:"object"`。机制见 SKILL.md Step 4。

### Q: 想让角色真正动（发丝飘、眨眼）而非整体平移
**根因**：CSS keyframes 只能整体平移/缩放，角色本身不变。
**解法**：用视频生成模型（Veo/Kling）做图生视频(i2v)，MP4→抽帧→抠图→组装APNG。见 scripts/generate_video.py。成本较高，可选。
