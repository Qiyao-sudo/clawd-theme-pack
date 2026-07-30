#!/usr/bin/env python3
"""
generate_video.py — 视频/图生视频生成（Gemini/Veo 风格 generateContent 接口）

凭证从环境变量读取（绝不接受命令行明文 key）：
  CLAWD_VIDEO_BASE_URL  — API 服务地址（如 https://runapi.co/v1beta）
  CLAWD_VIDEO_MODEL     — 模型名（如 veo3.1-fast）
  CLAWD_VIDEO_API_KEY   — API 密钥

用法:
  # 文生视频
  CLAWD_VIDEO_... python3 generate_video.py --prompt "..." --output out.mp4

  # 图生视频（首帧图片）
  CLAWD_VIDEO_... python3 generate_video.py --prompt "..." --image first.png --output out.mp4
"""
import argparse
import base64
import os
import sys
import json
import urllib.request
import urllib.error


def main():
    ap = argparse.ArgumentParser(description="Generate video via Gemini/Veo-style API")
    ap.add_argument("--prompt", required=True, help="video prompt")
    ap.add_argument("--image", help="first-frame image path (for image-to-video)")
    ap.add_argument("--duration-seconds", type=int, default=4, help="video duration")
    ap.add_argument("--aspect-ratio", default="1:1", help="aspect ratio, e.g. 1:1, 16:9")
    ap.add_argument("--output", required=True, help="output video path (.mp4)")
    args = ap.parse_args()

    base_url = os.environ.get("CLAWD_VIDEO_BASE_URL")
    model = os.environ.get("CLAWD_VIDEO_MODEL")
    api_key = os.environ.get("CLAWD_VIDEO_API_KEY")
    if not base_url or not model or not api_key:
        sys.exit("ERROR: 必须设置环境变量 CLAWD_VIDEO_BASE_URL / CLAWD_VIDEO_MODEL / CLAWD_VIDEO_API_KEY")

    # 构建 contents.parts
    parts = [{"text": args.prompt}]
    if args.image:
        if not os.path.exists(args.image):
            sys.exit(f"首帧图不存在: {args.image}")
        ext = os.path.splitext(args.image)[1].lstrip(".").lower() or "png"
        mime = "image/png" if ext == "png" else f"image/{ext}"
        with open(args.image, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        parts.append({"inline_data": {"mime_type": mime, "data": b64}})

    body = json.dumps({
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseModalities": ["VIDEO"],
            "videoConfig": {
                "aspectRatio": args.aspect_ratio,
                "durationSeconds": args.duration_seconds,
            },
        },
    }).encode("utf-8")

    url = f"{base_url.rstrip('/')}/models/{model}:generateContent"
    # key 走 query 参数（Gemini 风格），同时带 Authorization 头兼容
    sep = "&" if "?" in url else "?"
    url = f"{url}{sep}key={api_key}"
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    })

    print(f"生成视频中... model={model}, duration={args.duration_seconds}s", file=sys.stderr)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"API 错误 {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
    except Exception as e:
        sys.exit(f"请求失败: {e}")

    # 视频 URL 在 candidates[0].content.parts[].text
    video_url = None
    for cand in data.get("candidates", []):
        for p in cand.get("content", {}).get("parts", []):
            t = p.get("text", "")
            if t.startswith("http"):
                video_url = t
                break
        if video_url:
            break
    if not video_url:
        sys.exit(f"未返回视频URL: {json.dumps(data)[:500]}")

    print(f"视频URL已获取，下载中...", file=sys.stderr)
    with urllib.request.urlopen(video_url, timeout=180) as r:
        with open(args.output, "wb") as f:
            f.write(r.read())
    print(f"Saved video to: {args.output}")


if __name__ == "__main__":
    main()
