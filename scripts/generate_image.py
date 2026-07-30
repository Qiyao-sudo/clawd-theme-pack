#!/usr/bin/env python3
"""
generate_image.py — 通用图像生成脚本（OpenAI 兼容 /images/generations 接口）

凭证从环境变量读取，绝不接受命令行明文 key（避免出现在进程列表/日志）：
  CLAWD_IMG_BASE_URL  — API 服务地址（如 https://runapi.co/v1beta）
  CLAWD_IMG_MODEL     — 模型名（如 doubao-seedream-5-0-260128）
  CLAWD_IMG_API_KEY   — API 密钥

用法:
  CLAWD_IMG_BASE_URL=... CLAWD_IMG_MODEL=... CLAWD_IMG_API_KEY=... \
  python3 generate_image.py --prompt "..." --size 1024x1024 --output out.png
"""
import argparse
import base64
import os
import sys
import urllib.request
import urllib.error
import json


def main():
    ap = argparse.ArgumentParser(description="Generate image via OpenAI-compatible API")
    ap.add_argument("--prompt", required=True, help="text prompt")
    ap.add_argument("--size", default="1024x1024", help="image size, e.g. 1024x1024")
    ap.add_argument("--n", type=int, default=1, help="number of images")
    ap.add_argument("--output", required=True, help="output file path (.png/.jpg)")
    args = ap.parse_args()

    base_url = os.environ.get("CLAWD_IMG_BASE_URL")
    model = os.environ.get("CLAWD_IMG_MODEL")
    api_key = os.environ.get("CLAWD_IMG_API_KEY")
    if not base_url or not model or not api_key:
        sys.exit("ERROR: 必须设置环境变量 CLAWD_IMG_BASE_URL / CLAWD_IMG_MODEL / CLAWD_IMG_API_KEY")

    # 接口：OpenAI 兼容的 /images/generations。base_url 去掉末尾斜杠。
    url = base_url.rstrip("/") + "/images/generations"
    body = json.dumps({
        "model": model,
        "prompt": args.prompt,
        "n": args.n,
        "size": args.size,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    })

    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        sys.exit(f"API 错误 {e.code}: {e.read().decode('utf-8', 'replace')[:500]}")
    except Exception as e:
        sys.exit(f"请求失败: {e}")

    # 解析响应：兼容 data[].url / data[].b64_json
    items = data.get("data") or []
    if not items:
        sys.exit(f"未返回图像数据: {json.dumps(data)[:500]}")
    item = items[0]

    out = args.output
    if item.get("b64_json"):
        with open(out, "wb") as f:
            f.write(base64.b64decode(item["b64_json"]))
    elif item.get("url"):
        img_url = item["url"]
        with urllib.request.urlopen(img_url, timeout=120) as r:
            with open(out, "wb") as f:
                f.write(r.read())
    else:
        sys.exit(f"响应无 url/b64_json: {json.dumps(item)[:500]}")

    print(f"Saved generated image to: {out}")


if __name__ == "__main__":
    main()
