#!/usr/bin/env bash
set -e
echo "== tutorial-kit 依赖安装 =="
command -v ffmpeg  >/dev/null || echo "✗ 缺 ffmpeg"
command -v node    >/dev/null || echo "✗ 缺 node（MCP 需要）"
python3 -c "import PIL" 2>/dev/null || pip install pillow
command -v edge-tts >/dev/null || pip install edge-tts
npm ls -g playwright-core >/dev/null 2>&1 || npm i -g playwright-core || echo "→ 请在仓库目录 npm i playwright-core"
[ -n "$TK_CHROMIUM" ] && [ -x "$TK_CHROMIUM" ] || echo "→ 没检测到 TK_CHROMIUM，若 chromium 不在 PATH 请设置"
python3 tk.py doctor
