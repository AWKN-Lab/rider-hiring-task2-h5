#!/usr/bin/env bash
# 一条命令启动 H5 + mock 服务（单端口 8078）
# 用法：bash scripts/start.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PY=python3
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; fi

# 依赖自举：当前解释器缺 fastapi 时自动建 venv 安装
if ! "$PY" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  echo "首次运行：创建 .venv 并安装依赖…"
  [ -x .venv/bin/python ] || "$PY" -m venv .venv
  .venv/bin/pip install -q -r requirements.txt
  PY=.venv/bin/python
fi

echo "启动 rider-hiring-task2-h5（H5 + mock API 同端口）…"
echo "打开 http://127.0.0.1:8078/?channel=qr_poster 开始走流程"
exec "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "${PORT:-8078}"
