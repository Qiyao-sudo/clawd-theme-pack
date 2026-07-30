#!/usr/bin/env python3
"""
cutout-greenscreen.py — 绿幕抠图完整流程：色键去背景 → 去溢色(despill) → 收缩alpha → 居中画布

用法:
  python cutout-greenscreen.py <输入绿幕图.png> <输出图.png>
  python cutout-greenscreen.py building_green.png building.png

背景绿默认 ~#00B140 (RGB 11,163,39)。脚本会自动采样四角确定实际背景绿值。
输出统一居中到 1161x1246 画布（与其他派蒙图一致）。
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

CANVAS_W, CANVAS_H = 1161, 1246


def sample_bg_color(arr):
    """从四角采样背景绿平均色"""
    h, w, _ = arr.shape
    corners = np.array([arr[0, 0], arr[0, w - 1], arr[h - 1, 0], arr[h - 1, w - 1]])
    return corners.mean(axis=0).astype(int)


def cutout_greenscreen(img):
    arr = np.array(img.convert("RGB")).astype(int)
    h, w, _ = arr.shape
    R, G, B = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    bg = sample_bg_color(arr)
    print(f"  采样背景绿: RGB {bg.tolist()}")

    # 1. 色键: 判为背景绿的条件 — G主导且R/B较低(背景绿 R≈11,B≈39都很低)
    #    用较宽的颜色判定覆盖边缘过渡绿(R略高、G略低的渐变)
    is_green = (G > 70) & (G > R + 15) & (G > B) & (R < 140)
    bg_count = int(is_green.sum())
    alpha = np.where(is_green, 0, 255).astype(np.uint8)
    print(f"  色键去除背景: {bg_count} 像素 ({bg_count * 100 // (w * h)}%)")

    # 2. 收缩alpha 2px(去边缘绿溢出) — MaxFilter收缩前景，吃掉边缘绿色带
    alpha_img = Image.fromarray(alpha, "L").filter(ImageFilter.MaxFilter(5))
    alpha = np.array(alpha_img)

    # 3. 去溢色(despill): 对所有不透明且偏绿的像素, 把G压到max(R,B)
    #    独立于 is_green 判断(避免颜色和alpha耦合导致漏网)
    new_R, new_G, new_B = R.copy(), G.copy(), B.copy()
    greenish = (alpha > 0) & (G > np.maximum(R, B) + 5)
    new_G[greenish] = np.maximum(R[greenish], B[greenish])
    despill_count = int(greenish.sum())
    print(f"  去溢色: {despill_count} 像素")

    rgba = np.dstack([
        new_R.astype(np.uint8), new_G.astype(np.uint8),
        new_B.astype(np.uint8), alpha,
    ])
    return Image.fromarray(rgba, "RGBA")


def center_on_canvas(img, canvas_w=CANVAS_W, canvas_h=CANVAS_H):
    """裁掉透明边距，居中到统一画布"""
    bbox = img.getbbox()
    if not bbox:
        raise ValueError("图片全透明，无内容")
    content = img.crop(bbox)
    cw, ch = content.size
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ox = (canvas_w - cw) // 2
    oy = (canvas_h - ch) // 2
    canvas.paste(content, (ox, oy), content)
    return canvas, bbox, (cw, ch), (ox, oy)


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    src, dst = sys.argv[1], sys.argv[2]
    print(f"抠图: {src} -> {dst}")
    img = Image.open(src)
    cut = cutout_greenscreen(img)
    final, bbox, csize, offset = center_on_canvas(cut)
    final.save(dst)

    # 验证
    o = Image.open(dst).convert("RGBA")
    arr = np.array(o)
    oR, oG, oB, oA = (arr[:, :, i].astype(int) for i in range(4))
    resid = ((oG > oR + 10) & (oG > oB + 10) & (oG > 80) & (oA > 128)).sum()
    corners_a = [int(o.getpixel(c)[3]) for c in [(0, 0), (1160, 0), (0, 1245), (1160, 1245)]]
    print(f"  内容 {csize[0]}x{csize[1]} 居中偏移 {offset}")
    print(f"  残留绿色像素: {resid} (应0)")
    print(f"  四角alpha: {corners_a} (应全0)")
    print(f"  bbox: {o.getbbox()}")
    print(f"  ✓ 完成 {dst}")


if __name__ == "__main__":
    main()
