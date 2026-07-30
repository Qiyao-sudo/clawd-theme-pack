// build-svgs.js — 为派蒙 PNG 生成带 CSS 动画的 SVG wrapper
// 运行: node build-svgs.js   (在 paimon/ 目录下)
// 产物: assets/*.svg，每个 SVG 用 <image href="xxx.png"> 引用同目录 PNG，
// 并通过 <style>@keyframes</style> 赋予该状态专属动效。
// 结构对齐 clawd-on-desk 的 codex-pet-adapter（sanitize 放行 keyframes + 相对 png 引用）。

const fs = require("fs");
const path = require("path");

// viewBox 与 PNG 同尺寸（PNG 已裁掉透明边距并加 12% padding，派蒙居中，画布 1161×1246）。
// 各状态 PNG 已统一为该尺寸，派蒙居中且四周留白，避免被 clawd-on-desk 显示窗口裁切。
const VBW = 1161;
const VBH = 1246;

// 每个状态的动画 CSS（写在 <style> 里，作用在 .paimon 这个 <image>/<g> 上）
// 所有动画都以派蒙中心为锚点：transform-box: fill-box; transform-origin: center;
const ANIMS = {
  // idle：缓慢上下漂浮（飘浮感）
  idle: `.paimon{animation:pm-float 3s ease-in-out infinite}
@keyframes pm-float{0%,100%{transform:translateY(0)}50%{transform:translateY(-28px)}}`,

  // thinking：左右轻晃 + 略微倾斜
  thinking: `.paimon{animation:pm-think 2.6s ease-in-out infinite}
@keyframes pm-think{0%,100%{transform:rotate(0) translateX(0)}25%{transform:rotate(-3deg) translateX(-10px)}75%{transform:rotate(3deg) translateX(10px)}}`,

  // working：小幅高频抖动（忙碌）
  working: `.paimon{animation:pm-shake 0.4s ease-in-out infinite}
@keyframes pm-shake{0%,100%{transform:translateX(0)}25%{transform:translateX(-6px)}75%{transform:translateX(6px)}}`,

  // happy：欢快弹跳 + 轻微缩放
  happy: `.paimon{animation:pm-bounce 0.6s ease-in-out infinite}
@keyframes pm-bounce{0%,100%{transform:translateY(0) scale(1)}50%{transform:translateY(-46px) scale(1.06)}}`,

  // error：剧烈左右晃（慌张）
  error: `.paimon{animation:pm-panic 0.3s ease-in-out infinite}
@keyframes pm-panic{0%,100%{transform:translateX(0) rotate(0)}20%{transform:translateX(-14px) rotate(-4deg)}40%{transform:translateX(12px) rotate(4deg)}60%{transform:translateX(-12px) rotate(-3deg)}80%{transform:translateX(10px) rotate(3deg)}}`,

  // notification：上下小幅点头 + 持续
  notification: `.paimon{animation:pm-nod 1.4s ease-in-out infinite}
@keyframes pm-nod{0%,100%{transform:translateY(0)}50%{transform:translateY(-16px)}}`,

  // juggling：轻微上下 + 倾斜（抛接节奏）
  juggling: `.paimon{animation:pm-toss 1s ease-in-out infinite}
@keyframes pm-toss{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-24px) rotate(2deg)}}`,

  // building：小幅起伏（建造节奏）
  building: `.paimon{animation:pm-build 0.9s ease-in-out infinite}
@keyframes pm-build{0%,100%{transform:translateY(0)}50%{transform:translateY(-20px)}}`,

  // conducting：缓慢挥动 + 倾斜（指挥）
  conducting: `.paimon{animation:pm-wave 1.8s ease-in-out infinite}
@keyframes pm-wave{0%,100%{transform:rotate(-5deg)}50%{transform:rotate(5deg)}}`,

  // sleeping：缓慢呼吸缩放（安睡）
  sleeping: `.paimon{animation:pm-breathe 4s ease-in-out infinite}
@keyframes pm-breathe{0%,100%{transform:scale(1)}50%{transform:scale(1.05)}}`,

  // waking：左右轻晃 + 上抬（伸懒腰醒来）
  waking: `.paimon{animation:pm-stretch 2s ease-in-out infinite}
@keyframes pm-stretch{0%,100%{transform:translateY(0) rotate(0)}50%{transform:translateY(-18px) rotate(2deg)}}`,

  // react-drag：持续飘动 + 抖动（被拽）
  reactDrag: `.paimon{animation:pm-drag 0.5s ease-in-out infinite}
@keyframes pm-drag{0%,100%{transform:translateY(0) rotate(0)}25%{transform:translateY(-8px) rotate(-3deg)}75%{transform:translateY(-14px) rotate(3deg)}}`,

  // react-poke：快速抖动两下（被戳生气）
  reactPoke: `.paimon{animation:pm-poke 0.5s ease-in-out infinite}
@keyframes pm-poke{0%,100%{transform:translateX(0)}25%{transform:translateX(-10px)}75%{transform:translateX(10px)}}`,
};

// 状态名 → 输出 svg 文件名 → 引用的 png
const SPECS = [
  ["idle", "idle.svg", "idle.png"],
  ["thinking", "thinking.svg", "thinking.png"],
  ["working", "working.svg", "working.png"],
  ["happy", "happy.svg", "happy.png"],
  ["error", "error.svg", "error.png"],
  ["notification", "notification.svg", "notification.png"],
  ["juggling", "juggling.svg", "juggling.png"],
  ["building", "building.svg", "building.png"],
  ["conducting", "conducting.svg", "conducting.png"],
  ["sleeping", "sleeping.svg", "sleeping.png"],
  ["waking", "waking.svg", "waking.png"],
  ["reactDrag", "react-drag.svg", "react-drag.png"],
  ["reactPoke", "react-poke.svg", "react-poke.png"],
];

const outDir = path.join(__dirname, "assets");
let made = 0;
for (const [animKey, svgName, pngName] of SPECS) {
  const animCss = ANIMS[animKey];
  // 把动画 CSS 合并进 .paimon 规则体之外：拆成「基础属性行 + 动画声明 + keyframes」
  const svg = [
    `<!-- Paimon theme animated SVG wrapper. References ${pngName} in same dir. -->`,
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${VBW} ${VBH}" width="${VBW}" height="${VBH}">`,
    `  <style>`,
    `    .paimon{transform-box:fill-box;transform-origin:center;}`,
    `    ${animCss}`,
    `  </style>`,
    `  <image class="paimon" href="${pngName}" width="${VBW}" height="${VBH}" preserveAspectRatio="xMidYMid meet"/>`,
    `</svg>`,
    ``,
  ].join("\n");
  fs.writeFileSync(path.join(outDir, svgName), svg, "utf8");
  made++;
  console.log("wrote", svgName);
}
console.log(`Done: ${made} SVG wrappers in ${outDir}`);
