---
name: clawd-theme-pack
description: 为 clawd-on-desk 桌宠 App 制作 Q 版角色主题包。从零生成角色图(绿幕)→色键抠图→SVG动画包裹→theme.json→校验→打包zip，产出可安装的主题包。当用户想"为 clawd-on-desk 做一个桌宠主题包"、"生成桌宠皮肤"、"做 Q 版角色主题"时使用。
---

# clawd-theme-pack

为 [clawd-on-desk](https://github.com/rullerzhou-afk/clawd-on-desk) 制作 Q 版角色主题包的完整流程。

## ⚠️ 安全红线（API 凭证）

**生成图像/视频时，必须先向用户索取以下三项，且绝不硬编码、绝不写入任何文件、绝不打进 zip：**

1. **base_url** — API 服务地址（如 `https://runapi.co/v1beta`）
2. **model_name** — 模型名（如 `veo3.1-fast`、`doubao-seedream-5-0-260128`）
3. **api_key** — API 密钥

**处理方式：**
- 用 `AskUserQuestion` 一次性向用户索取这三项。
- 凭证**只通过环境变量**传给脚本：`CLAWD_IMG_BASE_URL` / `CLAWD_IMG_MODEL` / `CLAWD_IMG_API_KEY`（视频同理加 `_VIDEO_`）。
- 脚本从环境变量读取，**不接受命令行明文参数传 key**（避免出现在进程列表/日志）。
- 生成的脚本、theme.json、zip 包里**不得包含任何 key**。
- 若发现用户在对话中贴出了 key，提醒其用完轮换（revoke）。

## 工作流总览

```
用户描述角色 → 索取API凭证 → 生图(绿幕) → 色键抠图 → SVG动画包裹
              → theme.json → 校验 → 打包zip → 给出安装说明
```

## Step 1: 确认需求与索取凭证

用 `AskUserQuestion` 确认：
1. **角色设定**：外貌、服装、配色（固定一套统一描述，保证画风一致）
2. **范围**：核心5张(idle/thinking/working/sleeping/happy) / 完整13张 / 豪华版
3. **API 三件套**：base_url、model_name、api_key（按安全红线处理）

## Step 2: 生成绿幕角色图（并行）

**铁律：绿幕图的背景必须是纯绿（#00B140），且角色和道具上不能有任何绿色**，否则色键会把绿色道具一起抠掉。

每个状态的 prompt 结构（用统一角色描述 + 状态专属姿势 + 强调 only green is background + 道具颜色避开绿色）：

```
[统一角色描述] THIS pose: [该状态姿势描述].
[道具颜色说明，如 The blocks are RED/BLUE/YELLOW (NOT green)].
Solid PURE GREEN chroma key background (#00B140), the ONLY green in the entire image
is the background, NO green on the character [or props] at all.
Both arms and hands fully visible and complete. Character centered, full body in frame.
[统一画风描述]
```

各状态姿势/道具参考 `references/state-prompt-guide.md`。

**并行生成**：在单条消息里发多个 `Bash` 调用（`run_in_background:true`）并行生图。

调用脚本：
```bash
CLAWD_IMG_BASE_URL="..." CLAWD_IMG_MODEL="..." CLAWD_IMG_API_KEY="..." \
python3 scripts/generate_image.py --prompt "..." --size 1024x1024 --output "xxx_green.png"
```

## Step 3: 色键抠图

用 `scripts/cutout-greenscreen.py` 一键处理：色键去背景 → alpha收缩 → despill去溢色 → 居中到 1161×1246 画布。

```bash
python3 scripts/cutout-greenscreen.py xxx_green.png xxx.png
```

**抠图前后必须验证**（脚本自动报告残留绿色像素数）：
- 残留绿色像素应为 0（无绿线）
- 若 > 0：脚本输出会提示，需调整（见 references/troubleshooting.md）

**抠图前建议批量检测**：对每张绿幕图检查角色内容中的绿色像素数，> 800 说明有绿色道具会被误抠，需重新生成（换道具颜色）。

## Step 4: SVG 动画包裹

为每个 PNG 生成同名 SVG wrapper（`<image href="同名.png">` + `<style>@keyframes</style>`），让角色"动起来"。

```bash
# 编辑 scripts/build-svgs.js 里的 VBW/VBH 为实际画布尺寸，ANIMS 为各状态动画
node scripts/build-svgs.js
```

各状态动画类型参考 `references/state-prompt-guide.md`（idle=漂浮、thinking=晃动、happy=弹跳...）。

**机制原理**（clawd-on-desk 支持）：SVG wrapper 引用同目录 PNG，CSS keyframes 赋予动效，theme.json 设 `rendering.svgChannel:"object"` 让 SVG 走 `<object>` 通道播放动画。sanitize 只清 script/@import/不安全url，保留 keyframes 和相对 png 引用。

## Step 5: 编写 theme.json

基于 `references/theme-template.json`（已踩坑修正版）。**关键配置：**

- `viewBox`: `{x:0, y:0, width:画布宽, height:画布高}` — **原点必须 0,0**（负坐标会导致裁切）
- `objectScale`: 派蒙定位。**绝不能用默认 offsetX:-0.45**（那是 Clawd 模板值，会把角色推出窗口左侧）。竖图居中示例：
  ```json
  {"widthRatio":0.745,"heightRatio":0.8,"offsetX":0.1275,"offsetY":0.1}
  ```
  - `offsetX`/`offsetY` 使角色水平+垂直居中
  - `widthRatio:heightRatio` 按实际宽高比（避免变形）
- `hitBoxes`: **坐标是 viewBox 单位**。必须覆盖角色身体区域，否则拖不动。示例：`{"default":{"x":150,"y":120,"w":887,"h":1000}}`
- **不要设 `layout.contentBox`**：一旦有它，渲染走 normalized layout 路径（用 bottom 锚定+visibleHeightRatio），对飘浮的竖图角色会裁顶部。删掉它，走 objectScale 路径。
- `eyeTracking.enabled:false`（纯PNG/SVG无眼睛追踪）
- `sleepSequence.mode:"direct"`（免睡眠序列4状态）
- `miniMode.supported:false`（免8个mini状态）

## Step 6: 校验

用 clawd-on-desk 自带校验器（需先 clone 仓库或找到本地路径）：
```bash
node /path/to/clawd-on-desk/scripts/validate-theme.js <主题目录>
```
目标：`All checks passed!` 或 `Passed with N warning(s)`（0 error）。

常见 warning（可忽略）：
- "N unreferenced files in assets/" — SVG 内部引用的 PNG，校验器静态扫描看不到，运行时 sanitizer 会正确解析。

## Step 7: 打包 zip

zip 内**顶层必须是主题文件夹**（解压到 `themes/` 后是 `themes/<theme-id>/theme.json`，不能双层嵌套）：
```bash
# PowerShell（注意 Path 用文件夹名，不加 \*，保留顶层目录）
powershell.exe -NoProfile -Command "Compress-Archive -Path 'paimon' -DestinationPath 'paimon.zip' -Force"
```

## Step 8: 安装说明（给用户）

- Windows: 解压 `paimon` 文件夹到 `%APPDATA%\clawd-on-desk\themes\`，重启 App，设置→主题选择。
- 改大小：调 `clawd-prefs.json` 的 `size` 档位（如 `P:6`，数字越小越小；**改前先退出App**）或用App内尺寸滑块。

## 桌宠大小调整（重要，常被问）

派蒙显示大小由 **`clawd-prefs.json` 的 `size` 档位**控制，**不是** theme.json 的 objectScale：
- `size:"P:9"` = 屏幕长边 × 9%（如1600屏→144px）
- 想调小：改数字（`P:6`=96px、`P:5`=80px）
- **改 prefs 前必须先杀掉 App 进程**，否则 App 退出时把内存旧值覆盖回去
- objectScale 只控制图在窗口内的填充比例，不影响窗口本身大小

## 关键经验（踩坑总结）

1. **生图要绿幕**：纯色背景便于色键抠图。角色/道具避开绿色。
2. **rembg 抠图不可靠**：对细长部位（手、手指、杖）会误删。绿幕色键精确可靠。
3. **色键+despill 要解耦**：颜色判定和 alpha 处理分开，否则绿线残留。
4. **viewBox 原点 0,0**：负坐标导致渲染裁切。
5. **objectScale.offsetX 不能用 -0.45**：会把角色推出窗口左侧。
6. **hitBox 坐标用 viewBox 单位**：不匹配会导致拖不动。
7. **不要设 layout.contentBox**：对竖图角色会裁顶部，走 objectScale 路径。
8. **改 prefs 前先杀进程**：避免 App 覆盖。
9. **改配置后清 theme-cache**：`rm -rf %APPDATA%/clawd-on-desk/theme-cache/<theme-id>`。

## 参考文件

- `scripts/generate_image.py` — 通用生图（凭证走环境变量）
- `scripts/generate_video.py` — 视频生成（Veo/Gemini 风格，可选优化动效）
- `scripts/cutout-greenscreen.py` — 绿幕色键抠图
- `scripts/build-svgs.js` — SVG 动画包裹生成器
- `references/theme-template.json` — 已修正的 theme.json 模板
- `references/state-prompt-guide.md` — 各状态姿势/道具颜色/动画类型
- `references/troubleshooting.md` — 常见问题排查
